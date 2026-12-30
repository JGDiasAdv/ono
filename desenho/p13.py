f = '/tmp/ono/n/montar.py'
s = open(f, encoding='utf-8').read()
a = "addEventListener('resize', () => capsula(false));"
assert s.count(a) == 1
s = s.replace(a, a + "\n{ const o = new ResizeObserver(() => capsula(false)); $$('#abas button').forEach(b => o.observe(b)); }   // fonte, tema ou contador mudam a largura das abas")
open(f, 'w', encoding='utf-8').write(s)
f = '/tmp/ono_v1/testes/test_design.py'
s = open(f, encoding='utf-8').read()
s += '''

def test_capsula_acompanha_a_aba(tela):
    """A cápsula clara cobre exatamente a aba escolhida, também quando a largura da aba muda depois."""
    tela.evaluate("aplicarTema(''); ir('acessos'); $('#abas .on').style.width = '120px'"); tela.wait_for_timeout(100)
    m = tela.evaluate("(() => { const b = $('#abas .on').getBoundingClientRect(), i = $('#ind').getBoundingClientRect(), c = $('#ind').style.clipPath.match(/[0-9.]+/g).map(Number); return [i.left + c[3] - b.left, i.right - c[1] - b.right]; })()")
    tela.evaluate("$('#abas .on').style.width = ''"); assert max(map(abs, m)) < .6, m
'''
open(f, 'w', encoding='utf-8').write(s)
