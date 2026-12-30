# -*- coding: utf-8 -*-
"""Consulta PÚBLICA do e-SAJ, sem login: andamentos dos dois graus e, quando pedido, as decisões que o site mostra a qualquer pessoa.
Serve aos tribunais que ainda dividem os processos entre o eproc (ou o PJe) e o e-SAJ. O número não diz em qual sistema o processo está.

- Autos completos ficam fora: o e-SAJ pede login com código por e-mail. Quem precisa deles manda o PDF.
- O site responde igual para número que não existe e para processo em segredo de justiça.
- Se pedir captcha, para e avisa. O ONO não resolve captcha.
Mesmo formato do consulta_eproc ({numero: {"linhas", "avisos", "graus_nao_lidos"}}).
Uso: py consulta_esaj.py <numero> [--baixar-decisoes]"""
import json, os, re, sys, traceback
import robo_pauta as rp
import consultar_movimentacoes as cm

# J.TR -> (tribunal, endereço, consultas públicas por grau)
TRIBUNAIS = {
    "8.26": ("TJSP", "https://esaj.tjsp.jus.br/", (("cpopg", "1º grau"), ("cposg", "2º grau"))),
    "8.06": ("TJCE", "https://esaj.tjce.jus.br/", (("cpopg", "1º grau"),)),
    "8.02": ("TJAL", "https://www2.tjal.jus.br/", (("cpopg", "1º grau"),)),
    "8.04": ("TJAM", "https://consultasaj.tjam.jus.br/", (("cpopg", "1º grau"),)),
    "8.01": ("TJAC", "https://esaj.tjac.jus.br/", (("cpopg", "1º grau"),)),
}
RX = re.compile(r"(\d{7}-\d{2}\.\d{4})\.(\d)\.(\d{2})\.(\d{4})")
MAX_PROCESSOS, MAX_PAGINAS, MAX_DOCS = 6, 80, 60


class PediuCaptcha(Exception):
    pass


def log(m):
    rp.log("[E-SAJ] " + m)


def tribunal_do_numero(numero):
    m = RX.fullmatch(numero or "")
    return TRIBUNAIS.get(f"{m[2]}.{m[3]}") if m else None


JS_TELA = r"""() => {
  const T = e => e ? (e.innerText || e.textContent || '').trim().replace(/\s+/g, ' ') : '';
  const q = s => document.querySelector(s);
  return {
    aviso: T(q('#mensagemRetorno')),
    processo: !!q('.unj-entity-header') && !q('#listagemDeProcessos'),
    links: [...document.querySelectorAll('#listagemDeProcessos a[href*="show.do"], a.linkProcesso[href*="show.do"]')].map(a => a.href),
    codigos: [...document.querySelectorAll('input#processoSelecionado')].map(e => e.value).filter(Boolean),
    captcha: [...document.querySelectorAll('iframe, div')].some(e => e.offsetParent !== null && /recaptcha|hcaptcha|turnstile/i.test((e.src || '') + ' ' + e.className) && e.getBoundingClientRect().height > 60),
    senha: !!q('#popupSenha, #popupModalDiv') && !q('#numeroProcesso, #classeProcesso') && !!q('#senhaProcesso'),
  }; }"""

