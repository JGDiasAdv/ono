"""1.12.0: puxar tudo o que a pessoa mandar. Nada aqui acessa tribunal."""
import http.server, json, re, threading, time
import pytest
from playwright.sync_api import sync_playwright
from test_ono import C, CPF, K, N1, N2, T, cnj, esperar, p, limpo, pedidos, resp   # noqa: F401
from test_tribunais import ate, rede   # noqa: F401


# ---------------------------------------------------------------- TRT: TST, 2º grau e despacho de perícia
def _trt(monkeypatch, linhas, sem=()):
    import baixar_processo as bp, consultar_movimentacoes as cm, robo_pauta as rp
    g = {"v": "", "entrou": [], "esqueceu": []}
    monkeypatch.setattr(bp, "entrar_primeiro", lambda *a: g.update(v="primeirograu") or True)
    monkeypatch.setattr(bp, "entrar_grau", lambda pg, l, b, grau: g["entrou"].append((b, grau)) or g.update(v=grau) or grau not in sem)
    monkeypatch.setattr(cm, "ids_do_processo", lambda pg, n: ([9], 200) if linhas.get(g["v"]) else ([], 204))
    monkeypatch.setattr(bp, "ler_api", lambda pg, r: {"status": 200, "json": linhas[g["v"]]})
    monkeypatch.setattr(rp, "esquecer_grau", lambda pg, h: g["esqueceu"].append(h)); monkeypatch.setattr(rp, "log", lambda m: None)

    class L: senha_recusada, _senha_enviada = False, 1
    return cm.consultar(None, None, None, None, L(), cnj(5), False), g


def test_movimentacoes_vao_ao_tst_so_quando_o_processo_subiu(monkeypatch):
    mov = lambda t, d: {"id": 1, "titulo": t, "data": d}  # noqa: E731
    r, g = _trt(monkeypatch, {"primeirograu": [mov("Sentença", "2026-01-01")], "segundograu": [mov("Remetidos os autos para Tribunal Superior do Trabalho para processar recurso", "2026-06-05")], "tst": [mov("Conclusos para voto", "2026-09-01")]})
    assert [x["grau"] for x in r["linhas"]] == ["1º grau", "2º grau", "TST"] and r["avisos"] == [] and g["entrou"][-1] == ("https://pje.tst.jus.br", "tst")
    assert g["esqueceu"] == ["pje.trt6.jus.br"]
    r, g = _trt(monkeypatch, {"primeirograu": [mov("Sentença", "2026-01-01")], "segundograu": [mov("Publicado o acórdão", "2026-06-05")]})
    assert [x[1] for x in g["entrou"]] == ["segundograu"] and r["graus_nao_lidos"] == []
    r, g = _trt(monkeypatch, {"primeirograu": [mov("x", "1")], "segundograu": [mov("Remetidos os autos ao TST", "2")]}, sem=("tst",))
    assert r["graus_nao_lidos"] == ["TST"] and r["avisos"] == ["não entrei no TST"]


def test_processo_so_do_segundo_grau_nao_aparece_como_falha(monkeypatch):
    from ono import aovivo
    r, _ = _trt(monkeypatch, {"segundograu": [{"id": 1, "titulo": "Distribuído", "data": "2026-01-01"}]})
    assert r["avisos"] == ["este processo está só no 2º grau"] and not aovivo._FALHA.search(f"94 itens • {r['avisos'][0]}")
    r, _ = _trt(monkeypatch, {}); assert "não encontrado no 1º grau" in r["avisos"][0]


def test_despacho_que_marca_pericia_e_lido():
    import consultar_movimentacoes as cm
    assert cm.categoria_do_item({"titulo": "Perícia médica designada", "tipo": "Despacho", "documento": True, "anexo_de": None}) == "Despacho"
    assert cm.categoria_do_item({"titulo": "Laudo pericial", "tipo": "Laudo", "documento": True, "anexo_de": None}) == "Laudo / perícia"
    assert cm.categoria_do_item({"titulo": "Laudo pericial", "tipo": "Despacho", "documento": True, "anexo_de": 5}) == "Laudo / perícia"


