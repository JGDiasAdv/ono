"""Até três senhas: cada uma vai uma vez só, a que entra passa a ser a primeira, e aviso do site para tudo. PDPJ e eproc de mentira."""
import configparser, json, os, subprocess, sys, time
from urllib.parse import parse_qs, urlparse
import pytest
from playwright.sync_api import sync_playwright
from test_ono import C, CPF, DADOS, K, p, limpo   # noqa: F401
import navegador, robo_eproc as re_, robo_pauta as rp, senhas as S, tribunais_eproc as te

c = "".join(filter(str.isdigit, CPF)); TJ = te.instancia("TJSP-1G"); TJ2 = te.instancia("TJSP-2G")
UM, DOIS, TRES = "primeira#Senha1", "segunda#Senha2", "terceira#Senha3"
AVISOS = {"poucas": "Usuário ou senha inválidos. Restam 2 tentativas.", "bloqueio": "Sua conta foi bloqueada.", "captcha": "Usuário ou senha inválida.", "nada": "", "errada": "Usuário ou senha inválida."}


@pytest.fixture(autouse=True)
def zero():
    C.salvar({"cpf": CPF}); C.guardar_senha(UM); C.guardar_extra(2, DOIS); C.guardar_extra(3, TRES); solta()
    yield
    for n in (2, 3): C.apagar_extra(n)
    C.guardar_senha("senha-de-teste"); solta()


def solta():
    for t in S.contas(): (K.DADOS_MOTOR / "senhas" / f"{t}.json").unlink()
    C.liberar_login(); (K.DADOS_MOTOR / "ultimo_login.json").unlink(missing_ok=True)


class Site:
    """Um PDPJ e um eproc de mentira. `certa` é a senha que entra; `aviso` é o que a tela diz quando recusa."""
    def __init__(self, ctx, certa, aviso="errada", demora=0):
        self.certa, self.aviso, self.demora, self.enviadas, self.dentro, self.n = certa, aviso, demora, [], False, 0
        ctx.route("**/*", self.rota)

    def tela(self, texto=""):
        self.n += 1; cap = "<img src='/captcha.png' width=120 height=40 style='display:block'>" if texto and self.aviso == "captcha" else ""
        alvo = "/entrar" if self.eproc else "/auth/realms/pje/login-actions/authenticate"
        lento = f"onsubmit=\"if(!this.foi){{this.foi=1;event.preventDefault();setTimeout(()=>this.submit(),{self.demora})}}\"" if self.demora and texto else ""
        campos = "<input id=txtUsuario name=username><input type=password id=pwdSenha name=password><button type=submit id=sbmEntrar>Entrar</button>" if self.eproc else \
            "<input id=username name=username><input type=password id=password name=password><button type=submit id=kc-login>Entrar</button>"
        return f"<p>{texto}</p>{cap}<form method=post action='{alvo}?n={self.n}' {lento}>{campos}</form>"

    def rota(self, r):
        u = urlparse(r.request.url); self.eproc = "eproc" in u.netloc; html = lambda b: r.fulfill(content_type="text/html; charset=utf-8", body=f"<html><body>{b}</body></html>")  # noqa: E731
        if u.path.endswith(".png") or "favicon" in u.path: return r.fulfill(status=204, body="")
        if r.request.method == "POST":
            s = parse_qs(r.request.post_data)["password"][0]; self.enviadas.append(s); self.dentro = s == self.certa
            if not self.dentro: return html(self.tela(AVISOS[self.aviso]))
            destino = f"https://{u.netloc}/eproc/controlador.php?acao=painel" if self.eproc else "https://pje.trt6.jus.br/pjekz/painel/usuario-externo"
            return html(f"<script>location.replace('{destino}')</script>")
        if self.eproc: return html("<a href='controlador.php?acao=sair'>Sair</a><p>Painel do advogado</p>" if self.dentro else self.tela())
        if u.path.endswith("/perfis"): return r.fulfill(status=200 if self.dentro else 401, body="[]")
        if u.netloc == rp.SSO_HOST: return html(self.tela())
        if u.path.endswith("login.seam"): return html(f"<button id=btnSsoPdpj onclick=\"location='https://{rp.SSO_HOST}/auth/realms/pje/protocol?client_id=pje'\">PDPJ</button>")
        return html("Painel do advogado" if self.dentro else "404 não existe")


