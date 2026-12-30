# -*- coding: utf-8 -*-
"""Conferência de processos nos PJe 2.x de TJ/TRF que NÃO são TRT: TJPE (1º grau, 2º grau e Turmas Recursais) e TRF5 (1º grau).
Mesmo formato de retorno do consulta_eproc.consultar_lote ({numero: {"linhas", "avisos"}}), para o novidades.py.
Login pelo PDPJ (Login.preencher_sso do robo_pauta: envia a senha UMA vez e respeita a trava de bloqueio).
Só a 1ª página da linha do tempo (~30 eventos mais novos). O TJPE tem um endereço para o 1º grau e outro para o 2º grau e as Turmas Recursais, com o mesmo login."""
import macros_ono as macro
import re, time, traceback
from urllib.parse import urlparse
import robo_pauta as rp
import consulta_eproc as ce

PAUSA = 2
MESES = {m: i + 1 for i, m in enumerate("jan fev mar abr mai jun jul ago set out nov dez".split())}
# J.TR do número CNJ -> (tribunal, base do PJe, URL que cai no SSO do PDPJ)
TRIBUNAIS = {"8.17": ("TJPE", "https://pje.cloud.tjpe.jus.br/1g", "https://pje.cloud.tjpe.jus.br/1g/login.seam"),
             "4.05": ("TRF5", "https://pje1g.trf5.jus.br/pje", "https://pje1g.trf5.jus.br/pje/login.seam")}
SEGUNDO_GRAU = {"8.17": ("https://pje.cloud.tjpe.jus.br/2g", "https://pje.cloud.tjpe.jus.br/2g/login.seam")}
RX = re.compile(r"(\d{7})-(\d{2})\.(\d{4})\.(\d)\.(\d{2})\.(\d{4})")
SUBIU = re.compile(r"(remet|remess|encaminh).{0,90}(inst[âa]ncia superior|superior inst[âa]ncia|grau de recurso|2º grau|segundo grau|segunda inst[âa]ncia|tribunal de justi[çc]a|turmas? recursa|col[ée]gio recursal)", re.I)


def log(m):
    rp.log("[PJE2] " + m)


def tribunal_do_numero(numero):
    m = RX.search(numero or "")
    return TRIBUNAIS[f"{m[4]}.{m[5]}"][0] if m and f"{m[4]}.{m[5]}" in TRIBUNAIS else None


def graus_do_numero(numero):
    """[(grau, endereço, tela de login)], na ordem em que vale a pena procurar. Final 0000 e 9xxx nascem no 2º grau ou nas Turmas Recursais."""
    m = RX.search(numero)
    chave = f"{m[4]}.{m[5]}"
    graus = [("1º grau", *TRIBUNAIS[chave][1:])] + ([("2º grau", *SEGUNDO_GRAU[chave])] if chave in SEGUNDO_GRAU else [])
    return graus[::-1] if m[6] == "0000" or m[6][0] == "9" else graus


def subiu(linhas):
    return any(l["grau"] == "1º grau" and SUBIU.search(l["titulo"]) for l in linhas)


def tribunais_ativos(cfg):
    """[eproc] tribunais_pje2 = TJPE, TRF5"""
    v = cfg.get("eproc", "tribunais_pje2", fallback="") if cfg.has_section("eproc") else ""
    nomes = {t[0] for t in TRIBUNAIS.values()}
    return [t.strip().upper() for t in re.split(r"[,; ]+", v) if t.strip().upper() in nomes]


@rp.com_vez
def entrar(page, login, login_url, base):
    """Abre o login do tribunal e deixa o SSO do PDPJ preencher (uma tentativa). True se chegou ao painel."""
    host = urlparse(base).netloc
    login.tribunal = next((t[0] for t in TRIBUNAIS.values() if urlparse(t[1]).netloc == host), "")
    login.motivo = ""
    abrir = lambda: page.goto(login_url, wait_until="domcontentloaded", timeout=45000)
    try:
        resp = abrir()
    except Exception:
        if page.is_closed():
            raise
        resp = None
    if resp is None or resp.status >= 500 or rp.site_recusou(page, resp):
        rp.limpar_site(page, host, login)
        resp = abrir()
        if resp and (resp.status >= 500 or rp.site_recusou(page, resp)):
            login.motivo = f"o site do {login.tribunal} respondeu com o erro {resp.status}, mesmo depois de apagar os cookies e o cache"
            return False
    for _ in range(40):
        page.wait_for_timeout(2000)
        u = page.url
        if urlparse(u).netloc == host and "login.seam" not in u:
            return True
        if urlparse(u).netloc == rp.SSO_HOST:
            login.preencher_sso(page)
        if login.senha_recusada:
            return False
    return False


