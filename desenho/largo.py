import sys; sys.path[:0]=['/tmp/ono_v1/testes','/tmp/ono_v1']
import threading, os, test_ono as T
from ono import painel, configuracao as C
from playwright.sync_api import sync_playwright
C.salvar({"cpf":T.CPF}); C.guardar_senha("x"); s=painel.Painel().servidor(0); threading.Thread(target=s.serve_forever,daemon=True).start()
with sync_playwright() as pw:
    g=pw.chromium.launch(channel='chrome').new_context(viewport={'width':420,'height':800},reduced_motion='reduce').new_page(); g.goto(f"http://127.0.0.1:{s.server_address[1]}/"); g.wait_for_timeout(600)
    for a in ['consultar','rotinas','aovivo','acessos','config']:
        g.evaluate(f"ir('{a}')"); print(a,g.evaluate("(()=>{const t=$('#tela'),r=t.getBoundingClientRect().left+t.clientWidth;return [t.scrollWidth,t.clientWidth,[...t.querySelectorAll('*')].filter(e=>e.offsetWidth&&e.getBoundingClientRect().right>r+1&&!e.closest('.abas')).slice(0,5).map(e=>e.tagName+'.'+e.className+'#'+e.id)]})()"))
os._exit(0)
