"""1.3.0: o design da 1.2 sem o fundo de linhas, sem os contadores e sem a barra ONO and Claude (pedido da pessoa, 22/12/2026)."""
import re, shutil, zipfile
B = '/tmp/ono/interface_107/'
shutil.copytree('/tmp/ono/interface_liz_inteira', B, dirs_exist_ok=True)
shutil.copy('/tmp/ono/n/montar_liz_inteira.py', '/tmp/ono/n/montar.py')
with zipfile.ZipFile('/mnt/project-files/ono/ONO-V1.2.1.zip') as z:
    open('/tmp/ono_v1/ono/interface/linha.js', 'wb').write(z.read('ONO/ono/interface/linha.js'))
le = lambda f: open(f, encoding='utf-8').read()
def grava(f, s): open(f, 'w', encoding='utf-8').write(s)
def troca(s, a, b):
    assert s.count(a) == 1, (s.count(a), a[:90]); return s.replace(a, b)

# página: sai o fundo e a barra lateral
s = le(B + 'index.html')
ls = [l for l in s.split('\n') if not l.startswith('<div class="fundo"')]
i = next(k for k, l in enumerate(ls) if l.startswith('<aside class="lc"')); j = next(k for k, l in enumerate(ls) if l.startswith('<button class="lc-trilho"'))
assert 'script' not in '\n'.join(ls[i:j + 1])
grava(B + 'index.html', '\n'.join(ls[:i] + ls[j + 1:]))

# estilo
fora = ('.fundo', '.luz-f', '.fx{', '[data-tema] .fx{', '@keyframes fx-anda', '.lc', '/* barra ONO and Claude', '@media(max-width:900px){.lc{', '.bon')
s = '\n'.join(l for l in le(B + 'ono.css').split('\n') if not l.startswith(fora))
s = re.sub(r':root\{--lc-l:340px.*?--aceso:var\(--ok\)\}', ':root{--aceso:var(--ok)}', s)
s = '\n'.join(l for l in s.split('\n') if not re.match(r'\[data-tema="[\w-]+"\]\{--bon-', l))
s = troca(s, 'Tela que rola por dentro, trilho de 56 à direita (340 aberto), topo de 48', 'Tela que rola por dentro, topo de 48')
assert not re.search(r'\.lc|--lc|bon-|\.fundo|\.fx', s), re.findall(r'.{30}(?:\.lc|--lc|bon-|\.fundo|\.fx).{30}', s)
grava(B + 'ono.css', s)

# programa da página
s = le(B + 'ono.js')
s = troca(s, "  barra();\n}\n$('#situacao')", "}\n$('#situacao')")
i = s.index("let barraAntes = ''"); j = s.index('function trocar(')
s = s[:i] + '\n' + s[j:]
s = troca(s, "enfeitar(document.body); $('#lc-ocultar').append(icone('fecharbarra')); });", "enfeitar(document.body); });")
assert not re.search(r'#lc|corpoLc|esconder|barra\(', s), re.findall(r'.{40}(?:#lc|corpoLc|esconder|barra\().{40}', s)
grava(B + 'ono.js', s)
s = le('/tmp/ono/n/montar.py')
s = troca(s, 'padding:var(--P);right:var(--lc-l)}.lc-oculta .tela{right:var(--lc-t)}@media(max-width:900px){.tela{right:var(--lc-t)}}', 'padding:var(--P)}')
assert '--lc' not in s
grava('/tmp/ono/n/montar.py', s)

# testes
f = '/tmp/ono_v1/testes/test_design.py'
s = le(f)
s = troca(s, '"lista": 9}.get(c["tipo"])   # na lista o navegador soma 4: 9 + 4 = 13;', '"lista": 13}.get(c["tipo"])   #')
s = troca(s, "'h1', '#versao', '#tema'].map", "'h1', '#situacao', '#versao', '#tema'].map")
s = troca(s, "document.documentElement.scrollHeight - innerHeight}", "document.querySelector('#tela').scrollHeight - document.querySelector('#tela').clientHeight}")
s = troca(s, "perto(base($('.av strong')), base($('#av-sobre')), 'título na mesma linha')", "perto(meio($('.av strong')), meio($('#av-sobre')), 'título na mesma linha')")
i = s.index('def test_espacamentos_da_liz(tela):'); j = s.index('def test_capsula_acompanha')
s = s[:i] + '''def test_layout_da_liz(tela):
    """Medidas da tela da Liz na mesma janela de 840 x 762 (fonte/desenho/liz_viva.py), sem o que a pessoa tirou: contadores, fundo de linhas e barra lateral."""
    tela.set_viewport_size({"width": 840, "height": 762}); tela.evaluate("aplicarTema(''); ir('consultar')"); tela.wait_for_timeout(100)
    r = lambda s: tela.evaluate("s => { const r = document.querySelector(s).getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom].map(x => +x.toFixed(1)); }", s)
    topo, oc, tema, aba, cd = r(".topo"), r("#oculos"), r("#tema"), r("#abas .on"), r("section:not([hidden]) .cd")
    assert topo[1] == 16 and topo[3] - topo[1] == 48 and oc[0] - topo[0] == 8 and topo[2] - tema[2] == 8, (topo, oc, tema)
    assert abs(aba[1] - 80) < .6 and aba[3] - aba[1] == 30 and abs(cd[1] - 126) < .6, (aba, cd)
    assert tela.evaluate("document.querySelector('.contadores,.fundo,[class^=lc],.bon')") is None
    assert tela.evaluate("!!document.querySelector('#situacao')")
    tela.set_viewport_size({"width": 1040, "height": 820})


''' + s[j:]
grava(f, s)
