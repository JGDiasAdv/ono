"""1.7.0: aba Tribunais e pedidos que esperam o tribunal voltar (interface)."""
exec(open('/tmp/ono/n/p20.py').read().split("R, B =")[0])
B = '/tmp/ono/interface_107/'
sub(B + 'index.html', [
('''    <button class="pl" role="tab" data-aba="historico">''', '''    <button class="pl" role="tab" data-aba="tribunais">Tribunais<b id="n-tribunais" hidden></b></button>
    <button class="pl" role="tab" data-aba="historico">'''),
('''  <section data-tela="historico" hidden>''', '''  <section data-tela="tribunais" hidden><div class="lista">
    <div class="cd"><div class="cab meio"><h2>Tribunais</h2><button class="pl ponta" type="button" data-acao="tribunais" id="b-tribunais">Conferir agora</button></div>
      <p class="c pq" id="tr-t" role="status"></p><span class="erro" role="alert"></span></div>
    <div class="lista" id="l-tribunais"></div>
  </div></section>

  <section data-tela="historico" hidden>'''),
])
sub(B + 'ono.js', [
("'Buscar pauta': 'pauta',", "'Buscar pauta': 'pauta', 'Conferir agora': 'girar', 'Tentar mesmo assim': 'girar',"),
('''    el.append(andando(naVez ? p.andamento || ETAPA[p.etapa] : 'Na fila'));
''', '''    if (p.espera) {
      el.append(alerta(`${p.espera.texto}. O ONO não vai procurar agora: ele busca sozinho quando o tribunal voltar, com o programa aberto.`));
      acoes.append(botao('Tentar mesmo assim', 'assim-mesmo', {id: p.id}));
    } else el.append(andando(naVez ? p.andamento || ETAPA[p.etapa] : 'Na fila'));
'''),
("h('span', {class: 'quando'}, (p.etapa === 'pronto' ? '' : ETAPA[p.etapa] + ', ')", "h('span', {class: 'quando'}, (p.etapa === 'pronto' ? '' : (p.espera ? 'Esperando o tribunal' : ETAPA[p.etapa]) + ', ')"),
('''  const viva = ['fila', 'rodando'].includes(r.estado);
  return h('article''', '''  const viva = ['fila', 'rodando'].includes(r.estado), espera = r.estado === 'espera';
  return h('article'''),
("viva && botao('Cancelar', 'rotina-cancelar', {id: r.id}), h('span'", "(viva || espera) && botao('Cancelar', 'rotina-cancelar', {id: r.id}), h('span'"),
("E.rotinas.find(r => r.nome === 'pauta'), viva", "E.rotinas.find(r => r.nome === 'pauta' && r.estado !== 'espera') || E.rotinas.find(r => r.nome === 'pauta'), viva"),
("ped = E.pedidos.filter(p => ATIVOS.includes(p.etapa));", "ped = E.pedidos.filter(p => ATIVOS.includes(p.etapa) && !p.espera);"),
("E.claude, E.astrea, E.config,", "E.claude, E.astrea, E.config, E.tribunais,"),
('''  if (aba === 'historico') {''', '''  tribunais();
  if (aba === 'historico') {'''),
('''/* ---------------------------------------------------------------- telas */
''', '''/* ---------------------------------------------------------------- tribunais em manutenção ou fora do ar */
const GRUPOS = [['manutencao', 'Em manutenção', 'O próprio site avisa que está em manutenção.'], ['fora', 'Fora do ar', 'O site não respondeu ou respondeu com erro.'],
  ['recusa', 'Não deixam conferir', 'O site recusou a visita do ONO. Isso não quer dizer que ele esteja parado: o ONO tenta a pesquisa normalmente.']];
function tribunais() {
  const t = E.tribunais, caidos = t.lista.filter(x => ['manutencao', 'fora'].includes(x.estado)), b = $('#n-tribunais'), n = String(caidos.length || '');
  if (b.textContent !== n) { b.hidden = !n; b.textContent = n; if (typeof capsula === 'function') capsula(false); }
  if (aba !== 'tribunais') return;
  $('#tr-t').textContent = t.sem_internet ? 'Este computador está sem internet, ou a rede está bloqueando os tribunais.' : t.conferindo ? 'Conferindo os tribunais' + (t.em ? '. O que está abaixo é da última conferência.' : '.')
    : t.em ? `Conferidos ${quando(t.em)}. O ONO confere ao abrir, antes de cada pesquisa e, nos que caíram, a cada 5 minutos.` : 'Ainda não conferidos.';
  $('#b-tribunais').disabled = t.conferindo;
  const esperam = x => E.pedidos.filter(p => p.espera && p.espera.sites.includes(x.id)).length;
  const cartoes = GRUPOS.map(([k, titulo, explica]) => {
    const l = t.lista.filter(x => x.estado === k || (k === 'recusa' && x.estado === 'sem-conferir'));
    return l.length && comId(h('div', {class: 'cd'}, h('div', {class: 'cab'}, h('h2', {}, titulo), h('span', {class: 'c'}, String(l.length))), h('p', {class: 'c pq'}, explica),
      k === 'recusa' ? h('div', {class: 'trs'}, l.map(x => h('span', {class: 'tr', title: x.diz}, x.nome)))
        : h('div', {class: 'trl'}, l.map(x => h('section', {class: 'pr'}, h('div', {class: 'pr-t'}, h('strong', {}, x.nome), h('span', {class: 'num'}, 'desde ' + quando(x.desde))),
          x.diz && h('div', {class: 'c'}, x.diz), esperam(x) > 0 && h('div', {class: 'c'}, esperam(x) === 1 ? '1 pesquisa esperando' : esperam(x) + ' pesquisas esperando'))))), 'g-' + k);
  }).filter(Boolean);
  const bons = t.lista.filter(x => x.estado === 'ok');
  if (t.em && !caidos.length && !t.sem_internet) cartoes.unshift(comId(h('div', {class: 'cd'}, h('strong', {}, 'Nenhum tribunal em manutenção ou fora do ar')), 'g-nada'));
  if (bons.length) cartoes.push(comId(h('div', {class: 'cd'}, h('div', {class: 'cab'}, h('h2', {}, 'Funcionando'), h('span', {class: 'c'}, String(bons.length))), h('div', {class: 'trs'}, bons.map(x => h('span', {class: 'tr'}, x.nome)))), 'g-ok'));
  trocar('#l-tribunais', cartoes, 'A lista aparece aqui depois da primeira conferência.');
}

/* ---------------------------------------------------------------- telas */
'''),
])
s = open(B + 'ono.css', encoding='utf-8').read(); a = '/* Ao vivo: o ONO olha'; assert s.count(a) == 1
s = s.replace(a, '''/* tribunais: cada nome é uma cápsula de 24; raio 12, e a curva devolve 12 x 0,2146 ao lado do texto */
.trs{display:flex;flex-wrap:wrap;gap:6px}.tr{box-sizing:border-box;height:24px;border-radius:12px;line-height:22px;padding:0 calc(8px + 12px*var(--corte) - 1px);border:1px solid color-mix(in srgb,var(--texto) 16%,transparent);font-size:12px;white-space:nowrap}
.trl{display:grid;gap:var(--e)}

''' + a); open(B + 'ono.css', 'w', encoding='utf-8').write(s)