# ---------------------------------------------------------------- e-SAJ, consulta pública
@pytest.fixture()
def esaj(tmp_path, monkeypatch):
    import consulta_esaj as es, consultar_movimentacoes as cm, navegador, robo_pauta as rp
    from esaj_falso import Esaj
    monkeypatch.setattr(cm, "SAIDA", str(tmp_path / "mov")); monkeypatch.setattr(rp, "log", lambda m: None); sites = []

    def fazer(n, baixar=False, **k):
        s = Esaj(**k); sites.append(s); nome, _, graus = es.TRIBUNAIS["8.26"]
        monkeypatch.setitem(es.TRIBUNAIS, "8.26", (nome, s.base, graus))
        with sync_playwright() as pw:
            ctx, pg = navegador.abrir(pw, tmp_path / "x")
            try: return es.consultar(ctx, pg, n, baixar), s
            finally: ctx.close()
    yield fazer
    for s in sites: s.fechar()


S1, S2 = cnj(50, j=8, tr=26, o=53), cnj(51, j=8, tr=26, o=0)


def test_esaj_le_os_dois_graus_ate_a_ultima_pagina(esaj):
    r, s = esaj(S1, True, primeiro={S1: ["1A"]}, segundo={S1: ["R1", "R2"]})
    assert [(x["data"], x["grau"], x["tipo"]) for x in r["linhas"]] == [
        ("2026-01-02", "1º grau", "Distribuído Livremente"), ("2026-02-01", "2º grau", "Distribuído"), ("2026-02-01", "2º grau", "Distribuído"), ("2026-03-05", "1º grau", "Juntada de Petição"),
        ("2026-11-09", "1º grau", "Decisão"), ("2026-11-10", "1º grau", "Sentença Registrada"), ("2026-12-20", "2º grau", "Conclusos ao Relator"), ("2026-12-20", "2º grau", "Conclusos ao Relator")], r["linhas"]
    sent = r["linhas"][5]; assert "Julgo procedente em parte" in sent["titulo"] and sent["categoria"] == "Sentença" and open(sent["arquivo"], "rb").read() == b"%PDF-1.4 77" and "_url" not in sent
    assert r["avisos"] == ["1º grau: 1 decisões só abrem com login no e-SAJ e não foram lidas"] and r["graus_nao_lidos"] == [] and not r.get("nao_achei")
    assert r["capas"][0]["vara"] == "2ª Vara" and "consulta pública" in r["onde"]


def test_esaj_nao_achou_captcha_erro_e_senha(esaj):
    r, s = esaj(S2); assert r["nao_achei"] and "não encontrado no e-SAJ do TJSP" in r["avisos"][0] and "segredo de justiça" in r["avisos"][0]
    assert s.pedidos[0].startswith("/cposg/")   # número que nasce no 2º grau: começa por lá
    r, _ = esaj(S1, captcha=True); assert r["graus_nao_lidos"] == ["1º grau", "2º grau"] and "não resolve captcha" in r["avisos"][0] and not r.get("nao_achei") and not r["linhas"]
    r, _ = esaj(S1, erro=503); assert "erro 503" in r["avisos"][0] and len(r["graus_nao_lidos"]) == 2 and not r.get("nao_achei")
    r, _ = esaj(S1, senha=True); assert "senha do processo" in r["avisos"][0] and not r.get("nao_achei")


# ---------------------------------------------------------------- TJPE: 1º grau, 2º grau e Turmas Recursais
P1, P9 = cnj(60, j=8, tr=17, o=2001), cnj(61, j=8, tr=17, o=9003)