@pytest.fixture
def abrir(tmp_path):
    with sync_playwright() as pw:
        ctx, page = navegador.abrir(pw, tmp_path / "perfil", proxy={"server": "http://127.0.0.1:9"}); w = page.wait_for_timeout
        page.wait_for_timeout = lambda ms: w(min(ms, 150))
        yield ctx, page
        ctx.close()


def entrar(page, onde, prazo=25):
    """Uma execução nova do motor. Devolve (entrou, motivo)."""
    if onde == "pje":
        l = rp.Login(c, rp.obter_senha(c), False); l.folga = 90 - prazo - 90; ok = garantir_pje(l, page, prazo); return ok, K.BLOQUEIO.read_text(encoding="utf-8") if K.BLOQUEIO.exists() else ""
    l = re_.LoginEproc(configparser.ConfigParser(), c, rp.obter_senha(c), False)
    try: return l.garantir(page, TJ, prazo), ""
    except re_.SenhaRecusada as e: return False, str(e)


@rp.com_vez
def garantir_pje(l, page, prazo):
    """O caminho do baixar_processo.entrar_grau, com prazo curto quando nada mais vai acontecer."""
    import baixar_processo as bp
    return bp.entrar_grau.__wrapped__(page, l, "https://pje.trt6.jus.br", "primeirograu")


@pytest.mark.parametrize("onde", ["pje", "eproc"])
@pytest.mark.parametrize("certa,vao", [(UM, [UM]), (DOIS, [UM, DOIS]), (TRES, [UM, DOIS, TRES])])
def test_tenta_ate_achar_e_depois_vai_direto_na_certa(abrir, onde, certa, vao):
    ctx, page = abrir; s = Site(ctx, certa); conta = "PDPJ" if onde == "pje" else "TJSP"
    assert entrar(page, onde)[0] is True and s.enviadas == vao
    d = S.ler(conta); assert S.numero(conta, c, UM, d["boa"]) == len(vao) and not d.get("recusadas") and not K.BLOQUEIO.exists()
    s.dentro, s.enviadas = False, []; ctx.clear_cookies()
    assert entrar(page, onde)[0] is True and s.enviadas == [certa]   # na vez seguinte, nenhuma senha errada chega ao site


@pytest.mark.parametrize("onde", ["pje", "eproc"])
def test_todas_erradas_para_e_nao_volta_sozinho(abrir, onde):
    ctx, page = abrir; s = Site(ctx, "outra"); ok, motivo = entrar(page, onde)
    assert ok is False and s.enviadas == [UM, DOIS, TRES] and "3 senhas" in motivo, (s.enviadas, motivo)
    assert entrar(page, onde)[0] is False and len(s.enviadas) == 3                      # outra execução não envia nada
    v = next(x for x in C.ver_senhas()["logins"]); assert v["parado"] and v["ruins"] == [1, 2, 3]
    C.guardar_extra(3, "quarta#Senha4"); s.enviadas = []; s.certa = "quarta#Senha4"      # só a senha nova vai
    assert entrar(page, onde)[0] is True and s.enviadas == ["quarta#Senha4"]


@pytest.mark.parametrize("onde", ["pje", "eproc"])
@pytest.mark.parametrize("aviso,diz", [("poucas", "poucas tentativas"), ("bloqueio", "bloque"), ("captcha", "captcha")])
def test_aviso_do_site_para_na_primeira(abrir, onde, aviso, diz):
    ctx, page = abrir; s = Site(ctx, DOIS, aviso); ok, motivo = entrar(page, onde, 6)
    assert ok is False and s.enviadas == [UM], s.enviadas
    motivo = motivo or S.ler("TJSP").get("parada", ""); assert diz in motivo.lower(), motivo
    C.guardar_extra(3, "quarta#Senha4"); assert entrar(page, onde, 6)[0] is False and s.enviadas == [UM]   # guardar outra senha não passa por cima do aviso
    s.aviso = "errada"; C.tentar_de_novo("PDPJ" if onde == "pje" else "TJSP"); s.enviadas = []          # a pessoa resolveu no site
    assert entrar(page, onde)[0] is True and s.enviadas == [UM, DOIS]


