"""O navegador do ONO, visto e usado por dentro do programa. Site de mentira, neste computador."""
import http.server, os, shutil, subprocess, sys, threading, time
import pytest
from playwright.sync_api import sync_playwright
from test_ono import APOIO, CPF, C, K, painel

PDF = b"%PDF-1.4\n" + b"0" * 2_000_000
PAGINA = """<!DOCTYPE html><meta charset=utf-8><body style="margin:0;font:20px sans-serif;background:#eef">
<h1 style="position:absolute;left:40px">Tribunal de mentira</h1>
<input id=u style="position:absolute;left:100px;top:200px;width:400px;height:40px">
<button id=e style="position:absolute;left:100px;top:300px;width:200px;height:50px" onclick="r.textContent='entrou'">Entrar</button>
<p id=r style="position:absolute;left:100px;top:380px">fora</p>
<a id=nova target=_blank href="/aba" style="position:absolute;top:500px">nova aba</a><a id=pdf href="/a.pdf" style="position:absolute;top:560px">pdf</a>"""


class Site(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        pdf = self.path == "/a.pdf"; self.send_response(200)
        self.send_header("Content-Type", "application/pdf" if pdf else "text/html; charset=utf-8")
        if pdf: self.send_header("Content-Disposition", "attachment; filename=a.pdf")
        self.end_headers(); self.wfile.write(PDF if pdf else PAGINA.encode())


def esperar(f, s=30):
    fim = time.time() + s
    while time.time() < fim:
        v = f()
        if v: return v
        time.sleep(.05)
    raise AssertionError("não aconteceu a tempo")


def test_consulta_por_dentro():
    site = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Site); threading.Thread(target=site.serve_forever, daemon=True).start()
    C.salvar({"cpf": CPF}); C.guardar_senha("senha-de-teste")
    x = painel.Painel(); m = x.motor; s = x.servidor(0); threading.Thread(target=s.serve_forever, daemon=True).start()
    m.comando = lambda _, a: [sys.executable, "-u", str(APOIO / "site_falso.py"), str(K.CODIGO_MOTOR), *a]
    fim = {}; t = threading.Thread(target=lambda: fim.update(r=m.rodar("x", [f"http://127.0.0.1:{site.server_port}/"], 3)))
    with sync_playwright() as pw:
        b = pw.chromium.launch(channel="chrome"); g = b.new_page(viewport={"width": 1040, "height": 900}); erros = []
        g.on("pageerror", lambda e: erros.append(str(e)))
        g.goto(f"http://127.0.0.1:{s.server_address[1]}/"); g.evaluate("revelar(true)"); g.evaluate("document.activeElement.blur()")
        t.start()
        esperar(lambda: m.tela.canal); time.sleep(1)
        assert m.tela.n == 0                                              # ninguém olhando: nenhuma imagem sai do navegador
        with pytest.raises(ValueError): x.acao("tela", {"tipo": "clique", "x": .1, "y": .1})   # robô trabalhando: clique recusado
        for volta in (1, 2):
            esperar(lambda: m.precisa and m.linha != "x"); assert "na tela do site, aqui no ONO" in m.precisa
            g.wait_for_selector("#trib-q.sua #trib-i[src]", timeout=15000)            # a página apareceu sozinha
            g.wait_for_timeout(2300)                                      # a tela confere o estado a cada 2 s
            if volta == 1: g.screenshot(path=str(__import__('os').environ.get('ONO_FOTO') or K.BASE / 'tribunal.png'))
            r = g.locator("#trib-i").bounding_box(); em = lambda px, py: (r["x"] + px / 1280 * r["width"], r["y"] + py / 860 * r["height"])
            g.mouse.click(*em(300, 220)); g.keyboard.type("Senha@12x"); g.keyboard.press("Backspace"); g.keyboard.type("3"); g.evaluate("document.activeElement.dispatchEvent(new KeyboardEvent('keydown', {key: 'ç', bubbles: true}))")
            g.wait_for_timeout(300); g.mouse.click(*em(200, 325))
            esperar(lambda: not m.precisa)
            if volta == 1: esperar(lambda: "volta 2" in m.linha)
        t.join(40); codigo, falas = fim["r"]
        assert codigo == 0, falas
        assert falas.count("digitado: Senha@123ç | entrou") == 2, falas
        assert falas.count("paginas: 2") == 2 and falas.count(f"baixado: {len(PDF)}") == 2, falas
        g.wait_for_selector("#av.calma", timeout=10000); assert g.evaluate("aba") == "aovivo" and "Abrindo o navegador" in g.inner_text("#av-term")
        assert m.tela.canal is None and not m.tela.quadro and not erros   # acabou: nada guardado
        b.close()
    s.shutdown(); site.shutdown()


