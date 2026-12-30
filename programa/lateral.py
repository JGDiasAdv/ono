"""A faixa com o óculos, ao lado das boas-vindas do instalador. Uso: lateral.py <interface> <saida.bmp>"""
import io, sys
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright
P, L, A = Path(sys.argv[1]).resolve(), 164, 314   # medidas da faixa no NSIS; desenhada em triplo, para telas ampliadas
o = L - 2 * 20                                     # 20 de folga de cada lado
svg = (P / 'icone.svg').read_text(encoding='utf-8').replace('<svg ', '<svg style="position:absolute;left:%dpx;top:%dpx;width:%dpx;height:%dpx" ' % (20, (A - o) // 2, o, o), 1)
with sync_playwright() as pw:
    b = pw.chromium.launch(channel='chrome'); g = b.new_page(viewport={'width': L, 'height': A}, device_scale_factor=3)
    g.set_content('<body style="margin:0;background:#fff">' + svg)
    Image.open(io.BytesIO(g.screenshot())).convert('RGB').save(sys.argv[2]); b.close()
