"""1.6.1: emblema JG em pixels na abertura (zip da pessoa, 22/12/2026) e as letras de ONO com respiro."""
import re
exec(open('/tmp/ono/n/p20.py').read().split("R, B =")[0])
B = '/tmp/ono/interface_107/'
le = lambda t: re.findall(r'<rect class="x j" x="(\d+)" y="(\d+)"[^>]*?fill="(#\w+)"[^>]*style="([^"]+)"', open(f'/tmp/emb_x/Emblema JG animado - {t}.svg', encoding='utf-8').read())
cor = {('#e6e6e6', '#141413'): 'a', ('#8c8c8c', '#b0aea5'): 'b', ('#e6e6e6', '#d97757'): 'ga', ('#8c8c8c', '#d97757'): 'gb'}
px = ''.join(f'<rect class="p{cor[c, d]}" x="{x}" y="{y}" width="1" height="1" style="{e.replace(".0px", "px").replace("0.", ".").replace("animation-delay", "--z")}"/>' for (x, y, c, e), (_, _, d, _) in zip(le('Ai Meu Deus'), le('Acerola')))
assert px.count('<rect') == 93
svg = f'<svg class="jgpx" viewBox="0 0 24 16" shape-rendering="crispEdges" aria-hidden="true">{px}<rect class="pgb jgcur" x="21" y="11" width="2" height="4"/></svg>'
s = open(B + 'index.html', encoding='utf-8').read(); i = s.index('<svg class="jgvet"'); j = s.index('</svg>', i) + 6
s = s[:i] + svg + s[j:]; k = s.find('<svg class="jgpx"', i + len(svg)); print('outro jgpx?', k, s.count('jgpx'))
open(B + 'index.html', 'w', encoding='utf-8', newline='').write(s)
s = open('/tmp/ono/n/montar.py', encoding='utf-8').read()
a = ".jgbox svg{display:block;width:36px;height:24px;overflow:visible}"; print('montar', s.count(a), 'jg:', [l[:160] for l in s.splitlines() if 'jgbox' in l])
s = s.replace(a, """/* emblema JG: os pixels chegam espalhados, girando, e se encaixam; depois o cursor pisca. --px é um número inteiro de pixels da tela (medir), para ficar nítido */
.jgbox svg{display:block;width:calc(24*var(--px,2px));height:calc(16*var(--px,2px));margin:calc(12px - 8*var(--px,2px)) 0;overflow:visible}
.jgpx .pa{fill:var(--jg-a)}.jgpx .pb{fill:var(--jg-b)}.jgpx .pga{fill:var(--jg-ga,var(--jg-a))}.jgpx .pgb{fill:var(--jg-gb,var(--jg-b))}
.jgpx rect:not(.jgcur){transform-box:fill-box;transform-origin:center;animation:jg-junta .77s calc(3s + var(--z)) both}
@keyframes jg-junta{0%{opacity:0;transform:translate(var(--dx),var(--dy)) rotate(var(--g)) scale(.2);animation-timing-function:cubic-bezier(.34,1.56,.64,1)}36%{opacity:1}100%{opacity:1;transform:none}}
.jgcur{animation:jg-acende 4.96s step-end both,jg-pisca 1s step-end 4.96s infinite}@keyframes jg-acende{from{opacity:0}to{opacity:1}}@keyframes jg-pisca{50%{opacity:0}}""")
a = "#h-n{position:relative;z-index:1;transform-origin:0 0}"; assert s.count(a) == 1
s = s.replace(a, "#h-n{position:relative;z-index:1;transform-origin:0 0;margin:0 var(--vao)}   /* na fonte de largura fixa as três letras quase se tocam: o vão extra é igual dos dois lados do N */")
a = "function medir() {   // onde"; assert s.count(a) == 1 or print('medir', s.count(a))
s = s.replace("  if (aberto) return;\n  const o = $('#oculos'), c =", "  if (aberto) return;\n  $('#assinatura').style.setProperty('--px', Math.round(2 * devicePixelRatio) / devicePixelRatio + 'px');\n  const o = $('#oculos'), c =")
assert '--px\', Math' in s
s = s.replace(".ass-and,.jgbox{animation-delay:3.1s}", ".ass-and{animation-delay:3.1s}").replace(".ass-por,.ass-and,.jgbox{animation:aparece", ".ass-por,.ass-and{animation:aparece")
open('/tmp/ono/n/montar.py', 'w', encoding='utf-8', newline='').write(s)