@pytest.fixture()
def tjpe(tmp_path, monkeypatch):
    """PJe de mentira com os dois endereços. 'onde' diz em qual grau está cada processo e o que a linha do tempo mostra."""
    import baixar_tjpe as t, macros_ono as mac, navegador, robo_pauta as rp
    from reportlab.pdfgen import canvas
    import io
    C.salvar({"cpf": CPF})

    def folha(txt):
        b = io.BytesIO(); c = canvas.Canvas(b); c.drawString(50, 700, txt); c.save(); return b.getvalue()

    def rodar(n, onde, resposta="tabela vazia", sem_login=(), espera=90, calma=2, pdf_falha=(), direto=()):
        v = {"buscas": [], "login": [], "fala": [], "fim": 0, "area": 0}
        tl = lambda movs: "<div id='divTimeLine:eventosTimeLineElement'>" + "".join(f"<div class='data'><span class='data-interna'>{d}</span></div><div class='interno'><div class='texto-movimento'>{m}</div><small class='text-muted'>10:00</small></div>" for d, m in movs) + "</div>"  # noqa: E731

        def rota(r):
            u = r.request.url; g = "2g" if "/2g/" in u else "1g"
            if "/baixar" in u:
                if g in pdf_falha: return r.fulfill(headers={"Content-Type": "application/pdf", "Content-Disposition": "attachment; filename=a.pdf"}, body=b"erro")
                return r.fulfill(headers={"Content-Type": "application/pdf", "Content-Disposition": "attachment; filename=a.pdf"}, body=folha(f"autos do {g} {n}"))
            if "/na-hora" in u: return r.fulfill(headers={"Content-Type": "application/pdf"}, body=folha(f"autos do {g} {n}"))
            if "/documento" in u: time.sleep(.4); return r.fulfill(headers={"Content-Type": "application/pdf"}, body=folha("um documento só"))
            if "ConsultaProcesso" in u:
                if r.request.method == "POST":
                    v["buscas"].append(g); h = f"<a target=_blank href='/{g}/autos'>{n}</a>" if g in onde else {"tabela vazia": "", "zero": "0 resultados encontrados", "muda": ""}[resposta]
                    return r.fulfill(status=503 if resposta == "muda" and g not in onde else 200, content_type="text/html; charset=utf-8", body=h)
                h = "".join(f"<input id='fPP:numeroProcesso:{c}'>" for c in ("numeroSequencial", "numeroDigitoVerificador", "Ano", "NumeroOrgaoJustica")) + \
                    "<button id='fPP:searchProcessos' onclick=\"fetch(location.href,{method:'POST'}).then(r=>r.text()).then(t=>document.getElementById('fPP:processosTable').innerHTML=t)\">ok</button><div id='fPP:processosTable'></div>"
            elif "/autos" in u:
                h = tl(onde[g]) + "<a href='#' title='Download autos do processo'>baixar</a>" + (f"<input type=button value=Download onclick=\"let q=document.createElement('iframe');q.src='/{g}/documento';document.body.append(q);setTimeout(()=>window.open('/{g}/na-hora'),1500)\">" if g in direto else "<input type=button value=Download onclick=\"document.body.append('O documento será gerado')\">")
            elif "AreaDeDownload" in u:
                v["area"] += 1; h = f"<form id=f method=post action='/{g}/baixar'></form><table><tr><td>{n}</td><td>100%</td><td><a href='#' onclick=\"document.getElementById('f').submit();return false\">Download</a></td></tr></table>"
            else: h = "painel"
            r.fulfill(content_type="text/html; charset=utf-8", body=f"<html><body>{h}</body></html>")

        def abrir(pw, cfg, visivel=None, **extra):
            ctx, page = navegador.abrir(pw, tmp_path / "perfil", proxy={"server": "http://127.0.0.1:9"}, **extra); ctx.route("**/*", rota); ctx.set_default_timeout(8000)
            return ctx, page
        achar = mac.localizar_autos.__wrapped__ if hasattr(mac.localizar_autos, "__wrapped__") else mac.localizar_autos
        def ja(page, *a, **k): return achar(page, *a, espera=espera, **k)
        ja.__wrapped__ = achar
        monkeypatch.setattr(mac, "localizar_autos", ja); monkeypatch.setattr(mac, "SEM_LINHA", calma); monkeypatch.setattr(rp, "abrir_contexto", abrir); monkeypatch.setattr(t.time, "sleep", lambda s: None)
        from playwright.sync_api import APIRequestContext
        monkeypatch.setattr(APIRequestContext, "get", lambda s, u, **k: type("R", (), {"body": lambda s: folha(f"autos {n}" if "/na-hora" in u else "um documento só")})())   # a rede do teste não passa pelas rotas
        monkeypatch.setattr(t.c2, "entrar", lambda pg, l, lurl, base: v["login"].append(base[-2:]) or base[-2:] not in sem_login)
        monkeypatch.setattr(rp, "log", v["fala"].append); monkeypatch.setattr(t, "log", v["fala"].append); monkeypatch.setattr("sys.argv", ["x", str(tmp_path), n])
        try: t.main()
        except SystemExit as x: v["fim"] = x.code
        v["mov"] = K.ler_json(tmp_path / f"{n}_movimentos.json"); v["pdf"], v["pdf2"] = tmp_path / f"{n}.pdf", tmp_path / f"{n}-2g.pdf"
        return v
    return rodar


