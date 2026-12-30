R='/tmp/ono_v1/';B='/tmp/ono/interface_107/'
def sub(f,ps):
    s=open(f,encoding='utf-8').read()
    for a,b in ps:
        assert s.count(a)==1,(f,s.count(a),a); s=s.replace(a,b)
    open(f,'w',encoding='utf-8').write(s)
sub(R+'ono/interface/linha.js',[('agenda: ${S[s][1].toLowerCase()} para','agenda: ${S[s][1].toLowerCase().replace(/trt|tst/g,m=>m.toUpperCase())} para')])
sub(B+'ono.js',[("[v.ha, v.dep, 'conferido","[v.ha, v.dep.replace(/\\.$/, ''), 'conferido"),("lido ? 'Consultado agora'","lido ? 'Consultado'")])
sub(B+'ono.css',[('select.pl{background:var(--solido)','select.pl{background-color:color-mix(in srgb,var(--texto) 5%,var(--fundo))'),
 ('.prs>.rot{margin:0 0 var(--e);','.prs>.rot{margin:0 0 calc(1.5*var(--e));'),
 ('.pr{padding:0 0 calc(2*var(--e))}','.prs{margin-bottom:calc(2*var(--e))}.pr{padding:0 0 calc(2*var(--e))}')])
sub(R+'testes/test_design.py',[("  tela.set_viewport_size({\"width\": 840, \"height\": 762})\n" if False else '    m = tela.evaluate("""() => { aplicarTema(\'\'); ir(\'aovivo\');','    tela.wait_for_timeout(100)   # a altura da tela acompanha a janela no quadro seguinte\n    m = tela.evaluate("""() => { aplicarTema(\'\'); ir(\'aovivo\');')])
open(R+'testes/test_design.py','a',encoding='utf-8').write('''

LEITURA = """tema => { aplicarTema(tema); const erros = [], p = {id: 'x', etapa: 'pronto', busca: 'Ana', pergunta: 'Status?', criado: '2026-12-22T12:40:00', processos: ['0000001-52.2024.5.06.0001'], ressalva_busca: '',
    candidatos: [['0000009-29.2024.5.06.0001', 'Arquivado'], ['0000001-52.2024.5.06.0001', ''], ['0000003-33.2024.4.05.0001', '']].map(([processo, situacao]) => ({processo, situacao, cliente: 'Ana', parte_contraria: 'Empresa', encontrado_em: []})),
    resposta: {resposta: 'Está com o juiz.', fontes: [], pdfs: [], secoes: [{titulo: 'Decisões', itens: [{rotulo: 'Sentença', texto: 'Não saiu.', fonte: 'Ata'}]}],
      linhas: [{processo: '0000001-52.2024.5.06.0001', empresa: 'Empresa', audiencia: 'conv', pericia: ['med'], momento: 'antes', recuperacao: 'nao',
        historico: [['2025-08-12', 'prot'], ['2025-10-07', 'audm'], ['2026-02-10', 'perm'], ['2026-09-15', 'instm'], ['2026-11-24', 'concl']].map(([data, situacao]) => ({data, situacao}))}]}};
  ir('consultar'); const el = cartaoPedido(p, false); document.querySelector('.tela').append(el);
  const r = n => n.getBoundingClientRect(), quer = (ok, t) => ok || erros.push(t), perto = (a, b) => Math.abs(a - b) < .6;
  const li = [...el.querySelectorAll('.lt li')]; quer(li.length === 10, 'etapas ' + li.length);
  li.forEach((x, i) => { const c = r(x), o = r(x.querySelector('i')), risco = getComputedStyle(x, '::before'); quer(perto(o.width, 14) && perto(o.height, 14) && parseFloat(getComputedStyle(x.querySelector('i')).borderRadius) === 7, 'ponto ' + i);
    quer(perto(o.left + 7, c.left + c.width / 2), 'ponto fora do meio ' + i); quer(perto(o.top, r(li[0].querySelector('i')).top), 'ponto fora da linha ' + i);
    if (i) quer(perto(parseFloat(risco.top) + 1, o.top - c.top + 7) && perto(parseFloat(risco.left), -c.width / 2) && perto(parseFloat(risco.width), c.width), 'traço não liga os centros ' + i);
    quer(x.scrollWidth <= Math.ceil(c.width), 'texto vaza ' + x.textContent); });
  quer(el.querySelectorAll('.lt .atual').length === 1, 'etapa atual');
  const s = [...el.querySelectorAll('.selo')]; quer(s.map(x => x.textContent).join() === 'Em andamento,A conferir,Arquivado', 'selos: ' + s.map(x => x.textContent));
  s.forEach(x => { const e = getComputedStyle(x), b = getComputedStyle(x, '::before'), h = r(x).height; quer(parseFloat(e.borderRadius) === h / 2, 'raio do selo'); quer(perto(parseFloat(e.paddingLeft) + 1, (h - parseFloat(b.height)) / 2), 'ponto do selo'); });
  quer(el.scrollWidth <= el.clientWidth, 'cartão vaza'); el.remove(); return erros; }"""


@pytest.mark.parametrize("tema", ["", "editorial-claro", "editorial-escuro", "jg-claro", "jg-escuro"])
def test_leitura_do_processo(tela, tema):
    """Linha do tempo, selos e detalhes medidos. Status vazio é "A conferir", nunca "Em andamento", e arquivado fica por último."""
    m = tela.evaluate(LEITURA, tema)
    assert not m, "\\n".join(m)
''')
