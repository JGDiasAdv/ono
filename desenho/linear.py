import sys,re; sys.path.insert(0,'/tmp/ono/n'); import oculos as O
from playwright.sync_api import sync_playwright
L=open('/mnt/user-data/uploads/Liz/liz-python/liz/recursos/interface/index.html').read()
liz=re.search(r'<svg class="marca-padrao".*?</svg>',L,re.S)[0]
X,R=20,15
def oc(v,w=2):
    n=5-w/2-w*.4   # as pernas do N encostam nos aros
    aro=lambda s:f'<g transform="translate({s*X} 0) scale({s} 1)"><circle r="{R}" fill="{"#dcdcdc" if v=="B" else "#141414"}" stroke="#dcdcdc" stroke-width="{w}"/><path d="M{(R*R-49)**.5:.2f} -7 H17.6 A2 2 0 0 1 19.6 -5 V5" fill="none" stroke="#dcdcdc" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/></g>'
    olho={'A':'<circle r="7.6" fill="none" stroke="#dcdcdc" stroke-width="1.4"/><circle r="3" fill="#dcdcdc"/>',
          'B':'<circle r="8" fill="#1a1a1a"/><circle cx="-3.1" cy="-3.1" r="1.4" fill="#fff"/>',
          'C':'<circle r="7.6" fill="#dcdcdc"/><circle r="4" fill="#1a1a1a"/><circle cx="-1.5" cy="-1.5" r=".9" fill="#fff"/>'}[v]
    st=f'<path transform="scale({(12 if v!="B" else 14)/66})" d="{O.STAR}" fill="{"#8f8f8f" if v!="B" else "#b5b5b5"}" opacity="{.75 if v!="A" else .9}"/>'
    if v=='A': olho=olho.replace('<circle r="3" fill="#dcdcdc"/>',st+'<circle r="3" fill="#dcdcdc"/>'); st=''
    e=lambda s:f'<g transform="translate({s*X-3} 0)">{olho}{st}</g>'
    N=f'<path d="M{-n} 4.8 V-4.8 L{n} 4.8 V-4.8" fill="none" stroke="#dcdcdc" stroke-width="{w*.9}" stroke-linecap="round" stroke-linejoin="round"/>'
    return lambda W:f'<svg viewBox="-41 -16.4 82 32.8" width="{W}">{aro(-1)}{aro(1)}{e(-1)}{e(1)}{N}</svg>'
big=lambda s,w:re.sub(r'width="\d+" height="\d+"',f'width="{w}"',s,count=1)
h='<style>body{margin:0;background:#060606}.l{display:flex;gap:50px;align-items:center;padding:30px}.palp,.lagr{display:none}</style>'
h+='<div class=l>'+big(liz,300)+oc('A')(420)+oc('B')(420)+oc('C')(420)+'</div><div class=l>'+liz+''.join(oc(v)(90) for v in 'ABC')+'</div>'
with sync_playwright() as p:
    b=p.chromium.launch(channel="chrome"); g=b.new_page(viewport={"width":1780,"height":330}); g.set_content(h); g.screenshot(path='/tmp/ono/n/lin.png'); b.close()
