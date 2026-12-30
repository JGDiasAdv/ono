# filma só o óculos lendo, uma volta completa: grande nos dois desenhos e no tamanho do canto; e confere a folga entre íris e aro
import sys,os,threading
sys.path.insert(0,'/tmp/ono_v1/testes'); sys.path.insert(0,'/tmp/ono_v1')
import re
from PIL import Image
from playwright.sync_api import sync_playwright
I='/tmp/ono_v1/ono/interface/'; H=open(I+'index.html').read(); i=H.index('<svg class="oculos"'); s=H[i:H.index('</svg>',i)+6]
css=open(I+'ono.css').read(); js=open(I+'ono.js').read(); L=js[js.index('const LEITURA'):js.index('let olhos')]
cx=lambda t,w,h:f'<div class=cx {t}><div class=p>{s.replace("width=\"90\" height=\"36\"",f"width=\"{w}\" height=\"{h}\"")}</div></div>'
T=['','data-tema="jg-escuro"','data-tema="editorial-claro"','data-tema="editorial-escuro"','data-tema="jg-claro"']
os.makedirs('/tmp/ono/n/r',exist_ok=True)
with sync_playwright() as p:
    b=p.chromium.launch(channel='chrome'); g=b.new_page(viewport={'width':1280,'height':480}); out=[]
    pg=lambda c:f'<html><style>{css}\nbody{{margin:0;display:flex;flex-wrap:wrap}}.cx{{background:var(--fundo);display:grid;place-items:center}}.oculos{{margin:0}}{c}</style>'
    g.set_content(pg('.g{display:flex}.g .cx{width:640px;height:340px}.k{display:flex}.k .cx{width:256px;height:140px}')+'<div class=g>'+cx(T[0],500,200)+cx(T[1],500,200)+'</div><div class=k>'+''.join(cx(t,90,36) for t in T)+'</div>')
    d=g.evaluate(L+";window.L=LEITURA;window.A=[...document.querySelectorAll('.olhar')].map(o=>o.animate(L.quadros,{duration:L.duracao,iterations:Infinity}));L.duracao"); print('volta',d,'ms; olhos',g.evaluate('A.length'))
    N=round(d*30/1000)
    for k in range(N):
        g.evaluate("t=>document.getAnimations().forEach(a=>{a.pause();a.currentTime=t})",k*1000/30); g.screenshot(path=f'/tmp/ono/n/r/{k:04d}.jpg',type='jpeg',quality=93,animations='allow')
        out.append(g.evaluate("(()=>{const m=new DOMMatrix(getComputedStyle(document.querySelector('.olhar')).transform);return [m.e,m.f]})()"))
    r=max((x*x+y*y)**.5 for x,y in out); print('folga até o aro: linear %.2f, mão %.2f'%(14-8-r,14-7.6-r)); print('maior passo por quadro %.2f'%max(abs(a[0]-b[0]) for a,b in zip(out,out[1:])))
    print(' '.join('%.1f/%.1f'%tuple(v) for v in out[::4])); b.close()
o=Image.new('RGB',(1920,960)); K=[0,9,20,33,46,60,75,90,N-4]
[o.paste(Image.open(f'/tmp/ono/n/r/{k:04d}.jpg').resize((640,240)),((j%3)*640,(j//3)*240)) for j,k in enumerate(K)]; o.crop((0,0,1920,720)).save('/tmp/ono/n/r.png')
