import sys,threading,os
sys.path.insert(0,'/tmp/ono_v1/testes'); sys.path.insert(0,'/tmp/ono_v1')
import test_ono as T
from ono import painel, configuracao as C
from PIL import Image
C.salvar({"cpf":T.CPF}); C.guardar_senha("x")
x=painel.Painel(); x.conferir_claude=lambda:None; s=x.servidor(0); threading.Thread(target=s.serve_forever,daemon=True).start()
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    b=pw.chromium.launch(channel="chrome"); g=b.new_context(reduced_motion='reduce',viewport={"width":1040,"height":820}).new_page()
    g.goto(f"http://127.0.0.1:{s.server_address[1]}/"); g.wait_for_timeout(500); o=[]
    for a in ('consultar','rotinas','config'):
        g.evaluate(f"ir('{a}')"); g.wait_for_timeout(200); g.screenshot(path=f'/tmp/ono/n/t_{a}.png',full_page=True); o.append(Image.open(f'/tmp/ono/n/t_{a}.png').convert('RGB'))
    b.close()
H=max(i.height for i in o); m=Image.new('RGB',(3120,H)); [m.paste(i,(k*1040,0)) for k,i in enumerate(o)]; m.save('/tmp/ono/n/abas.png'); os._exit(0)
