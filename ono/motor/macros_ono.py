"""A pesquisa do PJe de tela (TJPE e TRF5): espera o processo aparecer, sem repetir a busca, e baixa o PDF pelo próprio formulário."""
import re
import time
from playwright.sync_api import Error as ErroPlaywright


def pesquisar_pje(page, partes, antes_do_clique=time.monotonic):
    """Preenche o número e pesquisa, como o Robô PJe."""
    for nome, indice in (("numeroSequencial", 1), ("numeroDigitoVerificador", 2),
                         ("Ano", 3), ("NumeroOrgaoJustica", 6)):
        page.fill(f"[id='fPP:numeroProcesso:{nome}']", partes[indice])
    inicio = antes_do_clique()
    page.locator("[id='fPP:searchProcessos']").click(no_wait_after=True)
    return inicio


ESPERA_PJE = 90      # nos registros de 23/12/2026 o processo aparecia em cerca de 1 segundo, e o que não existia prendia a fila por 7 minutos
SEM_LINHA = 20       # o tribunal respondeu à pesquisa e, depois disso, nada apareceu na tabela
SEM_RESULTADO = re.compile(
    r"\b(?:nenhum(?:a)?\s+(?:processo|registro|resultado|ocorrência)\s+(?:(?:foi|fora[m]?)\s+)?(?:encontrad[oa]|localizad[oa])"
    r"|(?:processo|registro|resultado)(?:\s+(?:informado|pesquisado|solicitado))?\s+n[aã]o\s+(?:foi\s+)?(?:localizado|encontrado)"
    r"|n[aã]o\s+(?:foi|foram)\s+(?:localizad[oa]s?|encontrad[oa]s?)\s+(?:(?:o|nenhum|qualquer)\s+)?(?:processos?|registros?|resultados?)"
    r"|a\s+(?:pesquisa|consulta)\s+n[aã]o\s+retornou\s+(?:nenhum\s+)?(?:resultados?|registros?)"
    r"|(?<!\d)0\s+(?:resultados?|registros?|processos?)\s+(?:encontrad|localizad)[oa]s?"
    r"|(?:encontrad|localizad)[oa]s?:?\s+0\s+(?:resultados?|registros?|processos?))\b", re.I)


class BuscaEncerrada(Exception):
    """O tribunal informou ausência ou o prazo da busca acabou. Não repetir."""


class SemResposta(BuscaEncerrada):
    """O site não respondeu à pesquisa. Não quer dizer que o processo não existe."""


def avisos_visiveis(quadro):
    return set(quadro.get_by_text(SEM_RESULTADO).filter(visible=True).all_inner_texts())


def buscar_pje(page, partes):
    anteriores = {}
    alertas, respostas = [], []

    def resposta(r):
        if r.request.method == "POST" and "ConsultaProcesso" in r.url and r.status < 400:
            respostas.append(time.monotonic())

    def dialogo(d):
        if d.type == "alert" and SEM_RESULTADO.search(d.message):
            alertas.append(True)
        d.dismiss()

    def antes_do_clique():
        for quadro in page.frames:
            if not quadro.is_detached():
                anteriores[quadro] = avisos_visiveis(quadro)
        alertas.clear()
        respostas.clear()
        return time.monotonic()

    page.on("dialog", dialogo)
    page.on("response", resposta)
    try:
        inicio = pesquisar_pje(page, partes, antes_do_clique)
        return localizar_autos(page, partes[0], inicio=inicio, anteriores=anteriores, alertas=alertas, respostas=respostas)
    finally:
        page.remove_listener("dialog", dialogo)
        page.remove_listener("response", resposta)


