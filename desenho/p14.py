"""1.2.1: sem a faixa de contadores (pedido da pessoa, 22/12/2026)."""
import re
B = '/tmp/ono/interface_107/'


def sub(f, pares):
    s = open(f, encoding='utf-8').read()
    for a, b in pares:
        assert s.count(a) == 1, (f, s.count(a), a[:100])
        s = s.replace(a, b)
    open(f, 'w', encoding='utf-8').write(s)


f = B + 'index.html'
s = open(f, encoding='utf-8').read()
s, n = re.subn(r'  <section class="contadores".*?</section>\n', '', s, flags=re.S)
assert n == 1
open(f, 'w', encoding='utf-8').write(s)
f = B + 'ono.css'
s = open(f, encoding='utf-8').read()
s = s.replace(".tela:has(.av.grande) .contadores{display:none}.tela:has(.av.grande) .topo{margin-bottom:calc(1.5*var(--e))}", "")
s = s.replace(".contadores{grid-template-columns:repeat(2,minmax(0,1fr));row-gap:calc(2*var(--e))}.contadores>div:nth-child(3){padding-left:0;border-left:0}", "")
s = s.replace(".rot.forte{color:var(--texto)}.contadores .rot,.av .rot", ".rot.forte{color:var(--texto)}.av .rot").replace(":is(.contadores,.av,.prs)", ":is(.av,.prs)")
s = re.sub(r'^\.contadores.*\n', '', s, flags=re.M)
s = s.replace("topo de 48, quatro contadores, abas de 30", "topo de 48, abas de 30").replace(".topo{gap:calc(2*var(--e));padding:var(--e);", ".topo{gap:calc(2*var(--e));padding:var(--e);margin-bottom:calc(2*var(--e));")
assert 'contadores' not in s
open(f, 'w', encoding='utf-8').write(s)
sub(B + 'ono.js', [
    ("  const põe = (id, n) => { const e = $(id); if (e.textContent !== String(n)) e.textContent = n; };\n", ""),
    ("  põe('#n-agora', agora); põe('#n-fila', rot.length + ped.length - agora); põe('#n-voce', pend); põe('#n-hoje', E.pedidos.filter(p => p.etapa === 'pronto' && p.criado.startsWith(hoje)).length);\n", ""),
    ("function topo(pend) {", "function topo() {"), ("  topo(pr.length);\n", "  topo();\n"), ("topo, contadores e barra", "topo e barra"),
])
sub('/tmp/ono/n/montar.py', [("#situacao,.contadores,.abas", "#situacao,.abas"), ("surge([$('.contadores'), $('#abas')", "surge([$('#abas')")])
sub('/tmp/ono_v1/testes/test_design.py', [
    ("recuo: ['#oculos', '.contadores .rot']", "recuo: ['#oculos']"), ("recuoD: ['#tema', '.contadores']", "recuoD: ['#tema']"),
    ("5. topo e contadores entram 8", "5. o topo entra 8"),
    ('topo, cont, n, abas, trilho = r(".topo"), r(".contadores"), r(".contadores .n"), r("#abas .on")', 'topo, abas, trilho = r(".topo"), r("#abas .on")'),
    ("    assert cont[:2] == [24, 88] and abs(cont[3] - 82.5) < .6, cont\n    assert abs(n[1] - 104.5) < .6 and n[3] == 48, n\n", "    assert tela.evaluate(\"document.querySelector('.contadores')\") is None   # a pessoa não quer a faixa de números da Liz\n"),
    ("abs(abas[1] - 194.5) < .6", "abs(abas[1] - 80) < .6"), ("[1] - 240.5) < .6", "[1] - 126) < .6"),
])
for f in ('ono/__init__.py', 'LEIA-ME.txt'):
    b = open('/tmp/ono_v1/' + f, 'rb').read()
    assert b.count(b'1.2.0') == 1, f
    open('/tmp/ono_v1/' + f, 'wb').write(b.replace(b'1.2.0', b'1.2.1'))
