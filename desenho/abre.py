"""Quadros da abertura até o programa aparecer."""
import os
import sys
import threading
sys.path[:0] = ['/tmp/ono_v1/testes', '/tmp/ono_v1']
import test_ono as T
from ono import painel, configuracao as C
from PIL import Image
from playwright.sync_api import sync_playwright
C.salvar({"cpf": T.CPF})
C.guardar_senha("x")
s = painel.Painel().servidor(0)
threading.Thread(target=s.serve_forever, daemon=True).start()
F = '/tmp/ono/n/ab.png'
with sync_playwright() as pw:
    o = Image.new('RGB', (2520, 1524))
    g = pw.chromium.launch(channel='chrome').new_context(viewport={'width': 840, 'height': 762}).new_page()
    er = []
    g.on('pageerror', lambda e: er.append(str(e)))
    g.goto(f"http://127.0.0.1:{s.server_address[1]}/")
    g.wait_for_timeout(5000)
    g.screenshot(path=F)
    o.paste(Image.open(F).convert('RGB'), (0, 0))
    g.evaluate("revelar(); document.getAnimations().forEach(a => { if (a.effect.getTiming().iterations !== Infinity) a.pause(); })")
    for k, t in enumerate((300, 600, 820, 900, 1400), 1):
        g.evaluate("t => document.getAnimations().forEach(a => { if (a.effect.getTiming().iterations !== Infinity) a.currentTime = t; })", t)
        g.screenshot(path=F)
        o.paste(Image.open(F).convert('RGB'), (k % 3 * 840, k // 3 * 762))
    o.resize((1260, 762)).save('/tmp/ono/n/abre.png')
    print(er)
os._exit(0)