@pytest.mark.parametrize("onde", ["pje", "eproc"])
def test_tela_que_volta_sem_dizer_por_que_nao_gasta_as_outras(abrir, onde):
    ctx, page = abrir; s = Site(ctx, "outra", "nada"); assert entrar(page, onde, 6)[0] is False and s.enviadas == [UM]
    assert not K.BLOQUEIO.exists() and not S.ler("TJSP").get("recusadas")
    if onde == "eproc":   # de novo a mesma coisa: conta como recusa, e a vez seguinte é da outra
        assert entrar(page, onde, 6)[0] is False and entrar(page, onde, 6)[0] is False and s.enviadas == [UM, UM, DOIS]


@pytest.mark.parametrize("onde", ["pje", "eproc"])
def test_site_lento_nao_faz_a_senha_certa_parecer_errada(abrir, onde):
    """O erro que está na tela é da senha anterior. Enquanto o site não responde, nada mais vai."""
    ctx, page = abrir; s = Site(ctx, DOIS, demora=6000)
    assert entrar(page, onde)[0] is True and s.enviadas == [UM, DOIS]


@pytest.mark.parametrize("onde", ["pje", "eproc"])
def test_uma_senha_so_continua_como_era(abrir, onde):
    for n in (2, 3): C.apagar_extra(n)
    ctx, page = abrir; s = Site(ctx, "outra"); ok, motivo = entrar(page, onde)
    assert ok is False and s.enviadas == [UM] and ("recusou a senha" in motivo or motivo == "senha recusada"), motivo


def test_segundo_grau_do_mesmo_tribunal_nao_recomeca(abrir):
    ctx, page = abrir; s = Site(ctx, "outra"); l = re_.LoginEproc(configparser.ConfigParser(), c, UM, False)
    for i in (TJ, TJ2):
        with pytest.raises(re_.SenhaRecusada, match="3 senhas"): l.garantir(page, i, 20)
    assert s.enviadas == [UM, DOIS, TRES]


def test_senha_do_tribunal_vale_como_a_primeira():
    rp.guardar_senha_pje(c, "TRT6", "só-do-trt6")
    try:
        assert [s for _, s in S.candidatas(c, rp.senha_do_pje(c, "TRT6", UM))] == ["só-do-trt6", DOIS, TRES]
        l = rp.Login(c, UM, True); l.tribunal = "TRT6"
        for x in ("só-do-trt6", DOIS, TRES): S.recusou("PDPJ", c, x)
        l.esgotou("só-do-trt6", None); assert l.senha_recusada and not K.BLOQUEIO.exists()   # os outros PJe ainda têm a geral
    finally: rp.apagar_senha_pje(c, "TRT6")