# a capa e as movimentações da página aberta; "Exibir movimentações" e "Mais" são pedidos ao próprio site, como o botão faz
JS_PROCESSO = r"""async ([sistema, maximo]) => {
  const T = e => e ? (e.innerText || e.textContent || '').trim().replace(/\s+/g, ' ') : '';
  const q = (s, r) => (r || document).querySelector(s), qq = (s, r) => [...(r || document).querySelectorAll(s)];
  const capa = {numero: T(q('#numeroProcesso')), classe: T(q('#classeProcesso')), assunto: T(q('#assuntoProcesso')), foro: T(q('#foroProcesso')), vara: T(q('#varaProcesso')),
    orgao: T(q('#orgaoJulgadorProcesso')), distribuicao: T(q('#dataHoraDistribuicaoProcesso')), situacao: [...new Set(qq('#labelSituacaoProcesso, .unj-tag').map(T).filter(Boolean))].slice(0, 6)};
  if (!capa.numero) capa.numero = (T(q('span.unj-larger')).match(/\d{7}-\d{2}\.\d{4}\.\d\.\d{2}\.\d{4}/) || [''])[0];
  const ler = tr => {
    const td = qq('td', tr); if (td.length < 3) return null;
    const c = td[td.length - 1], a = q('a.linkMovVincProc', c) || q('a.linkMovVincProc', tr), i = q('span[style*="italic"]', c);
    const obs = T(i); let titulo = a ? T(q('a.linkMovVincProc', c) || a) : '';
    if (!titulo) titulo = [...c.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent.trim()).filter(Boolean).join(' ').replace(/\s+/g, ' ');
    if (!titulo) titulo = T(c).slice(0, 200);
    const h = a ? (a.getAttribute('href') || '') : '';
    return {data: T(td[0]), titulo, obs: obs.slice(0, 1200), doc: a ? ((a.id || '').match(/(\d+)$/) || [''])[0] : '', url: /abrirDocumentoVinculadoMovimentacao\.do/.test(h) ? new URL(h, location.href).href : ''}; };
  const SEL = 'tr.containerMovimentacao, tr.movimentacaoProcesso, tr.fundoClaro, tr.fundoEscuro';
  let completa = true, linhas = qq('#tabelaTodasMovimentacoes tr');
  const codigo = new URL(location.href).searchParams.get('processo.codigo') || (q('input[name="cdProcesso"]') || {}).value || ((q('a[href*="processo.codigo="]') || {href: ''}).href.match(/processo\.codigo=([^&]+)/) || ['', ''])[1];
  if (!linhas.length && codigo) {
    const pedir = async cursor => {
      const r = await fetch(`/${sistema}/carregarMovimentacoesAjax.do?${sistema === 'cpopg' ? 'processo.codigo' : 'cdProcesso'}=${encodeURIComponent(codigo)}${cursor ? '&cursor=' + encodeURIComponent(cursor) : ''}`, {headers: {'X-Requested-With': 'XMLHttpRequest'}});
      if (!r.ok) throw new Error('movimentações: HTTP ' + r.status);
      const t = await r.text(); if (/mensagemErroMovimentacoes/.test(t)) throw new Error('o site não mostrou as movimentações');
      return new DOMParser().parseFromString(/<tr/i.test(t) && !/<table/i.test(t) ? `<table><tbody>${t}</tbody></table>` : t, 'text/html'); };
    // de onde continuar: o 1º grau diz num campo e numa linha escondida; o 2º, no botão "Mais" e em outra linha escondida
    const proximo = d => { const meta = q('#metaPaginaMovimentacoes', d); if (meta) return meta.dataset.temMaisPaginas === 'true' ? meta.dataset.cursor || '' : '';
      return (q('input#cursorMovimentacoesPaginado', d) || {}).value || (q('tr#trCursorMovimentacoes', d) || {dataset: {}}).dataset.cursor || (q('#linkMaisRecolherMovimentacoes', d) || {dataset: {}}).dataset.cursor || ''; };
    let d = await pedir(''), vistos = new Set(), n = 1, cursor = proximo(d);
    linhas = qq(SEL, d);
    while (cursor && !vistos.has(cursor) && n < maximo) {
      vistos.add(cursor); n++; await new Promise(s => setTimeout(s, 250));
      d = await pedir(cursor); const novas = qq(SEL, d); if (!novas.length) break;
      linhas.push(...novas); cursor = proximo(d); }
    completa = !cursor || vistos.has(cursor);
  }
  if (!linhas.length) { linhas = qq('#tabelaUltimasMovimentacoes tr'); completa = false; }
  return {capa, completa, movs: linhas.map(ler).filter(m => m && /\d{2}\/\d{2}\/\d{4}/.test(m.data)), segredo: /segredo de justi/i.test(T(q('.unj-entity-header')) + ' ' + capa.situacao.join(' '))}; }"""


