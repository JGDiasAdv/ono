import sys,os,threading,io,time
sys.path[:0]=['/tmp/ono_v1/testes']
import test_ono as T
from ono import painel, configuracao as C
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright
C.salvar({"cpf":T.CPF}); C.guardar_senha("x")
x=painel.Painel(); s=x.servidor(0); threading.Thread(target=s.serve_forever,daemon=True).start()
v=x.motores.vivo
def quadro(m,t,c):
    im=Image.new('RGB',(1280,860),'white'); d=ImageDraw.Draw(im); d.rectangle((0,0,1280,110),fill=c); d.text((40,30),t,fill='white',font_size=48)
    for y in range(180,800,60): d.rectangle((40,y,40+(y*7)%900+200,y+16),fill='#ccd')
    b=io.BytesIO(); im.save(b,'JPEG'); m.tela.canal=type('X',(),{'send_bytes':lambda *a:None})(); m.proc=object(); m.tela.quadro,m.tela.site,m.tela.n=b.getvalue(),t,1
a,b_,c=x.motores.lista
for m,t,k,q,f in ((a,'pje.trt6.jus.br','#0b4f8a','Maria Exemplo','0000001-23.2024.5.06.0001: baixando documento 20 de 84'),(b_,'pje.trt6.jus.br','#0b4f8a','João Modelo','0000002-23.2024.5.06.0001: consultando...'),(c,'eproc1g.tjrs.jus.br','#345','Ana Teste','TJRS: entrando')):
    x.motores.reservar(m.n,{str(m.n)}); quadro(m,t,k); v.assunto[m.nome]=q; v.motor(f,m.nome)
v.assunto['claude']='Pedro Fictício'; v.dizer('claude','O Claude está lendo o processo e preparando a resposta','pensar')
with sync_playwright() as pw:
    b=pw.chromium.launch(channel='chrome'); ims=[]
    for w,h,tema in ((840,762,''),(840,762,'claro'),(560,900,'')):
        g=b.new_page(viewport={'width':w,'height':h}); er=[]; g.on('pageerror',lambda e:er.append(str(e)))
        g.goto(f'http://127.0.0.1:{s.server_address[1]}/'); g.evaluate("revelar(true)"); g.evaluate("ir('aovivo')")
        if tema: g.evaluate("()=>{const t=[...document.querySelectorAll('[data-tema]')];document.documentElement.dataset.tema=TEMAS?Object.keys(TEMAS)[1]:'x'}") if g.evaluate("typeof TEMAS!=='undefined'") else None
        g.wait_for_timeout(2500)
        if w==560 or tema: g.locator('.nv').nth(2).click(); g.wait_for_timeout(600)
        p=f'/tmp/ono/n/v3_{len(ims)}.png'; g.screenshot(path=p); print(er, g.evaluate("[...document.querySelectorAll('.navs,.nv,.terminal,#av')].map(e=>{const r=e.getBoundingClientRect();return e.className+' '+[r.x,r.y,r.width,r.height].map(Math.round)})")); ims.append(Image.open(p)); g.close()
    b.close()
W=sum(i.width for i in ims); o=Image.new('RGB',(W,900)); X=0
for i in ims: o.paste(i,(X,0)); X+=i.width
o.save('/tmp/ono/n/vivo3.png'); os._exit(0)
