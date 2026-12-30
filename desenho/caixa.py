"""Reproduz a caixa Astrea/Infinitum: desmarca com clique de verdade, confere gravação, recarga e o que a busca usa. uso: caixa.py <raiz do programa>"""
import json, os, sys, tempfile, threading
raiz = sys.argv[1]; d = tempfile.mkdtemp()
os.environ.update(ONO_DADOS=d, PYTHON_KEYRING_BACKEND="cofre_falso.Cofre", ONO_CLAUDE="/tmp/ono_v1/testes/apoio/claude_falso.py", USERPROFILE=d)
sys.path[:0] = [raiz, "/tmp/ono_v1/testes/apoio"]
from ono import painel, configuracao as C, caminhos as K
K.preparar(); C.salvar({"cpf": "529.982.247-25"}); C.guardar_senha("x")
K.DADOS_MOTOR.mkdir(parents=True, exist_ok=True)
K.gravar_json(K.DADOS_MOTOR / "astrea_processos.json", {"gerado_em": "2026-12-22T10:00:00", "processos": [{"numero": "1", "cliente": "a"}] * 3})
from playwright.sync_api import sync_playwright
x = painel.Painel(); s = x.servidor(0); threading.Thread(target=s.serve_forever, daemon=True).start()
ver = lambda: {k: C.ler()[k] for k in ("usar_infinitum", "usar_astrea")}
with sync_playwright() as pw:
    b = pw.chromium.launch(channel="chrome"); g = b.new_page(viewport={"width": 1040, "height": 900})
    g.on("pageerror", lambda e: print("ERRO", e))
    g.goto(f"http://127.0.0.1:{s.server_address[1]}/"); g.evaluate("revelar && revelar(true)"); g.wait_for_timeout(500); g.evaluate("ir('config')"); g.wait_for_timeout(300)
    tela = lambda: (g.is_checked('#u-infinitum'), g.is_checked('#u-astrea'), g.inner_text('#e-busca'))
    print("inicio", ver(), tela())
    for i in ("#u-astrea", "#u-infinitum", "#u-infinitum", "#u-astrea"):
        g.click(i); g.wait_for_timeout(700); print("clique", i, ver(), tela())
    g.click('label:has(#u-astrea)'); g.wait_for_timeout(500); g.reload(); g.wait_for_timeout(800); g.evaluate("ir('config')"); print("texto+recarga", ver(), tela())
    b.close()
s.shutdown()