def buscar(page, base, sistema, numero):
    """Abre a consulta pública e devolve os endereços dos processos achados. [] = o site disse que não há nada com esse número."""
    m = RX.fullmatch(numero)
    resp = page.goto(f"{base}{sistema}/open.do", wait_until="domcontentloaded", timeout=45000)
    if resp and resp.status >= 400:
        raise RuntimeError(f"o e-SAJ respondeu com o erro {resp.status}")
    page.fill("#numeroDigitoAnoUnificado", m[1], timeout=15000)   # pelo formulário da página, que monta o pedido do jeito dela
    page.fill("#foroNumeroUnificado", m[4], timeout=5000)
    page.locator("#botaoConsultarProcessos, #pbConsultar, input[name='pbEnviar'], input[type=submit][value^='Consultar' i], input[type=submit][value^='Pesquisar' i], button:has-text('Consultar')").filter(visible=True).first.click(timeout=15000, no_wait_after=True)
    t = {}
    for _ in range(90):   # até 45 s: a resposta é outra página
        page.wait_for_timeout(500)
        if "/search.do" not in page.url and "/show.do" not in page.url:
            continue
        try:
            t = page.evaluate(JS_TELA)
        except Exception:   # a página ainda está trocando
            if page.is_closed():
                raise
            continue
        if t["processo"] or t["links"] or t["codigos"] or t["aviso"] or t["senha"] or t["captcha"]:
            break
    if not t:
        raise RuntimeError("o e-SAJ demorou demais a responder")
    if t["captcha"]:
        raise PediuCaptcha()
    if t["senha"]:
        return ["senha"]
    if t["processo"]:
        return ["aqui"]
    if t["links"] or t["codigos"]:
        return list(dict.fromkeys(t["links"] or [f"{base}{sistema}/show.do?processo.codigo={c}" for c in t["codigos"]]))[:MAX_PROCESSOS]
    if re.search(r"não existem informações|não foi encontrad|nenhum", t["aviso"], re.I):
        return []
    raise RuntimeError(f"o e-SAJ não abriu a consulta{': ' + t['aviso'][:120] if t['aviso'] else ''}")


def data_iso(t):
    m = re.search(r"(\d{2})/(\d{2})/(\d{4})", t or "")
    return f"{m[3]}-{m[2]}-{m[1]}" if m else ""


def linhas_de(d, numero, tribunal, rotulo, prefixo):
    linhas = []
    for k, x in enumerate(reversed(d["movs"]), 1):   # a tela vem do mais novo para o mais antigo
        titulo = x["titulo"] + (f" - {x['obs']}" if x["obs"] else "")
        linhas.append({"id": f"{prefixo}{k}", "id_unico": x["doc"], "titulo": titulo, "tipo": x["titulo"], "data": data_iso(x["data"]), "documento": bool(x["doc"]), "anexo_de": None,
                       "processo": numero, "grau": rotulo, "categoria": cm.categoria(x["titulo"]), "evento": k, "tribunal": tribunal, "_url": x["url"]})
    return linhas


def baixar_publicos(ctx, page, base, linhas, numero):
    """As decisões que o site abre sem senha. Só funciona depois de a página ter listado as movimentações nesta sessão."""
    pasta = os.path.join(cm.SAIDA, numero)
    feitos = fechados = 0
    for l in reversed([l for l in linhas if l["documento"] and l["categoria"] in cm.DESTAQUE]):   # as mais novas primeiro
        if not l["_url"]:
            fechados += 1
            continue
        if feitos >= MAX_DOCS:
            break
        os.makedirs(pasta, exist_ok=True)
        nome = re.sub(r'[\\/:*?"<>|]', "-", f"{l['data'][:10]} - {l['grau']} - {l['categoria']} - {l['tipo'][:50]} - {l['id_unico']}.pdf")
        destino = os.path.join(pasta, nome)
        if not os.path.exists(destino):
            try:
                html = ctx.request.get(l["_url"], headers={"referer": page.url}, timeout=60000).text()
                p = re.search(r'"parametros":"([^"]+)"', html)
                if not p:
                    raise RuntimeError("o site não abriu o documento")
                corpo = ctx.request.get(f"{base}pastadigital/getPDF.do?{p[1].encode().decode('unicode_escape') if chr(92) in p[1] else p[1]}", timeout=90000).body()
                if corpo[:4] != b"%PDF":
                    raise RuntimeError("o site não entregou o PDF")
                with open(destino, "wb") as f:
                    f.write(corpo)
                page.wait_for_timeout(300)
            except Exception as e:
                l["arquivo"] = f"falhou: {str(e).splitlines()[0][:80] if str(e) else e.__class__.__name__}"
                continue
        l["arquivo"] = destino
        feitos += 1
    return feitos, fechados