def localizar_autos(page, numero, espera=ESPERA_PJE, *, inicio=None, anteriores=None, alertas=None, respostas=None):
    """Procura o CNJ completo nos links renderizados, inclusive fora da tela."""
    digitos = re.sub(r"\D", "", numero)
    if len(digitos) != 20:
        raise ValueError("Número de processo incompleto.")
    padrao = re.compile(r"^\s*" + r"[\s.\-–]*".join(digitos) + r"\s*$")
    tabela = "[id^='fPP:processosTable'] a"
    inicio = time.monotonic() if inicio is None else inicio
    anteriores = anteriores or {}
    aviso = 30
    print(f"Aguardando o processo na página por até {espera} segundos.", flush=True)
    while time.monotonic() - inicio < espera:
        quadros = page.frames
        ausente = False
        for seletor in (tabela, "a, [role=link]"):
            for quadro in quadros:
                try:
                    links = quadro.locator(seletor, has_text=padrao).filter(visible=True)
                    if links.count():
                        print(f"Processo localizado em {time.monotonic()-inicio:.1f} s.", flush=True)
                        return links.first
                    if seletor != tabela:
                        atuais = avisos_visiveis(quadro)
                        antigos = anteriores.get(quadro, set())
                        ausente |= bool(atuais - antigos)
                        anteriores[quadro] = antigos & atuais
                except ErroPlaywright as erro:
                    if page.is_closed() or (not quadro.is_detached() and
                                            "Execution context was destroyed" not in str(erro)):
                        raise
        if ausente or alertas:
            raise BuscaEncerrada("O tribunal informou que o processo não foi localizado.")
        if respostas and time.monotonic() - respostas[-1] > SEM_LINHA:
            raise BuscaEncerrada("O tribunal respondeu à pesquisa e não mostrou o processo.")
        decorrido = time.monotonic() - inicio
        if decorrido >= espera:
            break
        if decorrido >= aviso:
            print(f"Ainda procurando o processo na página ({int(decorrido)} s).", flush=True)
            aviso += 30
        page.wait_for_timeout(min(500, (espera - decorrido) * 1000))

    raise SemResposta(f"Tempo limite de {espera} s atingido, e o tribunal não respondeu à pesquisa.")


POR_CIMA = """e => { e.scrollIntoView({block: 'center'}); const r = e.getBoundingClientRect(), t = document.elementFromPoint(r.left + Math.min(r.width / 2, 40), r.top + r.height / 2);
  if (!t || t === e || e.contains(t) || t.contains(e)) return '';
  const c = t.closest('[id]') || t, x = (c.innerText || '').trim().replace(/\\s+/g, ' ');
  return (c.id || c.className || c.tagName) + ': ' + (/^(por favor,? )?(aguarde|carregando|processando)[^a-z]*$/i.test(x) ? '' : x.slice(0, 120)); }"""


def _pausa(ctx, ms):
    """Espera numa página viva: a que recebeu o clique pode ter se fechado."""
    next(p for p in ctx.pages if not p.is_closed()).wait_for_timeout(ms)


def _coberto(link):
    c = link.evaluate(POR_CIMA)
    return c, c.split(": ", 1)[-1].strip()


def clicar(link, ja_foi=lambda: False):
    """Clique que não fica preso no véu de carregamento do PJe. Se por cima houver um aviso escrito, não passa por ele: devolve o texto."""
    page = link.page
    inicio, (coberto, texto) = time.monotonic(), _coberto(link)
    while coberto and time.monotonic() - inicio < (25 if texto else 10):   # no 2º grau do TJPE o véu não sai sozinho
        page.wait_for_timeout(500)
        coberto, texto = _coberto(link)
    try:
        link.click(no_wait_after=True, timeout=8000)
    except ErroPlaywright:
        if page.is_closed():
            raise
        if not ja_foi():
            if texto:
                return texto
            link.evaluate("e => e.click()")   # só um véu, sem nada escrito: o clique vai direto no link
    return ""