TRIBUNAL = """
import json, os, sys, time
sys.path.insert(0, sys.argv[1])
import configparser, navegador, robo_pauta as rp
from playwright.sync_api import sync_playwright
cfg = configparser.ConfigParser(); cfg.read_string("[robo]\\nnavegador = " + sys.argv[3])
pedidos, abrir = [], navegador._abrir_perfil
def espiar(tentar, perfil, canais):
    pedidos.append(list(canais)); return abrir(tentar, perfil, canais)
navegador._abrir_perfil = espiar
with sync_playwright() as pw:
    ctx, pg = rp.abrir_contexto(pw, cfg, True, accept_downloads=True)
    r = pg.goto(sys.argv[2]); n = []
    cdp = ctx.new_cdp_session(pg); cdp.on("Page.screencastFrame", lambda q: (n.append(1), cdp.send("Page.screencastFrameAck", {"sessionId": q["sessionId"]})))
    cdp.send("Page.startScreencast", {"format": "jpeg"}); pg.evaluate("document.body.style.background = '#fed'"); pg.wait_for_timeout(800)
    print(json.dumps({"http": r.status, "ua": pg.evaluate("navigator.userAgent"), "robo": pg.evaluate("navigator.webdriver"), "x": pg.evaluate("screenX"), "canais": pedidos[0],
                      "visivel": pg.evaluate("document.visibilityState"), "quadros": len(n), "perfil": sorted(p for p in os.listdir(rp.DADOS) if p.startswith("perfil"))}))
    ctx.close()
    nav = navegador.abrir_para_conferir(pw); pg = nav.new_page(); print(pg.goto(sys.argv[2]).status); nav.close()
"""


@pytest.mark.skipif(os.name == "nt" or not shutil.which("xvfb-run"), reason="precisa de uma tela de mentira")
@pytest.mark.parametrize("escolha,primeiro", [("", "chromium"), ("msedge", "chromium")])
def test_tribunal_recebe_o_navegador_do_ono(tmp_path, escolha, primeiro):
    """Site que recusa navegador sem janela, como o TRT-2. O ONO entra com o navegador que vem com ele, com janela, sem mudar a identificação dele, mesmo que o config.ini do robô peça o Edge."""
    class Exigente(Site):
        def do_GET(self):
            if "Headless" not in self.headers["User-Agent"]: return super().do_GET()
            self.send_response(403); self.end_headers(); self.wfile.write(b"recusado")
    site = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Exigente); threading.Thread(target=site.serve_forever, daemon=True).start()
    u = f"http://127.0.0.1:{site.server_port}/"; (tmp_path / "t.py").write_text(TRIBUNAL, encoding="utf-8")
    r = subprocess.run(["xvfb-run", "-a", sys.executable, str(tmp_path / "t.py"), str(K.CODIGO_MOTOR), u, escolha], env={**os.environ, "ONO_MOTOR": str(tmp_path)}, capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr[-1500:]
    d, conferir = r.stdout.strip().splitlines(); d = __import__("json").loads(d)
    assert d["http"] == 200 and conferir == "200" and "Headless" not in d["ua"] and d["robo"] is True, d   # continua dizendo que é automatizado
    assert d["canais"][0] == primeiro and d["canais"] == ["chromium", "msedge", "chrome"] and d["perfil"] == ["perfil_proprio"], d
    assert d["x"] < -10000 and d["visivel"] == "visible" and d["quadros"] >= 1, d   # longe da vista, mas desenhando para o Ao vivo
    with sync_playwright() as pw:
        import navegador
        ctx, pg = navegador.abrir(pw, tmp_path / "outro"); assert pg.goto(u).status == 403; ctx.close()   # era assim até a 1.9.0
    site.shutdown()


def test_um_lugar_so_abre_navegador():
    """Nenhum script do motor abre navegador por conta própria: todos passam pelo navegador.py. Nada mexe na identificação do navegador."""
    for f in K.CODIGO_MOTOR.glob("*.py"):
        c = f.read_text(encoding="utf-8")
        assert f.name == "navegador.py" or ("chromium.launch" not in c and "connect_over_cdp" not in c), f.name
    c = (K.CODIGO_MOTOR / "navegador.py").read_text(encoding="utf-8")
    assert c.count("headless=True") == 1 and not any(x in c for x in ("user_agent", "AutomationControlled", "add_init_script", "ignore_default_args"))
    assert "navegador.abrir(" in (K.CODIGO_MOTOR / "base_astrea.py").read_text(encoding="utf-8")   # o Astrea continua sem janela
