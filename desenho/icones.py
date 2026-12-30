"""Gera os icone*.ico da janela, da barra de tarefas e do atalho: um para cada tema, 15 tamanhos em cada.
Até 48 px o desenho é outro, feito de pixels inteiros: reduzido, o óculos grande vira um borrão. Dali para cima é o icone*.svg.
Rodar depois do montar.py: python icones.py <pasta interface> [prévia.png]"""
import io, sys
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright
P = Path(sys.argv[1])
CORES = {'': ('#060606', '#dcdcdc', '#1a1a1a', '#ffffff'), '-jg-escuro': ('#121b2b', '#faf8f2', '#18243a', '#bea152'), '-jg-claro': ('#faf8f2', '#233954', '#faf8f2', '#bea152'),
         '-editorial-claro': ('#faf9f5', '#141413', '#faf9f5', '#d97757'), '-editorial-escuro': ('#1a1918', '#faf9f5', '#262624', '#d97757')}
Z = (16, 20, 24, 28, 30, 32, 36, 40, 48, 60, 64, 72, 96, 128, 256)


def pequeno(s, fundo, aro, lente, olho):
    d = 2 * round(.41 * s / 2); g = 2 if s < 32 else 4               # lente e ponte sempre pares, como o ícone: tudo cai no pixel inteiro
    e = max(1, round(d / 6)); x = (s - 2 * d - g) / 2; y = (s - d) / 2; h = 2 if s < 40 else 4
    p = 2 * max(1, round((d - 2 * e) / 5))                           # o olho: par, no centro da lente
    um = lambda x: f'<circle cx="{x + d / 2}" cy="{s / 2}" r="{d / 2}" fill="{aro}"/><circle cx="{x + d / 2}" cy="{s / 2}" r="{d / 2 - e}" fill="{lente}"/>' \
                   f'<circle cx="{x + d / 2}" cy="{s / 2}" r="{p / 2}" fill="{olho}"/>'
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {s} {s}"><rect width="{s}" height="{s}" rx="{s * 14 / 64}" fill="{fundo}"/>' \
           f'<rect x="{x + d - 1}" y="{(s - h) / 2}" width="{g + 2}" height="{h}" fill="{aro}"/>{um(x)}{um(x + d + g)}</svg>'


todos = {}
with sync_playwright() as pw:
    b = pw.chromium.launch(channel='chrome'); g = b.new_page()
    for nome, cor in CORES.items():
        ims = []
        for s in Z:
            svg = pequeno(s, *cor) if s <= 48 else (P / f'icone{nome}.svg').read_text(encoding='utf-8')
            k = 8 if s <= 64 else 2   # desenhado maior e reduzido em blocos exatos: as bordas saem iguais dos dois lados
            g.set_viewport_size({'width': s * k, 'height': s * k}); g.set_content(f'<style>*{{margin:0}}svg{{display:block;width:{s * k}px;height:{s * k}px}}</style>' + svg)
            ims.append(Image.open(io.BytesIO(g.screenshot(omit_background=True))).convert('RGBa').reduce(k).convert('RGBA'))
        ims[-1].save(P / f'icone{nome}.ico', sizes=[(s, s) for s in Z], append_images=ims[:-1]); todos[nome] = ims
    b.close()
if len(sys.argv) > 2:
    o = Image.new('RGB', (1000, 5 * 170), '#777')
    for l, ims in enumerate(todos.values()):
        x = 4
        for i in ims[:9]: o.paste(i, (x, l * 170 + 4), i); x += i.width + 6
        x = 330
        for k in (0, 2, 5, 7): a = ims[k].resize((160, 160), 0); o.paste(a, (x, l * 170 + 4), a); x += 166
    o.save(sys.argv[2])
