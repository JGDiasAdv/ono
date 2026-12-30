"""Quadros do emblema JG na abertura, nos cinco temas, e o nome do topo."""
import os, sys, threading
sys.path[:0] = ['/tmp/ono_v1/testes', '/tmp/ono_v1']
import test_ono as T
from ono import painel, configuracao as C
from PIL import Image
from playwright.sync_api import sync_playwright
C.salvar({"cpf": T.CPF}); C.guardar_senha("x")
s = painel.Painel().servidor(0); threading.Thread(target=s.serve_forever, daemon=True).start()
F = '/tmp/ono/n/em.png'; ts = (3150, 3350, 3600, 3900, 5200)
with sync_playwright() as pw:
    b = pw.chromium.launch(channel='chrome'); er = []; o = Image.new('RGB', (5 * 500, len(ts) * 130 + 60)); nm = Image.new('RGB', (5 * 500, 60 * 2))
    for c, tema in enumerate(('', 'editorial-claro', 'editorial-escuro', 'jg-claro', 'jg-escuro')):
        g = b.new_context(viewport={'width': 840, 'height': 762}, device_scale_factor=1.25 if c == 2 else 1).new_page(); g.on('pageerror', lambda e: er.append(str(e)))
        g.add_init_script(f"localStorage.setItem('ono-tema', '{tema}')")
        g.goto(f"http://127.0.0.1:{s.server_address[1]}/"); g.evaluate(f"aplicarTema('{tema}')"); g.wait_for_timeout(400)
        g.evaluate("document.getAnimations().forEach(a => a.pause())")
        for k, t in enumerate(ts):
            g.evaluate("t => document.getAnimations().forEach(a => { a.currentTime = t; })", t)
            g.screenshot(path=F, clip={'x': 170, 'y': 640, 'width': 500, 'height': 122}); o.paste(Image.open(F).convert('RGB').crop((0,0,625 if c==2 else 500,130)).resize((500, 122)) if c == 2 else Image.open(F).convert('RGB'), (c * 500, k * 130))
        print(tema, g.evaluate("(()=>{const r=document.querySelector('.jgpx').getBoundingClientRect(),n=document.querySelector('#ass-nucleo').getBoundingClientRect();return [r.width,r.height,r.y+r.height/2,n.y+n.height/2]})()"))
        g.evaluate("revelar()"); g.wait_for_timeout(1800); g.screenshot(path=F, clip={'x': 0, 'y': 12, 'width': 250, 'height': 50}); o.paste(Image.open(F).convert('RGB').resize((300, 60)), (c * 500, len(ts) * 130))
    o.save('/tmp/ono/n/emblema.png'); print(er)
os._exit(0)