JS_TIMELINE = r"""() => {
  const raiz = document.getElementById('divTimeLine:eventosTimeLineElement');
  if (!raiz) return null;
  const out = []; let data = '';
  for (const el of raiz.children) {
    if (el.classList.contains('data')) { const s = el.querySelector('.data-interna'); if (s) data = s.innerText.trim(); continue; }
    if (!el.classList.contains('interno')) continue;
    const movs = [...el.querySelectorAll('.texto-movimento')].map(e => e.innerText.trim()).filter(Boolean);
    const docs = [...el.querySelectorAll('.anexos a span')].map(e => e.innerText.trim()).filter(Boolean);
    const h = el.querySelector('small.text-muted');
    out.push({data, hora: h ? h.innerText.trim() : '', movs, docs});
  }
  return out;
}"""


def data_iso(txt, hora):
    m = re.match(r"(\d{1,2}) (\w{3}) (\d{4})", txt or "")
    if not m or m[2].lower() not in MESES:
        return ""
    return f"{m[3]}-{MESES[m[2].lower()]:02d}-{int(m[1]):02d}T{hora or '00:00'}:00"


def ler_timeline(p2, segundos=20):
    for _ in range(segundos):   # a linha do tempo carrega por AJAX
        itens = p2.evaluate(JS_TIMELINE)
        if itens:
            return itens
        p2.wait_for_timeout(1000)
    return []


def linhas_do_processo(numero, tribunal, itens, grau="1º grau"):
    linhas, ev = [], "ev" if grau == "1º grau" else "2g-ev"
    for k, it in enumerate(reversed(itens), 1):   # a tela vem do mais novo para o mais antigo
        data = data_iso(it["data"], it["hora"])
        titulo = "; ".join(it["movs"]) or (it["docs"][0] if it["docs"] else "")
        if not data or not titulo:
            continue
        linhas.append({"id": f"{ev}{k}", "id_unico": "", "titulo": titulo, "tipo": "evento", "data": data, "documento": False,
                       "anexo_de": None, "processo": numero, "grau": grau, "categoria": ce.categoria(titulo),
                       "evento": k, "tribunal": tribunal})
        for d in it["docs"]:
            nome = d.split(" - ", 1)[-1]
            linhas.append({"id": d.split(" - ")[0], "id_unico": f"{ev}{k}-{d}", "titulo": f"{nome} - {titulo}", "tipo": nome,
                           "data": data, "documento": True, "anexo_de": f"{ev}{k}", "processo": numero, "grau": grau,
                           "categoria": ce.categoria(titulo, ""), "evento": k, "tribunal": tribunal})
    return linhas


def abrir_autos(ctx, page, base, numero):
    """Pesquisa o número e abre os autos digitais; devolve a página dos autos."""
    m = RX.search(numero)
    page.goto(base + "/Processo/ConsultaProcesso/listView.seam", wait_until="domcontentloaded", timeout=45000)
    link = macro.buscar_pje(page, m)
    return macro.abrir_autos(ctx, page, link)


def consultar_lote(ctx, page, numeros, cfg=None, corte=None):
    cfg = cfg or rp.ler_config()
    cpf = rp.cpf_do_config(cfg)
    login = rp.Login(cpf, rp.obter_senha(cpf), True)
    res = {n: {"linhas": [], "avisos": []} for n in numeros}
    por_trib = {}
    for n in numeros:
        m = RX.search(n)
        if m and f"{m[4]}.{m[5]}" in TRIBUNAIS:
            por_trib.setdefault(f"{m[4]}.{m[5]}", []).append(n)
        else:
            res[n]["avisos"].append("não é processo do PJe TJPE/TRF5")
    for jtr, lista in por_trib.items():
        trib, base, login_url = TRIBUNAIS[jtr]
        if not entrar(page, login, login_url, base):
            for n in lista:
                res[n]["avisos"].append(f"{trib}: sem acesso (login não concluído{login.motivo and ': ' + login.motivo})")
            log(f"{trib}: login não concluído{login.motivo and ': ' + login.motivo} — parei")
            continue
        for n in lista:
            time.sleep(PAUSA)
            nao_tem = []
            try:
                for grau, base, login_url in graus_do_numero(n):
                    if grau == "2º grau" and not entrar(page, login, login_url, base):
                        nao_tem.append(f"{grau}: sem acesso")
                        continue
                    try:
                        p2 = abrir_autos(ctx, page, base, n)
                    except macro.BuscaEncerrada as e:
                        nao_tem.append(f"{grau}: {e}")
                        continue
                    try:
                        itens = ler_timeline(p2)
                    finally:
                        if p2 != page:
                            p2.close()
                    res[n]["linhas"] = linhas_do_processo(n, trib, itens, grau)
                    res[n]["instancia"] = f"{trib} {grau}"
                    if not itens:
                        res[n]["avisos"].append("linha do tempo vazia")
                    log(f"{n}: {trib} {grau} — {len(itens)} eventos")
                    break
                else:
                    res[n]["avisos"].append(f"{trib}: {'; '.join(nao_tem)}")
                    log(f"{n}: {trib}: {'; '.join(nao_tem)}")
            except Exception as e:
                res[n]["avisos"].append(f"{trib}: {e.__class__.__name__}: {str(e)[:150]}")
                log(f"{n}: ERRO\n{traceback.format_exc()[-600:]}")
    return res
