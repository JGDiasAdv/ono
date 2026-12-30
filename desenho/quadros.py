import sys,os,threading
sys.path.insert(0,'/tmp/ono_v1/testes'); sys.path.insert(0,'/tmp/ono_v1')
import test_ono as T
from ono import painel, configuracao as C
from PIL import Image
C.salvar({"cpf":T.CPF}); C.guardar_senha("x")
x=painel.Painel(); x.conferir_claude(); s=x.servidor(0); threading.Thread(target=s.serve_forever,daemon=True).start()
from playwright.sync_api import sync_playwright
video="video" in sys.argv; out='/tmp/ono/n/f'+''.join(a[5:] for a in sys.argv if a.startswith('tema=')); os.makedirs(out,exist_ok=True)
PASSO="""t=>{document.getAnimations().forEach(a=>{if(a.__i===undefined)a.__i=window.__t||0;a.pause();const q=t-a.__i,f=a.effect.getComputedTiming().endTime;if(q>=f&&a.onfinish){const g=a.onfinish;a.onfinish=null;a.currentTime=q;g()}a.currentTime=q});window.__t=t}"""
with sync_playwright() as pw:
    b=pw.chromium.launch(channel="chrome"); g=b.new_page(viewport={"width":1040,"height":720}); er=[]
    g.on("pageerror",lambda e: er.append(str(e))); g.on("console",lambda m: er.append(m.text) if m.type=="error" else None); g.on('response',lambda r: er.append((r.status,r.url)) if r.status>399 else None)
    tema=[a[5:] for a in sys.argv if a.startswith("tema=")]
    if tema: g.add_init_script(f"localStorage.setItem('ono-tema-escolhido','{tema[0]}')")
    g.clock.install(); g.goto(f"http://127.0.0.1:{s.server_address[1]}/"); g.wait_for_timeout(300); g.clock.pause_at(g.evaluate("Date.now()")/1000+.2)
    ts=[i/30 for i in range(int(8.4*30))] if video else [.5,1.7,2.3,2.6,2.9,3.1,3.4,3.8,5.0,6.4,6.6,6.7,6.8,6.95,7.1,7.6]
    foi=False
    for i,t in enumerate(ts):
        if t>=6.4 and not foi: g.evaluate(PASSO,6400); g.evaluate("revelar()"); g.wait_for_timeout(50); foi=True
        g.evaluate(PASSO,t*1000); g.screenshot(path=f"{out}/{i:04d}.jpg",type="jpeg",quality=92,animations="allow")
    if video:
        k=len(ts); t=ts[-1]
        for aba in ('config','consultar'):
            g.evaluate("a=>document.querySelector(`[data-aba=${a}]`).click()",aba)
            for q in range(30): t+=1/30; g.evaluate(PASSO,t*1000); g.screenshot(path=f"{out}/{k:04d}.jpg",type="jpeg",quality=92,animations="allow"); k+=1
        for i in range(6):
            if i: g.evaluate("aplicarTema(mostrarTema()[0]);mostrarTema()")
            for q in range(36): t+=1/30; g.evaluate(PASSO,t*1000); g.screenshot(path=f"{out}/{k:04d}.jpg",type="jpeg",quality=92,animations="allow"); k+=1
    print('erros',er); b.close()
if not video:
    o=Image.new('RGB',(2080,1440)); [o.paste(Image.open(f"{out}/{i:04d}.jpg").resize((520,360)),((i%4)*520,(i//4)*360)) for i in range(16)]; o.save(out+'.png')
os._exit(0)
