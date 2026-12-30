"""1.2.1: o design de antes (1.1.0) com só os espaçamentos da Liz (pedido da pessoa, 22/12/2026)."""
import shutil
B = '/tmp/ono/interface_107/'
shutil.copytree('/tmp/ono/interface_antes10', B, dirs_exist_ok=True)
shutil.copy('/tmp/ono/n/montar_antes10.py', '/tmp/ono/n/montar.py')
shutil.copy('/tmp/ono/linha_antes10.js', '/tmp/ono_v1/ono/interface/linha.js')


def sub(f, pares):
    s = open(f, encoding='utf-8').read()
    for a, b in pares:
        assert s.count(a) == 1, (f, s.count(a), a[:110])
        s = s.replace(a, b)
    open(f, 'w', encoding='utf-8').write(s)


sub(B + 'ono.css', [
    (".fila>div{flex:0 1 168px}", ".fila>div{flex:0 1 140px}"),
    ('/* ------------------------------------------------------------------ avatar: O-N-O', '''/* ------------------------------------------------------------------ ESPAÇAMENTOS DA LIZ (22/12/2026): só as distâncias, medidas na tela dela. O desenho é o do ONO.
   Topo: 48 de altura, 8 para dentro, 16 entre as peças. 24 até as abas, 16 até os cartões, 8 entre cartões. Dentro do cartão: 16 na borda, 8 e 12 entre os blocos, 16 antes de um campo. */
.topo{gap:calc(2*var(--e));padding:var(--e)}.topo .versao{margin:0}
.abas{margin:calc(3*var(--e) - 4px) -4px calc(2*var(--e) - 4px)}
.lista{padding-bottom:calc(4*var(--e))}#l-recentes:not(:empty),#l-historico:not(:empty){margin-top:var(--e)}[data-tela=aovivo] .lista{padding-bottom:0}
.resp,.resp.direta{margin-top:var(--e)}.al{margin-top:var(--e)}
.prs{margin:calc(1.5*var(--e)) 0;padding:var(--e) calc(1.5*var(--e)) 0}.prs>.rot{margin-bottom:calc(.5*var(--e))}
.pr,.pr+.pr{padding:calc(1.5*var(--e)) 0}.prs>.rot+.pr{padding-top:calc(.5*var(--e))}.pr-t{margin-bottom:2px}
.lt{margin-top:calc(1.5*var(--e))}.lt i{margin-bottom:6px}.pr .diz{margin-top:calc(1.5*var(--e))}.fatos{margin-top:var(--e);padding-top:var(--e)}.pr p.pq,.pr .al{margin-top:calc(.5*var(--e))}
.ped textarea{margin-top:calc(2*var(--e))}

/* ------------------------------------------------------------------ avatar: O-N-O'''),
])
sub('/tmp/ono/n/montar.py', [
    ('--corte:.2146;--texto-p:16px;', '--corte:.2146;--texto-p:13px;   /* 13 + 3,2 da curva = 16,2 até a letra, como na cápsula da Liz */'),
    ("c=c[:i]+'''.pl{--h:32px;", "c=c[:i]+'''.pl{--h:30px;"), ('justify-content:center;gap:var(--e);flex:none;min-height:var(--h)', 'justify-content:center;gap:6px;flex:none;min-height:var(--h)'),
    ('(32 - 18) ÷ 2 = 7', '(30 - 18) ÷ 2 = 6'), ('round 16px)}\n.ind .pl', 'round 15px)}\n.ind .pl'),
    ('display:block;overflow:visible;margin-right:var(--e)}', 'display:block;overflow:visible}'),
    ("addEventListener('resize', () => capsula(false));", "addEventListener('resize', () => capsula(false));\n{ const o = new ResizeObserver(() => capsula(false)); $$('#abas button').forEach(b => o.observe(b)); }   // fonte, tema ou contador mudam a largura das abas"),
    ('@media (prefers-reduced-motion:reduce){*,::before', '@media (prefers-reduced-motion:reduce){.abas.pronta .ind{transition:none!important}*,::before'),
])
f = '/tmp/ono_v1/testes/test_design.py'
s = open(f, encoding='utf-8').read()
s = s[:s.index('\n\ndef test_layout_da_liz(tela):')] + '''

def test_espacamentos_da_liz(tela):
    """Só as distâncias da Liz, na mesma janela de 840 x 762 (fonte/desenho/liz_viva.py). O desenho é o do ONO: nada de contadores nem barra lateral."""
    tela.set_viewport_size({"width": 840, "height": 762}); tela.evaluate("aplicarTema(''); ir('consultar')"); tela.wait_for_timeout(100)
    r = lambda s: tela.evaluate("s => { const r = document.querySelector(s).getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom].map(x => +x.toFixed(1)); }", s)
    topo, oc, nome, ver, tema, aba, cd = r(".topo"), r("#oculos"), r("h1"), r("#versao"), r("#tema"), r("#abas .on"), r("section:not([hidden]) .cd")
    assert topo[1] == 16 and topo[3] - topo[1] == 52 and oc[0] - topo[0] == 8 and topo[2] - tema[2] == 8, topo
    assert abs(nome[0] - oc[2] - 16) < .6 and abs(tema[0] - ver[2] - 16) < .6, (oc, nome, ver, tema)
    assert abs(aba[1] - topo[3] - 24) < .6 and aba[3] - aba[1] == 30 and abs(cd[1] - aba[3] - 16) < .6, (aba, cd)
    assert tela.evaluate("document.querySelector('.contadores,#lc,.fundo')") is None
    tela.set_viewport_size({"width": 1040, "height": 820})
''' + s[s.index('\n\ndef test_capsula_acompanha'):]
for a, b in [("'h1', '#situacao', '#versao', '#tema'].map", "'h1', '#versao', '#tema'].map"),
             ("document.querySelector('#tela').scrollHeight - document.querySelector('#tela').clientHeight}", "document.documentElement.scrollHeight - innerHeight}"),
             ("perto(meio($('.av strong')), meio($('#av-sobre')), 'título na mesma linha')", "perto(base($('.av strong')), base($('#av-sobre')), 'título na mesma linha')")]:
    assert s.count(a) == 1, a
    s = s.replace(a, b)
open(f, 'w', encoding='utf-8').write(s)
