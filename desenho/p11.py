B='/tmp/ono/interface_107/'
def sub(f,ps):
    s=open(f,encoding='utf-8').read()
    for a,b in ps:
        assert s.count(a)==1,(f,s.count(a),a); s=s.replace(a,b)
    open(f,'w',encoding='utf-8').write(s)
sub(B+'ono.js',[("['Resumo do processo', 'Faça","['Resumo', 'Faça"),("el.append(m.caixa); acoes","el.append(h('div', {class: 'rot msg-t'}, 'Mensagem para o cliente'), m.caixa); acoes")])
sub(B+'ono.css',[(".ped textarea.msg{margin-top:calc(2*var(--e))}",""".ped textarea.msg{margin-top:0}.msg-t{margin:calc(2*var(--e)) 0 var(--e);font-size:11px;letter-spacing:.14em;text-transform:uppercase}[data-tema] .msg-t{font-family:"JetBrains Mono",Consolas,monospace}
/* lista: a seta é desenhada, a um raio da ponta, como a da Liz */
select.pl{appearance:none;padding-right:calc(var(--h)/2 + 4px + 6px)!important;background-image:linear-gradient(45deg,transparent 50%,currentColor 50%),linear-gradient(135deg,currentColor 50%,transparent 50%);background-size:4px 4px;background-repeat:no-repeat;background-position:right calc(var(--h)/2) center,right calc(var(--h)/2 - 4px) center}select.pl :is(option,optgroup){background:var(--solido);color:var(--texto)}""")])
sub('/tmp/ono/n/montar.py',[("/* o navegador já põe 4px antes do texto da lista */\\n",""),("var(--h)/2*var(--corte) - 5px)}')","var(--h)/2*var(--corte) - 1px)}')")])
f='/tmp/ono_v1/testes/test_design.py'; s=open(f,encoding='utf-8').read()
for a,b in [('{"texto": 16, "etiqueta": 8, "lista": 12}','{"texto": 13, "etiqueta": 8, "lista": 13}'),('   # na lista o navegador já soma 4','   # 13 + a curva = os 16,2 da cápsula da Liz'),
 ("(este 16)" if False else "o espaço pedido (16)","o espaço pedido (13)"),
 ("esquerda: ['#oculos', '#abas button',","recuo: ['#oculos', '.contadores .rot'].map(s => document.querySelector(s).getBoundingClientRect().left),\n    recuoD: ['#tema', '.contadores'].map(s => document.querySelector(s).getBoundingClientRect().right),\n    esquerda: ['#abas button',"),
 ("direita: ['#tema', 'section:not","direita: ['section:not"),("'h1', '#tema'].map","'h1', '#situacao', '#versao', '#tema'].map"),
 ('("esquerda", "direita", "meio")','("recuo", "recuoD", "esquerda", "direita", "meio")'),
 ("    assert m[\"capsulas\"] and","    if abs(m['recuo'][0] - m['esquerda'][0] - 8) > .06: erros.append('5. topo e contadores entram 8, como na Liz')\n    assert m[\"capsulas\"] and"),
 ("document.documentElement.scrollHeight - innerHeight}","document.querySelector('#tela').scrollHeight - document.querySelector('#tela').clientHeight}"),
 ("perto(base($('.av strong')), base($('#av-sobre')), 'título na mesma linha')","perto(meio($('.av strong')), meio($('#av-sobre')), 'título na mesma linha')"),
 ("/ 2), 'ponto do selo')","/ 2 + 0), 'ponto do selo')")]:
    assert s.count(a)==1,(s.count(a),a); s=s.replace(a,b)
s+='''

def test_layout_da_liz(tela):
    """Medidas tiradas da tela da Liz aberta na mesma janela de 840 x 762 (fonte/desenho/liz_viva.py)."""
    tela.set_viewport_size({"width": 840, "height": 762}); tela.evaluate("aplicarTema(''); esconder(true); ir('consultar')"); tela.wait_for_timeout(100)
    r = lambda s: tela.evaluate("s => { const r = document.querySelector(s).getBoundingClientRect(); return [r.left, r.top, r.width, r.height].map(x => +x.toFixed(1)); }", s)
    topo, cont, n, abas, trilho = r(".topo"), r(".contadores"), r(".contadores .n"), r("#abas .on"), r("#lc-trilho")
    assert topo[:2] == [16, 16] and topo[3] == 48, topo
    assert cont[:2] == [24, 88] and abs(cont[3] - 82.5) < .6, cont
    assert abs(n[1] - 104.5) < .6 and n[3] == 48, n
    assert abs(abas[1] - 194.5) < .6 and abas[3] == 30, abas
    assert abs(r("section:not([hidden]) .cd")[1] - 240.5) < .6, r("section:not([hidden]) .cd")
    assert trilho == [784, 0, 56, 762], trilho
    tela.evaluate("esconder(false)"); assert r("#lc") == [500, 0, 340, 762] and r("#tela")[2] == 784   # estreita: abre por cima
    tela.set_viewport_size({"width": 1280, "height": 800}); assert r("#lc")[0] == 940 and r("#tela")[2] == 940   # larga: a tela encolhe
    tela.evaluate("esconder(true)"); tela.set_viewport_size({"width": 1040, "height": 820})
'''
open(f,'w',encoding='utf-8').write(s)
