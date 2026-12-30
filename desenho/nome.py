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
    er = []
    b = pw.chromium.launch(channel='chrome')
    ts = (0, 500, 750, 850, 890, 930, 980, 1050, 1150, 1450)
    o = Image.new('RGB', (4 * 660, len(ts) * 120))
    for c, tema in enumerate(('', 'editorial-claro', 'jg-escuro', 'jg-claro')):
        x = b.new_context(viewport={'width': 840, 'height': 762}, device_scale_factor=2)
        x.add_init_script(f"localStorage.setItem('ono-tema', '{tema}')")
        g = x.new_page(); g.on('pageerror', lambda e: er.append(str(e)))
        g.goto(f"http://127.0.0.1:{s.server_address[1]}/"); g.evaluate(f"aplicarTema('{tema}')"); g.wait_for_timeout(5000)
        g.evaluate("revelar(); document.getAnimations().forEach(a => { if (a.effect.getTiming().iterations !== Infinity) a.pause(); })")
        for k, t in enumerate(ts):
            g.evaluate("t => document.getAnimations().forEach(a => { if (a.effect.getTiming().iterations !== Infinity) a.currentTime = t; })", t)
            g.screenshot(path=F, clip={'x': 0, 'y': 10, 'width': 330, 'height': 60}); o.paste(Image.open(F).convert('RGB'), (c * 660, k * 120))
    o.save('/tmp/ono/n/nome.png')
    print(er)
os._exit(0)
