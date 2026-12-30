import os
import sys
import threading
sys.path[:0] = ['/tmp/ono_v1/testes', '/tmp/ono_v1']
import test_ono as T
from ono import painel, configuracao as C
from playwright.sync_api import sync_playwright
C.salvar({"cpf": T.CPF})
s = painel.Painel().servidor(0)
threading.Thread(target=s.serve_forever, daemon=True).start()
V = """() => { const b = $('#abas .on').getBoundingClientRect(), i = $('#ind').getBoundingClientRect(); return [b.left, b.right, i.left, i.right, $('#ind').style.clipPath, getComputedStyle($('#ind')).clipPath, [...$('#ind').children].map(x => x.className + x.offsetWidth), $$('#abas button').map(x => x.offsetWidth)]; }"""
with sync_playwright() as pw:
    g = pw.chromium.launch(channel='chrome').new_context(reduced_motion='reduce', viewport={'width': 1040, 'height': 620}).new_page()
    g.goto(f"http://127.0.0.1:{s.server_address[1]}/")
    g.wait_for_timeout(500)
    print(g.evaluate(V))
    g.evaluate("capsula(false)")
    print(g.evaluate(V))
os._exit(0)