def abrir_autos(ctx, page, link, espera=45):
    """Clica no processo e devolve a página dos autos, que costuma vir em outra aba. Espera sair o que estiver por cima do link.

    Aviso do site nunca é aceito aqui: ele é fechado, e o texto dele vai no motivo para a pessoa decidir."""
    avisos, novas, antes = [], [], page.url

    def dialogo(d):
        avisos.append(" ".join(d.message.split())[:200])
        d.dismiss()
    page.on("dialog", dialogo)
    ctx.on("page", novas.append)
    try:
        texto = clicar(link, lambda: novas or avisos or page.url != antes)
        inicio = time.monotonic() - (espera if texto else 0)
        while not novas and not avisos and page.url == antes and time.monotonic() - inicio < espera:
            page.wait_for_timeout(300)
    finally:
        page.remove_listener("dialog", dialogo)
        ctx.remove_listener("page", novas.append)
    if novas or page.url != antes:
        p = novas[0] if novas else page
        p.wait_for_load_state("domcontentloaded")
        return p
    raise RuntimeError(f"o site avisou: {avisos[0]}" if avisos else "a página dos autos não abriu" + (f" (há um aviso por cima: {texto})" if texto else ""))


def baixar_pdf(link, destino, espera=300, aviso=None):
    """Clica no download do próprio site e guarda o PDF, venha ele como arquivo ou aberto na tela.
    Com 'aviso', o site também pode responder que vai gerar o documento e deixar na Área de download: aí devolve 0, sem arquivo.

    Aberto na tela não há download: até a 1.11.0 o ONO esperava os 5 minutos inteiros por ele e desistia com o PDF pronto."""
    page, ctx = link.page, link.page.context
    arquivos, na_tela, antes = [], [], list(ctx.pages)
    ouvir = lambda p: p.on("download", arquivos.append)  # noqa: E731

    def resposta(r):
        if r.url.startswith("http") and "pdf" in (r.headers.get("content-type") or "").lower():   # o leitor de PDF do navegador também responde, por dentro
            try:
                if aviso and r.frame != page.main_frame and r.frame.page == page:   # é o documento que a página dos autos mostra, não os autos
                    return
            except ErroPlaywright:   # veio de aba que ainda está abrindo
                pass
            na_tela.append(r)
    ctx.on("response", resposta)
    ctx.on("page", ouvir)
    ouvir(page)

    def vai_gerar():
        for p in ctx.pages:
            try:
                if "AreaDeDownload" in p.url and p != page or p.get_by_text(aviso).count():
                    return True
            except ErroPlaywright:   # a aba fechou ou trocou de página no meio
                continue
        return False
    try:
        if clicar(link, lambda: arquivos or na_tela):
            raise RuntimeError("há um aviso do site por cima do botão")
        fim = time.monotonic() + espera
        while not arquivos and time.monotonic() < fim:
            if na_tela:   # o arquivo anexado também passa por aqui, e o download dele chega logo depois
                _pausa(ctx, 3000)
                break
            if aviso and vai_gerar():
                return 0
            _pausa(ctx, 300)
        if arquivos:
            caminho = arquivos[0].path()
            if caminho is None:
                raise RuntimeError("Download interrompido pelo navegador.")
            corpo = caminho.read_bytes()
        elif na_tela:
            r = na_tela[-1]
            try:
                corpo = (ctx.request.get(r.url, timeout=espera * 1000) if r.request.method == "GET" else
                         ctx.request.post(r.url, data=r.request.post_data_buffer, headers={"content-type": r.request.headers.get("content-type", "application/x-www-form-urlencoded")}, timeout=espera * 1000)).body()
            except ErroPlaywright:
                corpo = b""
            if corpo[:4] != b"%PDF":   # endereço que só serve uma vez: usa o que a aba já recebeu
                corpo = r.body()
        else:
            raise RuntimeError("o site não entregou o PDF nem avisou que vai gerar" if aviso else f"o site não entregou o PDF em {espera // 60} minutos")
    finally:
        ctx.remove_listener("response", resposta)
        ctx.remove_listener("page", ouvir)
        for p in ctx.pages:   # a aba em que o PDF abriu
            if p not in antes and p != page:
                p.close()
    if corpo[:4] != b"%PDF":
        raise RuntimeError("O tribunal não entregou um PDF.")
    with open(destino, "wb") as f:
        f.write(corpo)
    return len(corpo)
