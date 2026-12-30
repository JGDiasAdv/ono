import os
from playwright.sync_api import sync_playwright
N='/tmp/ono_v1/ono/interface/'; H=open(N+'index.html').read(); c=open(N+'ono.css').read(); i=H.index('<svg class="oculos"'); s=H[i:H.index('</svg>',i)+6]
big=s.replace('width="94" height="40"','width="300" height="128"')
os.makedirs('/tmp/ono/f7',exist_ok=True)
passo="t=>{document.getAnimations({subtree:true}).forEach(a=>{a.pause();a.currentTime=t});document.querySelectorAll('svg').forEach(v=>{v.pauseAnimations();v.setCurrentTime(t/1000)})}"
col=lambda k,t:f'<div class="q {k}"><div class="m">{big}</div><div class="p">{s}</div><p>{t}</p></div>'
with sync_playwright() as p:
    b=p.chromium.launch(channel="chrome"); g=b.new_page(viewport={"width":800,"height":420})
    g.set_content(f'<html data-tema="jg-escuro"><style>{c}\nbody{{margin:0;background:#121b2b;display:flex}}.q{{flex:1;text-align:center;padding-top:60px}}.p{{margin:44px 0 24px}}p{{font:400 15px Inter,Segoe UI,Arial;color:#a7a9ae}}</style>{col("","Parado")}{col("lendo","Trabalhando")}')
    for n in range(180): g.evaluate(passo,n*40); g.screenshot(path=f'/tmp/ono/f7/{n:04d}.jpg',type='jpeg',quality=92)
    b.close()