def test_tres_navegadores_mandam_cada_senha_uma_vez(tmp_path):
    """O primeiro descobre a certa; os outros dois já vão direto nela."""
    envios = tmp_path / "envios"
    cod = f'''
import sys, time; sys.path.insert(0, {str(K.CODIGO_MOTOR)!r})
import robo_pauta as rp
class L:
    def __init__(s, n, q=""): s.n, s.q = n, q
    def count(s): return s.n
    first = property(lambda s: s)
    def fill(s, t):
        if "password" in s.q: P.senha = t
    def inner_text(s, **k): return P.corpo
    def click(s, **k):
        open({str(envios)!r}, "a", encoding="utf-8").write(P.senha + "\\n"); time.sleep(.4); P.url += "x"
        P.corpo, P.dentro = ("painel", True) if P.senha == {DOIS!r} else ("usuário ou senha inválida", False)
class Pag:
    corpo, url, senha, dentro = "entrar", "u", "", False
    def locator(s, q): return L(0 if s.dentro else int("inválid" in s.corpo) if q.startswith("text=") else 1, q)
    def evaluate(s, js): return False
    def wait_for_timeout(s, ms): time.sleep(ms / 1000)
    def wait_for_load_state(s, *a, **k): pass
    def is_closed(s): return False
P = Pag(); login = rp.Login({c!r}, {UM!r}, True); login.preencher_2fa = lambda p: False
@rp.com_vez
def entrar():
    for _ in range(4):
        if not P.dentro: login.preencher_sso(P)
    return P.dentro
print("entrou", entrar())
'''
    ps = [subprocess.Popen([sys.executable, "-c", cod], env={**os.environ, "ONO_NAV": str(n)}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for n in (1, 2, 3)]
    falas = [q.communicate(timeout=60)[0] for q in ps]
    assert all("entrou True" in f for f in falas) and envios.read_text(encoding="utf-8").split() == [UM, DOIS, DOIS, DOIS], (falas, envios.read_text(encoding="utf-8"))


def test_nada_escrito_em_lugar_nenhum(abrir, capsys, p):
    """As senhas só existem no cofre: nem arquivo, nem registro, nem tela, nem o que o motor diz."""
    ctx, page = abrir; Site(ctx, TRES); assert entrar(page, "eproc")[0] is True; dito = capsys.readouterr().out
    vistos = dito + json.dumps(p.estado(), ensure_ascii=False)
    for f in DADOS.rglob("*"):
        if f.is_file() and f.name != "cofre_teste.json" and "perfil" not in str(f): vistos += f.read_bytes().decode("utf-8", "ignore")
    assert not [s for s in (UM, DOIS, TRES) if s in vistos] and "tentando a Senha 3" in dito
    marcas = S.ler("TJSP")["boa"]; S.recusou("TJRJ", c, TRES); assert marcas not in S.ler("TJRJ")["recusadas"]   # a marca de um login não serve para comparar com outro


def test_acoes_da_aba(p):
    for ruim in ({"n": 4, "senha": "x"}, {"n": 2, "senha": ""}, {"n": 2, "senha": UM}, {"n": 3, "senha": DOIS}):
        with pytest.raises(ValueError): p.acao("senha-extra", ruim)
    with pytest.raises(ValueError): p.acao("senhas-tentar", {"login": "XX"})
    p.acao("senha-extra-apagar", {"n": 3}); assert p.estado()["senhas"]["extras"] == {"2": True, "3": False}
    p.acao("senha-extra", {"n": 3, "senha": "nova#3"}); assert S.extra(c, 3) == "nova#3"
    S.recusou("TJSP", c, UM); C.guardar_acesso("TJSP", "SP999999", ""); assert not S.ler("TJSP").get("recusadas")   # outro usuário: a recusa antiga não vale
    rp.apagar_credenciais(c); assert not S.candidatas(c, None) and not S.contas()


@pytest.mark.parametrize("texto,sus,pou,rec", [
    ("Suspensão dos prazos processuais de 20/12 a 20/01", False, False, False), ("Expediente suspenso no recesso", False, False, False),
    ("Usuário suspenso. Procure o suporte", True, False, False), ("Conta bloqueada", True, False, False), ("Seu acesso foi temporariamente suspenso", True, False, False),
    ("Senha inválida. Você tem mais 1 tentativa", False, True, True), ("Tentativas restantes: 2", False, True, False), ("Restam 4 tentativas. Senha incorreta", False, False, True),
    ("Número máximo de tentativas excedido", False, True, False), ("Usuário e senha não conferem", False, False, True), ("Informe seu usuário e sua senha", False, False, False)])
def test_o_que_o_site_respondeu(texto, sus, pou, rec):
    assert (S.suspensa(texto), S.poucas(texto), S.recusada(texto)) == (sus, pou, rec)


def test_digitar_guardar_e_remover_na_tela():
    import threading
    from ono import painel
    for n in (2, 3): C.apagar_extra(n)
    s = painel.Painel().servidor(0); threading.Thread(target=s.serve_forever, daemon=True).start()
    with sync_playwright() as pw:
        b = pw.chromium.launch(channel="chrome"); g = b.new_page(viewport={"width": 1040, "height": 820}); g.goto(f"http://127.0.0.1:{s.server_address[1]}/"); g.wait_for_selector("#abas .on")
        g.evaluate("revelar(true); ir('senhas')"); fala = lambda t: g.wait_for_selector(f"#f-senhas .erro:has-text('{t}')")  # noqa: E731
        g.click("#f-senhas button.on"); fala("Digite a senha")
        g.fill("#s2", DOIS); g.fill("#s3", DOIS); g.click("#f-senhas button.on"); fala("igual à Senha 2"); assert g.input_value("#s3") == DOIS and g.input_value("#s2") == ""
        g.click("[data-ver=s3]"); assert g.get_attribute("#s3", "type") == "text"
        g.fill("#s3", TRES); g.click("#f-senhas button.on"); fala("Senha 3: guardada"); assert g.get_attribute("#s3", "type") == "password" and g.get_attribute("#s3", "placeholder") == "guardada"
        assert (S.extra(c, 2), S.extra(c, 3)) == (DOIS, TRES) and DOIS not in g.content()
        g.click("[data-tira='2']"); fala("Senha 2: removida"); assert S.extra(c, 2) is None and not g.is_visible("[data-tira='2']")
        b.close()
    s.shutdown()
