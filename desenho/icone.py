from playwright.sync_api import sync_playwright
from PIL import Image
z=(16,20,24,32,40,48,64,128,256); ims=[]
with sync_playwright() as p:
    b=p.chromium.launch(channel="chrome"); g=b.new_page()
    for s in z:
        f='/tmp/ono_v1/ono/interface/icone.svg' if s>32 else '/tmp/ono/n/ico_p.svg'
        g.set_viewport_size({"width":s,"height":s}); g.set_content(f"<style>*{{margin:0}}svg{{display:block;width:{s}px;height:{s}px}}</style>"+open(f).read()); g.screenshot(path='/tmp/ono/n/_i.png',omit_background=True); ims.append(Image.open('/tmp/ono/n/_i.png').convert('RGBA'))
    b.close()
ims[-1].save('/tmp/ono_v1/ono/interface/icone.ico',sizes=[(s,s) for s in z],append_images=ims[:-1])
o=Image.new('RGB',(760,270),'#777'); x=0
for i in ims: o.paste(i,(x,0),i); x+=i.width+10
o.save('/tmp/ono/n/ic.png')