def test_tjpe_turma_recursal_e_procurada_primeiro_no_2_grau(tjpe):
    v = tjpe(P9, {"2g": [("20 dez 2026", "Conclusos para julgamento"), ("3 nov 2026", "Distribuído por sorteio")]})
    assert v["buscas"] == ["2g"] == v["login"] and v["pdf"].read_bytes()[:4] == b"%PDF" and v["fim"] == 0, v["fala"]
    assert [(l["data"][:10], l["grau"], l["titulo"]) for l in v["mov"]["linhas"]] == [("2026-11-03", "2º grau", "Distribuído por sorteio"), ("2026-12-20", "2º grau", "Conclusos para julgamento")]
    assert v["mov"]["grau_do_pdf"] == "2º grau" and v["mov"]["graus_nao_lidos"] == [] and v["mov"]["avisos"] == []


def test_tjpe_que_entrega_o_pdf_na_hora_em_outra_aba(tjpe):
    """23/12/2026: no 2º grau o PDF sai em outra aba, e o ONO fechava a página dos autos por achar que ela tinha sido esquecida."""
    from pypdf import PdfReader
    v = tjpe(P9, {"2g": [("20 dez 2026", "Conclusos")]}, direto=("2g",)); assert v["fim"] == 0 and v["area"] == 0 and v["pdf"].exists(), v["fala"]
    assert P9 in PdfReader(v["pdf"]).pages[0].extract_text() and v["mov"]["avisos"] == [] and len(v["mov"]["linhas"]) == 1


def test_tjpe_acha_no_outro_grau_e_traz_os_dois_quando_subiu(tjpe):
    v = tjpe(P1, {"2g": [("3 nov 2026", "Distribuído")]})   # número comum, mas só está no 2º grau
    assert v["buscas"] == ["1g", "2g"] and v["mov"]["grau_do_pdf"] == "2º grau" and not v["pdf2"].exists(), v["fala"]
    v = tjpe(P1, {"1g": [("1 dez 2026", "Remetidos os Autos (em grau de recurso) para Instância Superior")], "2g": [("9 dez 2026", "Distribuído por prevenção")]})
    assert v["buscas"] == ["1g", "2g"] and v["pdf2"].exists() and v["mov"]["pdf_2g"] == v["pdf2"].name and [l["grau"] for l in v["mov"]["linhas"]] == ["1º grau", "2º grau"], v["fala"]
    assert len({l["id"] for l in v["mov"]["linhas"]}) == 2
    v = tjpe(P1, {"1g": [("1 dez 2026", "Sentença")], "2g": []}); assert v["buscas"] == ["1g"] and "não há registro de recurso" in v["mov"]["avisos"][0] and not v["mov"]["pdf_2g"]
    v = tjpe(P1, {"1g": [("1 dez 2026", "Remetidos os autos ao Tribunal de Justiça")]}, sem_login=("2g",)); assert v["mov"]["graus_nao_lidos"] == ["2º grau"] and v["pdf"].exists() and v["fim"] == 0
    v = tjpe(P1, {"1g": [("1 dez 2026", "Remetidos os autos ao Tribunal de Justiça")], "2g": [("2 dez 2026", "Distribuído")]}, pdf_falha=("2g",))
    assert v["mov"]["graus_nao_lidos"] == ["2º grau"] and "os documentos não vieram" in v["mov"]["avisos"][0] and v["mov"]["pdf_2g"] == ""


def test_tjpe_que_nao_tem_o_processo_nao_prende_a_fila(tjpe):
    ini = time.time(); v = tjpe(P9, {}); assert v["fim"] == 4 and v["buscas"] == ["2g", "1g"] and time.time() - ini < 25
    assert "não foi localizado no PJe do TJPE. Procurei no 2º grau e nas Turmas Recursais e no 1º grau." in v["fala"][-1]
    v = tjpe(P9, {}, resposta="zero", calma=60); assert v["fim"] == 4 and "não foi localizado" in v["fala"][-1]   # o próprio site diz que são 0 resultados
    v = tjpe(P9, {}, resposta="muda", espera=3); assert v["fim"] == 4 and "não respondeu à pesquisa" in v["fala"][-1] and "não foi localizado" not in v["fala"][-1]   # silêncio não é ausência
    v = tjpe(P9, {}, sem_login=("2g",)); assert v["fim"] == 0 and "não entrei no 2º grau: login não concluído" in v["fala"][-1]   # faltou um grau: não dá para dizer que não existe


