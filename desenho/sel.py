from playwright.sync_api import sync_playwright
import numpy as np, io
from PIL import Image
H='<body style="margin:0;background:#fff"><style>*{font:13px sans-serif;border:0;margin:0;color:#000;box-sizing:border-box;background:#fff}</style>'
with sync_playwright() as p:
    b=p.chromium.launch(); g=b.new_page(viewport={'width':300,'height':40})
    for h in ('<input value="HHH" style="padding:8px 12px">','<select style="padding:8px 12px;appearance:none"><option>HHH</select>','<select style="padding:8px 12px"><option>HHH</select>'):
        g.set_content(H+h); a=np.asarray(Image.open(io.BytesIO(g.screenshot())).convert('L'))
        print(h[:50], np.where((a<128).any(0))[0][0])
    b.close()
