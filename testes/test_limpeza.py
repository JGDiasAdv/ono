"""Recusa ou erro do tribunal: limpa cookies e cache, tenta uma vez, confere relógio e DNS e diz o motivo."""
import time
from email.utils import formatdate
import pytest
from playwright.sync_api import sync_playwright
from test_ono import C, CPF, D, K, N1, T, esperar, p, limpo, resp   # noqa: F401
from test_tribunais import ate, rede   # noqa: F401
import robo_eproc as re_, robo_pauta as rp, tribunais_eproc as te, navegador
TJ = te.instancia("TJSP-1G")


@pytest.fixture
def pagina(tmp_path):
    with sync_playwright() as pw:
        ctx, page = navegador.abrir(pw, tmp_path / "perfil", proxy={"server": "http://127.0.0.1:9"}); yield ctx, page; ctx.close()


def eproc():
    import configparser
    return re_.LoginEproc(configparser.ConfigParser(), "".join(filter(str.isdigit, CPF)), "senha-de-teste")


def test_apaga_so_o_que_e_do_tribunal(pagina):
    ctx, page = pagina; l = rp.Login(CPF, "x", True)
    ctx.add_cookies([{"name": "a", "value": "1", "domain": d, "path": "/"} for d in ("pje.trt2.jus.br", ".trt2.jus.br", "pje.trt6.jus.br", "sso.cloud.pje.jus.br")])
    assert rp.limpar_site(page, "pje.trt2.jus.br", l) and not rp.limpar_site(page, "pje.trt2.jus.br", l)   # uma vez por execução
    assert sorted(c["domain"] for c in ctx.cookies()) == ["pje.trt6.jus.br", "sso.cloud.pje.jus.br"]


def test_cookie_velho_que_causava_a_recusa_e_resolvido(pagina):
    ctx, page = pagina; ctx.add_cookies([{"name": "velho", "value": "1", "domain": "eproc1g.tjsp.jus.br", "path": "/"}]); idas = []
    def site(r):
        ruim = "velho" in (r.request.all_headers().get("cookie") or ""); idas.append(ruim)
        r.fulfill(status=403 if ruim else 200, content_type="text/html", body="recusado" if ruim else "<p>sem formulário</p>")
    ctx.route("**/*", site); l = eproc()
    assert l.garantir(page, TJ, 2) is False and idas[0] and not idas[1] and l.motivo == "a tela seguinte do login não apareceu a tempo"


def test_recusa_que_continua_tenta_so_duas_vezes(pagina):
    ctx, page = pagina; idas = []
    ctx.route("**/*", lambda r: (idas.append(r.request.url), r.fulfill(status=403, body="não"))[1])
    with pytest.raises(re_.ForaDoAr, match="403"): eproc().garantir(page, TJ, 2)
    assert len([u for u in idas if "favicon" not in u]) == 2


def test_motivo_do_login_que_nao_terminou(pagina, monkeypatch):
    ctx, page = pagina; ctx.route("**/*", lambda r: r.fulfill(status=200, content_type="text/html; charset=utf-8", body="<p>Informe o código do autenticador</p><input id=txtAcessoCodigo>"))
    monkeypatch.setattr(re_.robo_totp, "uri_do_tribunal", lambda *a: None); l = eproc(); relogio = time.time; voltas = [0]
    def passa(ms, w=page.wait_for_timeout): voltas[0] += 200; w(20)
    monkeypatch.setattr(page, "wait_for_timeout", passa); monkeypatch.setattr(re_.time, "time", lambda: relogio() + voltas[0])
    assert l.garantir(page, TJ, 2) is False and "não tem o QR code" in l.motivo


def test_relogio_e_dns(monkeypatch):
    for d, certo in ((0, ""), (-15, ""), (45, "45 segundos atrasado"), (-300, "5 minutos adiantado")): assert certo in D.frase_relogio(d) and bool(certo) == bool(D.frase_relogio(d))
    T._acertar({"Date": formatdate(time.time() + 600, usegmt=True)}); assert 595 < T.Tribunais.desvio() < 605
    T._acertar({"Date": formatdate(time.time() - 100, usegmt=True), "Age": "100"}); assert abs(T.Tribunais.desvio()) < 3
    t = T.Tribunais(); assert D.conferir(["TRT2"], t) == "Conferi neste computador: DNS certo, data e hora certas."
    monkeypatch.setattr(D, "acha_endereco", lambda h: False); assert "não encontrou pje.trt2.jus.br" in D.conferir(["TRT2"], t)


def test_quem_recusa_o_navegador_nao_aparece_funcionando(p, rede, monkeypatch):
    from ono import pedidos as P
    def nega(self, *a): raise P.Falha("O site do TRT-6 recusou o acesso do ONO (erro 403)", "repetir")
    monkeypatch.setattr(P.Fila, "pesquisar", nega); i = p.fila.criar(N1, "q", "skill")["id"]; e = esperar(p, i, ("pronto", "falhou"))
    assert "recusou o acesso" in e["motivo"] and "Conferi neste computador" in e["motivo"]
    est = lambda: p.tribunais.estado["TRT6"]["estado"]
    assert est() == "recusa"; p.tribunais._seguro(["TRT6"]); assert est() == "recusa"       # a consulta simples abre, mas não basta
    monkeypatch.undo(); monkeypatch.setattr(T, "olhar", lambda es: ("ok", "", True)); monkeypatch.setattr(T, "pelo_navegador", lambda q: {})
    i = p.fila.criar(N1, "q", "skill")["id"]; assert esperar(p, i, ("pronto", "falhou"))["etapa"] == "pronto" and est() == "ok"