# ---------------------------------------------------------------- um sistema não tem, o ONO procura no outro
def _fila(monkeypatch, tmp_path, respostas):
    """Fila com os scripts do motor trocados: respostas[script] devolve (código, saída, o que gravou)."""
    from ono.motor_exec import Motores
    C.salvar({"cpf": CPF, "pasta_processos": str(tmp_path)}); f = pedidos.Fila(Motores()); chamadas = []

    def rodar(script, args, prazo, falar=lambda t: None):
        chamadas.append((script, *args)); cod, saida, grava = respostas[script]
        if callable(grava):
            grava()
        elif grava is not None:
            (K.MOTOR / "Movimentacoes").mkdir(parents=True, exist_ok=True); K.gravar_json(K.MOTOR / "Movimentacoes" / "_ultima_consulta.json", grava)
        return cod, saida
    monkeypatch.setattr(f.motores.lista[0], "rodar", rodar)
    return f, chamadas


def _jus_nao(n): return {"consulta_jusbr.py": (0, "", {n: {"linhas": [], "nao_achei": True, "avisos": ["não encontrado no jus.br"]}})}


def _linha(n, **k): return {"titulo": "Decisão", "data": "2026-12-01", "grau": "1º grau", "categoria": "Decisão", "documento": False, **k}


def test_nao_esta_no_eproc_e_o_ono_procura_no_esaj(monkeypatch, tmp_path):
    import tribunais_eproc as te
    nao = {S1: {"linhas": [], "avisos": [te.nao_achei("TJSP", ["TJSP 1º grau", "TJSP 2º grau"], "Processo não encontrado")]}}
    tem = {S1: {"linhas": [_linha(S1)], "avisos": [], "graus_nao_lidos": [], "onde": "e-SAJ do TJSP, consulta pública", "capas": [{"grau": "1º grau", "vara": "2ª Vara"}]}}
    f, ch = _fila(monkeypatch, tmp_path, {"consulta_eproc.py": (0, "", nao), "consulta_esaj.py": (0, "", tem)}); fala = []
    r = f.pesquisar(S1, "movimentacoes", 120, tmp_path, fala.append)
    assert r["situacao"] == "ok" and r["onde"].startswith("e-SAJ") and len(r["movimentos"]) == 1 and [c[0] for c in ch] == ["consulta_eproc.py", "consulta_esaj.py"] and fala == ["Não está no sistema do tribunal. Procurando no e-SAJ"]
    assert not r["so_publico"] and "--baixar-decisoes" not in ch[1] and not f.sem_registro


def test_nao_esta_em_nenhum_e_nao_procura_de_novo_por_dez_minutos(monkeypatch, tmp_path):
    import tribunais_eproc as te
    nao = {S1: {"linhas": [], "avisos": [te.nao_achei("TJSP", ["TJSP 1º grau"])]}}
    f, ch = _fila(monkeypatch, tmp_path, {"consulta_eproc.py": (0, "", nao), "consulta_esaj.py": (0, "", {S1: {"linhas": [], "nao_achei": True, "avisos": ["não encontrado no e-SAJ do TJSP. Procurei em 1º grau e 2º grau"]}}), **_jus_nao(S1)})
    with pytest.raises(pedidos.Falha) as x: f.pesquisar(S1, "movimentacoes", 120, tmp_path, print)
    assert x.value.acao == "nao-achei" and "não encontrado no eproc do TJSP" in str(x.value) and "Também não encontrado no e-SAJ do TJSP" in str(x.value) and "Também não encontrado no jus.br" in str(x.value) and str(x.value).count("Enviar PDF") == 1, x.value
    with pytest.raises(pedidos.Falha, match="Procurei às .* Tentar de novo"): f.pesquisar(S1, "autos", 120, tmp_path, print)
    assert len(ch) == 3
    f.pedidos["a"] = {"id": "a", "etapa": "falhou", "processos": [S1], "busca": S1}; monkeypatch.setattr(f, "mudar", lambda *a, **k: None); f.repetir("a")
    with pytest.raises(pedidos.Falha): f.pesquisar(S1, "movimentacoes", 120, tmp_path, print)
    assert len(ch) == 6


