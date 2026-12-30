import sys,os,threading,io,json,subprocess
sys.path.insert(0,'/tmp/ono_v1/testes'); sys.path.insert(0,'/tmp/ono_v1')
import test_ono as T
from ono import painel, configuracao as C
from PIL import Image
C.salvar({"cpf":T.CPF}); C.guardar_senha("x")
x=painel.Painel(); x.conferir_claude(); s=x.servidor(0); threading.Thread(target=s.serve_forever,daemon=True).start()
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    b=pw.chromium.launch(channel="chrome"); g=b.new_page(viewport={"width":1040,"height":820},device_scale_factor=1 if "video" in sys.argv else 2); er=[]
    g.on("pageerror",lambda e: er.append(str(e))); g.on("console",lambda m: er.append(m.text) if m.type=="error" else None)
    if "video" in sys.argv: g.set_viewport_size({"width":1040,"height":720})
    g.clock.install(); g.goto(f"http://127.0.0.1:{s.server_address[1]}/"); g.wait_for_timeout(300); g.clock.pause_at(g.evaluate("Date.now()")/1000+.2)
    # pausa tudo e avança quadro a quadro
    passo="""t=>{document.getAnimations({subtree:true}).forEach(a=>{ if(a.__i===undefined){a.__i=window.__t||0;} a.pause(); a.currentTime=t-a.__i; if(t-a.__i>=a.effect.getComputedTiming().endTime&&a.onfinish){const f=a.onfinish;a.onfinish=null;f();}}); window.__t=t; document.querySelectorAll('svg').forEach(v=>{v.pauseAnimations();v.setCurrentTime(t/1000)})}"""
    fps=25; saida=float(6.4); fim=8.8; q=[]
    alvos=[2.3,2.5,3.0,3.8,4.1,4.8,6.0,6.9,7.4,8.2]
    video="video" in sys.argv; os.makedirs("/tmp/ono/f3",exist_ok=True)
    tempos=[i/fps for i in range(int(fim*fps))] if video else alvos
    pronto=False; usado=0
    for i,t in enumerate(tempos):
        if t>=saida-1e-9 and not pronto:
            g.evaluate(passo,saida*1000); g.evaluate("revelar()"); g.clock.run_for(60); g.wait_for_timeout(80); pronto=True
        g.evaluate(passo,t*1000)
        g.screenshot(path=f"/tmp/ono/f3/{i:04d}.jpg",type="jpeg",quality=90,animations="allow")
    print(er)
    g.clock.run_for(4000)
    if not video:
        g.wait_for_timeout(300)
        for k in ("","lendo","espera"):
            g.evaluate("k=>{setInterval=0;const t=document.querySelector('.topo');t.classList.remove('lendo','espera');k&&t.classList.add(k)}",k); g.wait_for_timeout(900)
            g.screenshot(path=f"/tmp/ono/topo_{k or 'parado'}.png",clip={"x":60,"y":0,"width":200,"height":75})
        ims=[Image.open(f"/tmp/ono/f3/{i:04d}.jpg").resize((520,410)) for i in range(10)]
        o=Image.new("RGB",(2080,1230)); [o.paste(m,((i%4)*520,(i//4)*410)) for i,m in enumerate(ims)]
        for i,k in enumerate(("parado","lendo","espera")): o.paste(Image.open(f"/tmp/ono/topo_{k}.png").convert("RGB").resize((400,150)),(1050,825+i*135))
        o.save("/tmp/ono/folha.png")
        g2=b.new_page(); 
        for n,f in (("g","/tmp/ono_v1/ono/interface/icone.svg"),("p","/tmp/ono/ico_p.svg")):
            for z in (16,20,24,32,40,48,64,128,256):
                g2.set_viewport_size({"width":z,"height":z}); g2.set_content(f"<style>*{{margin:0}}svg{{display:block;width:{z}px;height:{z}px}}</style>"+open(f).read()); g2.screenshot(path=f"/tmp/ono/ic_{n}{z}.png",omit_background=True)
    b.close()
os._exit(0)