def consultar(ctx, page, numero, baixar):
    nome, base, consultas = tribunal_do_numero(numero)
    r = {"linhas": [], "avisos": [], "graus_nao_lidos": [], "onde": f"e-SAJ do {nome}, consulta pública"}
    achei, vistos = False, []
    ordem = sorted(consultas, key=lambda c: (c[1] == "1º grau") == numero.endswith("0000"))   # número que nasce no 2º grau: começa por lá
    for sistema, rotulo in ordem:
        try:
            achados = buscar(page, base, sistema, numero)
        except PediuCaptcha:
            r["graus_nao_lidos"].append(rotulo)
            r["avisos"].append(f"o e-SAJ do {nome} pediu captcha no {rotulo}, e o ONO não resolve captcha")
            continue
        except Exception as e:
            if page.is_closed():
                raise
            r["graus_nao_lidos"].append(rotulo)
            r["avisos"].append(f"{rotulo}: {str(e).splitlines()[0][:160] if isinstance(e, RuntimeError) else 'o e-SAJ não respondeu'}")
            continue
        vistos.append(rotulo)
        if achados == ["senha"]:
            r["avisos"].append(f"no {rotulo} o e-SAJ pede a senha do processo (segredo de justiça)")
            r["graus_nao_lidos"].append(rotulo)
            continue
        for i, u in enumerate(achados):
            if u != "aqui":
                page.goto(u, wait_until="domcontentloaded", timeout=60000)
            d = page.evaluate(JS_PROCESSO, [sistema, MAX_PAGINAS])
            if not d["movs"]:
                r["avisos"].append(f"{rotulo}: abri o processo, mas o site não mostrou movimentações")
                continue
            achei = True
            novas = linhas_de(d, numero, nome, rotulo, f"{sistema[-3]}{i}-")
            r["linhas"] += novas
            c = d["capa"]
            r.setdefault("capas", []).append({"grau": rotulo, **{k: c[k] for k in ("classe", "assunto", "foro", "vara", "orgao", "distribuicao") if c[k]}, "situacao": ", ".join(c["situacao"])})
            log(f"{numero}: {nome} {rotulo}, {len(novas)} movimentações")
            if not d["completa"]:
                r["avisos"].append(f"{rotulo}: li só as movimentações mais novas")
            if baixar:
                feitos, fechados = baixar_publicos(ctx, page, base, novas, numero)
                if feitos:
                    log(f"{numero}: {feitos} decisões baixadas")
                if fechados:
                    r["avisos"].append(f"{rotulo}: {fechados} decisões só abrem com login no e-SAJ e não foram lidas")
    if not achei and not r["graus_nao_lidos"]:
        r["avisos"].append(f"não encontrado no e-SAJ do {nome}. Procurei em {' e '.join(vistos)}. O site responde assim também para processo em segredo de justiça")
        r["nao_achei"] = True
    for l in r["linhas"]:
        l.pop("_url", None)
    r["linhas"].sort(key=lambda l: l["data"])
    r["graus_nao_lidos"] = list(dict.fromkeys(r["graus_nao_lidos"]))
    return r


def main():
    numeros, baixar = [a for a in sys.argv[1:] if RX.fullmatch(a)], "--baixar-decisoes" in sys.argv
    if not numeros:
        print(__doc__); return
    res = {}
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        ctx, page = rp.abrir_contexto(pw, rp.ler_config(), True)
        for n in numeros:
            log(f"{n}: consultando...")
            try:
                res[n] = consultar(ctx, page, n, baixar)
            except Exception as e:
                res[n] = {"erro": f"o e-SAJ não respondeu ({e.__class__.__name__})"}
                log(f"{n}: ERRO\n{traceback.format_exc()[-800:]}")
        ctx.close()
    with open(os.path.join(cm.SAIDA, f"_ultima_consulta{rp.SUFIXO}.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1, default=str)
    for n, r in res.items():
        print(f"{n}: {len(r.get('linhas') or [])} itens" + (f" • {'; '.join(r.get('avisos') or [])}" if r.get("avisos") else ""), flush=True)


if __name__ == "__main__":
    main()
