import sys; sys.path.insert(0,'/tmp/ono/av'); import prova2 as P, re
from playwright.sync_api import sync_playwright
from PIL import Image
I='/tmp/ono_v1/ono/interface/'; H=open(I+'index.html').read(); i=H.index('<svg class="oculos"'); s=H[i:H.index('</svg>',i)+6]; css=open(I+'ono.css').read()
liz=re.sub(r'width="\d+" height="\d+"','width="440"',P.olho,count=1); ono=s.replace('width="90" height="36"','width="560" height="224"')
h=f'<html data-tema="jg-escuro"><style>{css}\nbody{{margin:0;padding:20px;background:#121b2b;display:flex;gap:60px;align-items:center}}.x .palp,.x .lagr{{display:none}}</style><svg width=0 height=0 style="position:absolute"><defs>{P.mao}{P.hach}</defs></svg><span class=x>{liz}</span>{ono}<span class=x>{P.olho}</span>{s}</html>'
import os; os.makedirs('/tmp/ono/n/l',exist_ok=True)
js=open(I+'ono.js').read(); L=js[js.index('const LEITURA'):]; L=L[:L.index('\n')]
with sync_playwright() as p:
    b=p.chromium.launch(channel="chrome"); g=b.new_page(viewport={"width":1400,"height":300}); g.set_content(h)
    g.evaluate(L.replace('const LEITURA','window.LEI')+";document.querySelectorAll('.oculos .olhar').forEach(o=>o.animate(LEI,{duration:3600,iterations:Infinity}))")
    for k in range(216):
        g.evaluate("t=>{document.getAnimations().forEach(a=>{a.pause();a.currentTime=t});document.querySelectorAll('svg').forEach(v=>{v.pauseAnimations();v.setCurrentTime(t/1000)})}",k*1000/30); g.screenshot(path=f'/tmp/ono/n/l/{k:04d}.jpg',type='jpeg',quality=92,animations='allow')