def test_eproc_fora_e_esaj_responde_com_ressalva(monkeypatch, tmp_path):
    ruim = {S1: {"linhas": [], "avisos": ["TJSP 1º grau: sem acesso (login não concluído)"]}}
    f, ch = _fila(monkeypatch, tmp_path, {"consulta_eproc.py": (0, "", ruim), "consulta_esaj.py": (0, "", {S1: {"linhas": [_linha(S1)], "avisos": [], "onde": "e-SAJ"}})})
    r = f.pesquisar(S1, "movimentacoes", 120, tmp_path, print); assert r["situacao"] == "parcial" and r["graus_nao_lidos"] == ["o eproc"] and "parado no tempo" in r["avisos"][0] and "login não concluído" in r["avisos"][0]
    f, ch = _fila(monkeypatch, tmp_path, {"consulta_eproc.py": (0, "", ruim), "consulta_esaj.py": (0, "", {S1: {"linhas": [], "nao_achei": True, "avisos": ["x"]}}), **_jus_nao(S1)})
    with pytest.raises(pedidos.Falha, match="sem acesso") as x: f.pesquisar(S1, "movimentacoes", 120, tmp_path, print)
    assert x.value.acao == "repetir" and not f.sem_registro   # o eproc não foi lido: não dá para dizer que o processo não existe


def test_tribunal_so_do_esaj_e_aceito(monkeypatch, tmp_path):
    n = cnj(9, j=8, tr=6); assert pedidos.sistema(n) == "esaj" and pedidos.grupos_de([n]) == {f"proc:{n}", "esaj", "pdpj"} and T.do_processo(n) == []; pedidos.Fila._conferir_numero(n)
    f, ch = _fila(monkeypatch, tmp_path, {"consulta_esaj.py": (0, "", {n: {"linhas": [_linha(n)], "avisos": [], "onde": "e-SAJ do TJCE"}}), **_jus_nao(n)})
    r = f.pesquisar(n, "autos", 120, tmp_path, print); assert r["so_publico"] and ch == [("consulta_jusbr.py", n, "--autos"), ("consulta_esaj.py", n, "--baixar-decisoes")]


def test_tjpe_dois_graus_viram_duas_pastas(monkeypatch, tmp_path):
    from reportlab.pdfgen import canvas
    for s in ("", "-2g"): c = canvas.Canvas(str(tmp_path / f"{P1}{s}.pdf")); c.drawString(50, 700, "autos" + s); c.save()
    K.gravar_json(tmp_path / f"{P1}_movimentos.json", {"linhas": [_linha(P1)], "avisos": ["um aviso"], "graus_nao_lidos": [], "grau_do_pdf": "1º grau", "pdf_2g": f"{P1}-2g.pdf"})
    f, ch = _fila(monkeypatch, tmp_path, {}); (tmp_path / "ped").mkdir()
    r = f._autos(P1, "tjpe", tmp_path, tmp_path / "ped", lambda t: None); assert not ch and r["situacao"] == "ok" and r["avisos"] == ["um aviso"] and len(r["movimentos"]) == 1
    assert (tmp_path / "ped" / r["pasta"] / "indice.md").exists() and (tmp_path / "ped" / r["autos_2_grau"]["pasta"] / "indice.md").exists() and r["autos_2_grau"]["folhas"] == 1


def test_abrir_os_autos_espera_o_veu_e_nao_aceita_aviso(tmp_path):
    """23/12/2026, TJPE 2º grau: o processo apareceu em 1 segundo e o clique ficou 30 segundos preso."""
    import macros_ono as mac, navegador
    veu = "<div id=v style='position:fixed;inset:0'></div>"
    with sync_playwright() as pw:
        ctx, pg = navegador.abrir(pw, tmp_path / "x")

        def abrir(h):
            ctx.unroute_all(); ctx.route("**/*", lambda r: r.fulfill(content_type="text/html; charset=utf-8", body="<b>autos</b>" if r.request.url.endswith("/autos") else h)); pg.goto("http://pje.test/lista")
            return mac.abrir_autos(ctx, pg, pg.locator("a").first, 5)
        p2 = abrir(veu + "<a target=_blank href='/autos'>x</a><script>setTimeout(() => v.remove(), 1200)</script>"); assert p2 is not pg and p2.url.endswith("/autos"); p2.close()
        p2 = abrir("<a href='#' onclick=\"window.open('/autos', 'p', 'width=300')\">x</a>"); assert p2 is not pg and p2.url.endswith("/autos"); p2.close()
        assert abrir("<a href='/autos'>x</a>") is pg   # abriu na mesma aba
        with pytest.raises(RuntimeError, match="o site avisou: Processo de outro advogado"): abrir("<a href='#' onclick=\"if (confirm('Processo de outro advogado. Continuar?')) window.open('/autos')\">x</a>")
        assert len(ctx.pages) == 1; ctx.close()
