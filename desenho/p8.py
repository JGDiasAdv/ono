"""1.1.0, parte de fora: a leitura do processo, igual às prévias da linha do tempo da Liz."""
B = '/tmp/ono/interface_107/'


def sub(f, pares):
    s = open(f, encoding='utf-8').read()
    for a, b in pares:
        assert s.count(a) == 1, (f, s.count(a), a[:100])
        s = s.replace(a, b)
    open(f, 'w', encoding='utf-8').write(s)


# Ampliar vai para a barra da própria janelinha
sub(B + 'index.html', [
    ('<button class="pl" id="trib-b" type="button" aria-pressed="false" aria-controls="trib-q" hidden>Ampliar</button>', ''),
    ('<span id="av-site"></span>', '<span id="av-site"></span><button class="lk" id="trib-b" type="button" aria-pressed="false" aria-controls="trib-q" hidden>ampliar</button>'),
])
sub(B + 'ono.js', [
    ("grande ? 'Reduzir' : 'Ampliar'", "grande ? 'reduzir' : 'ampliar'"),
    ("  $$('article').forEach(a => { if (a.dataset.id && detalhes.has(a.dataset.id)) { const d = a.querySelector('details'); if (d) d.open = true; } });\n", ''),
    ("  const detalhes = new Set($$('article details[open]').map(d => d.parentElement.dataset.id));\n", ''),
    ("map((p, i) => comId(cartaoPedido(p, i > 2), p.id))", "map((p, i) => cartao('r', p, i > 0))"),
    ("map(p => comId(cartaoPedido(p, true), p.id))", "map(p => cartao('h', p, true))"),
])

g = open(B + 'ono.js', encoding='utf-8').read()
i = g.index('function cartaoPedido(p, fechado) {')
j = g.index("const EST = {fila:")
g = g[:i] + r'''/* O que a pessoa abriu, fechou ou escreveu dentro de um cartão fica guardado enquanto o programa está aberto. */
const dobras = new Map(), escritos = new Map(), feitos = new Map();
const dobra = (k, aberta, titulo, ...dentro) => h('details', {open: dobras.has(k) ? dobras.get(k) : aberta, ontoggle: ev => dobras.set(k, ev.currentTarget.open)}, h('summary', {}, titulo), ...dentro);
const alerta = t => h('div', {class: 'al'}, h('span', {'aria-hidden': 'true'}, '!'), h('span', {}, t));
/* Cartão que não mudou é reaproveitado: não pisca, e quem está escrevendo nele não perde o lugar. */
function cartao(lista, p, fechado) {
  const naVez = E.agora.navegador === p.id || E.agora.claude === p.id, k = lista + p.id, marca = JSON.stringify([p, fechado, abertos.has(p.id), naVez]);
  if (!feitos.has(k) || feitos.get(k).marca !== marca) feitos.set(k, {marca, no: comId(cartaoPedido(p, fechado), p.id)});
  return feitos.get(k).no;
}

/* ---- processos do cliente: selo, etapa e linha do tempo */
const RAMO = {5: 'Trabalhista', 4: 'Federal', 8: 'Estadual'}, nomeSimples = t => (t || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().trim();
function seloDoCadastro(s) {   // status vazio nunca aparece como "Em andamento"
  s = nomeSimples(s);
  return !s ? 'A conferir' : /suspens|sobrest|provis/.test(s) ? 'Parado' : /arquiv|encerr|extint|baixad/.test(s) ? 'Arquivado' : /ativ|andamento|recurs|conhecimento|execu/.test(s) ? 'Em andamento' : 'A conferir';
}
const TIPO = {'Em andamento': 'vai', 'Parado': 'para', 'Arquivado': 'fim', 'A conferir': 'ver'};
const selo = t => h('span', {class: 'selo', 'data-s': TIPO[t]}, t);
const praLinha = (p, l) => { const c = (p.candidatos || []).find(c => c.processo === l.processo) || {}, q = p.resposta.consultas && p.resposta.consultas[l.processo];
  return {n: c.cliente || 'cliente', p: l.processo, e: l.empresa || c.parte_contraria || 'a empresa', aud: l.audiencia, per: l.pericia, pm: l.momento, rj: l.recuperacao, susp: l.suspenso,
    c: (q && q.em || p.resposta.consultadoEm || p.criado).slice(0, 16), h: l.historico.map(e => e.marcada ? [e.data, e.situacao, e.marcada] : [e.data, e.situacao])}; };
const linhaDoTempo = v => h('ol', {class: 'lt', 'aria-label': 'Linha do tempo do processo'}, v.pontos.map(o => h('li', {class: o.tipo, title: o.dica, ...(o.tipo === 'atual' ? {'aria-current': 'step'} : {})}, h('i', {}), h('b', {}, o.nome), o.data && h('span', {}, o.data))));
function processos(p) {
  const r = p.resposta, c0 = (p.candidatos || []).find(c => c.processo === p.processos[0]), dono = c0 && nomeSimples(c0.cliente);
  const outros = dono ? p.candidatos.filter(c => !p.processos.includes(c.processo) && nomeSimples(c.cliente) === dono) : [];
  const itens = [...p.processos.map(n => ({processo: n, ...(p.candidatos || []).find(c => c.processo === n)})), ...outros].map(c => {
    const l = (r.linhas || []).find(l => l.processo === c.processo), x = l && praLinha(p, l), v = x && Linha.vista(x), q = (r.consultas || {})[c.processo], lido = p.processos.includes(c.processo) && !(q && q.falhou);
    return {c, l, x, v, lido, falhou: q && q.falhou, selo: v ? v.selo : seloDoCadastro(c.situacao)};
  }).sort((a, b) => (b.lido - a.lido) || (a.selo === 'Arquivado') - (b.selo === 'Arquivado'));
  return h('div', {class: 'prs'}, h('div', {class: 'rot'}, itens.length === 1 ? '1 processo' : itens.length + ' processos'), itens.map(i => processo(p, i)));
}
function processo(p, {c, l, x, v, lido, falhou, selo: s}) {
  const contra = x ? x.e : c.parte_contraria, ramo = RAMO[(c.processo.match(/^\d{7}-\d\d\.\d{4}\.(\d)/) || [])[1]] || '';
  const el = h('section', {class: 'pr' + (lido ? '' : ' fora')}, h('div', {class: 'pr-t'}, selo(s), h('strong', {}, v ? v.situacao : s === 'Arquivado' ? 'Arquivado' : lido ? 'Consultado agora' : 'Não consultado'), h('span', {class: 'num'}, c.processo)),
    h('div', {class: 'c'}, [ramo, contra && 'x ' + contra].filter(Boolean).join(' · ')));
  if (!v) { const f = falhou || (lido ? '' : c.situacao && 'No cadastro: ' + c.situacao); if (f) el.append(h('p', {class: 'c pq'}, f)); return el; }
  const fato = (t, d) => d && h('div', {}, h('span', {}, t), h('strong', {}, d));
  el.append(linhaDoTempo(v), h('p', {class: 'diz'}, v.texto), h('div', {class: 'fatos'}, fato('Quem precisa agir agora', v.quem), fato('Próximo passo esperado', v.proximo), fato('Data marcada', v.marcada)),
    h('p', {class: 'c pq'}, [v.ha, v.dep, 'conferido ' + quando(x.c) + ' no ONO'].filter(Boolean).join(' · ')), ...Linha.avisos(x).map(alerta));
  const sel = h('select', {class: 'pl', 'aria-label': 'Situação do processo'}, [...new Set(Linha.SITUACOES.map(s => s[2]))].map(g => h('optgroup', {label: g}, Linha.SITUACOES.filter(s => s[2] === g).map(([k, t]) => h('option', {value: k, ...(k === l.historico.at(-1).situacao ? {selected: true} : {})}, t)))));
  el.append(l.confirmada ? h('p', {class: 'c pq'}, 'Etapa confirmada por uma pessoa ' + quando(l.confirmada)) :
    dobra(p.id + 'cor' + c.processo, false, 'Etapa lida pelo Claude nos autos. Confirmar ou corrigir', h('div', {class: 'linha-b'}, sel, h('button', {class: 'pl on', type: 'button', onclick: ev => fazer(ev.currentTarget, 'linha', {id: p.id, processo: c.processo, situacao: sel.value})}, 'Confirmar etapa'), h('span', {class: 'erro', role: 'alert'}))));
  return el;
}

/* ---- mensagem pronta para o cliente, com os textos do escritório */
function mensagem(p) {
  const xs = p.resposta.linhas.map(l => praLinha(p, l)), k = p.id + 'msg', guardado = escritos.get(k) || {perg: 'fase', qual: 0};
  const caixa = h('textarea', {rows: 8, 'aria-label': 'Mensagem para o cliente', oninput: () => { guardado.texto = caixa.value; escritos.set(k, guardado); }});
  const botoes = Linha.PERGUNTAS.map(([q, t]) => h('button', {class: 'pl', type: 'button', 'data-q': q, onclick: () => { guardado.perg = q; delete guardado.texto; pintar(); }}, t));
  const qual = xs.length > 1 && h('select', {class: 'pl', 'aria-label': 'Processo da mensagem', onchange: () => { guardado.qual = +qual.value; delete guardado.texto; pintar(); }}, xs.map((x, i) => h('option', {value: i, ...(i === guardado.qual ? {selected: true} : {})}, 'x ' + x.e)));
  function pintar() {
    escritos.set(k, guardado); caixa.value = guardado.texto || Linha.mensagem(xs[guardado.qual], xs, guardado.perg);
    botoes.forEach(b => { b.classList.toggle('on', b.dataset.q === guardado.perg); b.setAttribute('aria-pressed', b.dataset.q === guardado.perg); });
  }
  pintar();
  return dobra(k, false, 'Mensagem pronta para o cliente', h('div', {class: 'linha-b'}, qual, botoes), caixa,
    h('div', {class: 'linha-b'}, copiar('Copiar mensagem', () => caixa.value, 'on'), h('span', {class: 'c pq'}, 'Confira CPF ou telefone antes de enviar. O ONO não envia nada.')));
}
function copiar(t, oque, cl) { return h('button', {class: 'pl ' + (cl || ''), type: 'button', onclick: ev => { const b = ev.currentTarget; navigator.clipboard.writeText(oque()).then(() => { b.textContent = 'Copiado'; setTimeout(() => { b.textContent = t; }, 1500); }); }}, t); }

/* ---- a resposta: primeiro o que foi perguntado, depois os detalhes, um assunto por vez */
function resposta(p) {
  const r = p.resposta, blocos = r.secoes || [], el = [];
  const dir = texto(r.resposta); if (blocos.length) dir.classList.add('direta');
  el.push(dir, ...[r.revisar_advogado && 'Envolve decisão, valor ou prazo. Um advogado deve conferir antes de usar.', p.ressalva_busca, r.ressalva].filter(Boolean).map(alerta));
  if (p.processos.length) el.push(processos(p));
  blocos.forEach((s, n) => el.push(dobra(p.id + 's' + n, true, s.titulo, h('dl', {class: 'dl'}, s.itens.map(i => h('div', {}, h('dt', {}, i.rotulo), h('dd', {}, emLinha(i.texto), i.fonte && h('small', {}, i.fonte))))))));
  if ((r.linhas || []).length) el.push(mensagem(p));
  if (r.fontes.length) el.push(dobra(p.id + 'f', false, `De onde veio (${r.fontes.length})`,
    h('ol', {class: 'fontes'}, r.fontes.map(f => h('li', {}, [f.documento, f.id && 'Id ' + f.id, f.data, f.folha && 'folha ' + f.folha].filter(Boolean).join(', '))))));
  return el;
}
const emTexto = r => [r.resposta, ...(r.secoes || []).map(s => s.titulo.toUpperCase() + '\n' + s.itens.map(i => `${i.rotulo}: ${i.texto}`).join('\n'))].join('\n\n');

function cartaoPedido(p, fechado) {
  const r = p.resposta, cli = (p.candidatos || []).find(c => c.processo === p.processos[0]);
  const titulo = cli && cli.cliente || p.busca, el = h('article', {class: 'cd ped'}), pronto = p.etapa === 'pronto' && r, recolhido = pronto && fechado && !abertos.has(p.id);
  const l1 = pronto && (r.linhas || []).length === 1 && Linha.vista(praLinha(p, r.linhas[0]));
  el.append(h('div', {class: 'cab'}, h('h2', {}, titulo), recolhido && l1 && selo(l1.selo), h('span', {class: 'quando'}, (p.etapa === 'pronto' ? '' : ETAPA[p.etapa] + ', ') + quando(p.criado))),
    h('p', {class: 'c perg'}, p.pergunta));
  const acoes = h('div', {class: 'linha-b'});
  if (ATIVOS.includes(p.etapa)) {
    const naVez = E.agora.navegador === p.id || E.agora.claude === p.id;
    el.append(andando(naVez ? p.andamento || ETAPA[p.etapa] : 'Na fila'));
    acoes.append(botao('Cancelar', 'cancelar', {id: p.id}));
  } else if (p.etapa === 'escolher') {
    if (p.ressalva_busca) el.append(alerta(p.ressalva_busca));
    const nomes = new Set(p.candidatos.map(c => nomeSimples(c.cliente))), ordem = [...p.candidatos].sort((a, b) => (seloDoCadastro(a.situacao) === 'Arquivado') - (seloDoCadastro(b.situacao) === 'Arquivado'));
    if (nomes.size > 1) el.append(alerta(`Há ${nomes.size} nomes diferentes nesta busca. Confirme CPF ou telefone antes de escolher.`));
    el.append(h('div', {class: 'prs'}, h('div', {class: 'rot'}, ordem.length === 1 ? '1 processo' : ordem.length + ' processos'), ordem.map(c => h('section', {class: 'pr'},
      h('div', {class: 'pr-t'}, selo(seloDoCadastro(c.situacao)), h('strong', {}, c.cliente || 'Cliente sem nome no cadastro'), h('span', {class: 'num'}, c.processo)),
      h('div', {class: 'dupla'}, h('span', {class: 'c'}, [c.parte_contraria && 'x ' + c.parte_contraria, c.tribunal, c.situacao, c.encontrado_em.length && 'no ' + c.encontrado_em.map(x => x[0].toUpperCase() + x.slice(1)).join(' e no ')].filter(Boolean).join(' · ')),
        botao('Usar este', 'escolher', {id: p.id, processo: c.processo}))))));
    const vivos = ordem.filter(c => seloDoCadastro(c.situacao) !== 'Arquivado').length;
    if (nomes.size === 1 && vivos > 1) acoes.append(botao(vivos > 5 ? 'Consultar os 5 primeiros' : `Consultar todos os ${vivos}`, 'escolher', {id: p.id, processo: 'todos'}, 'on'));
    acoes.append(botao('Nenhum destes', 'cancelar', {id: p.id}));
  } else if (pronto) {
    if (recolhido) {
      acoes.append(h('button', {class: 'pl', onclick: () => { abertos.add(p.id); desenhar(true); }}, 'Ver resposta'));
    } else {
      el.append(...resposta(p));
      (r.pdfs || []).forEach((f, i) => acoes.append(botao(r.pdfs.length > 1 ? `Abrir PDF ${i + 1}` : 'Abrir PDF', 'abrir', {arquivo: f})));
      acoes.append(copiar('Copiar resposta', () => emTexto(r)),
        h('button', {class: 'pl', onclick: () => { $('#busca').value = p.processos.join(' '); $('#pergunta').value = ''; ir('consultar'); $('#pergunta').focus(); }}, 'Perguntar mais'),
        fechado && h('button', {class: 'pl', onclick: () => { abertos.delete(p.id); desenhar(true); }}, 'Recolher') || '');
    }
  } else if (['falhou', 'cancelado'].includes(p.etapa)) {
    el.append(alerta(p.motivo));
    if (p.etapa === 'falhou' && ['config', 'claude'].includes(p.acao)) acoes.append(h('button', {class: 'pl on', onclick: () => ir('config')}, 'Abrir Configurações'));
    if (p.etapa === 'falhou' && p.acao === 'acessos') acoes.append(h('button', {class: 'pl on', onclick: () => ir('acessos')}, 'Abrir Acessos'));
    acoes.append(botao('Tentar de novo', 'repetir', {id: p.id}));
    if (p.etapa === 'falhou' && !p.dispensado && aba === 'precisa') acoes.append(botao('Dispensar', 'dispensar', {id: p.id}));
  }
  acoes.append(h('span', {class: 'erro', role: 'alert'}));
  el.append(acoes);
  return el;
}

''' + g[j:]
open(B + 'ono.js', 'w', encoding='utf-8').write(g)

c = open(B + 'ono.css', encoding='utf-8').read()
i = c.index('.resp{margin-top')
j = c.index('.resp .tab{', i)
c = c[:i] + '''.resp{margin-top:calc(1.5*var(--e));font-size:14px;line-height:22px;max-width:72ch}
.resp p{margin:0 0 var(--e)}.resp h3{font-size:14px;line-height:22px;margin:calc(2*var(--e)) 0 calc(.5*var(--e));padding-top:calc(1.5*var(--e));border-top:1px solid var(--fio)}.resp h3:first-child{border:0;margin-top:0;padding-top:0}
.resp ul,.resp ol{margin:0 0 var(--e);padding-left:1.3em}.resp li{margin:0 0 calc(.5*var(--e))}.resp li::marker{color:var(--cinza)}
''' + c[j:]
a = '/* a página do tribunal dentro do ONO'
a = '/* cards enxutos:'
assert c.count(a) == 1
c = c.replace(a, '''/* Leitura do processo: resposta direta, processos com selo e linha do tempo, e os detalhes em blocos (prévias da Liz, 22/12/2026) */
.ped{padding:calc(2*var(--e))}.ped h2{font-size:16px;line-height:24px}[data-tema] .ped h2{font-size:18px}.perg{margin:0}
.resp.direta{font-size:15px;line-height:24px;font-weight:500;margin-top:calc(2*var(--e))}.resp.direta p{margin-bottom:0}
.al{display:grid;grid-template-columns:18px minmax(0,1fr);gap:var(--e);margin-top:var(--e);font-size:12px;line-height:18px;font-weight:500}.al>:first-child{width:18px;height:18px;border-radius:9px;border:1.5px solid currentColor;display:grid;place-items:center;font:700 11px/1 Inter,"Segoe UI",sans-serif}
.prs{margin-top:calc(2*var(--e));padding:calc(1.5*var(--e)) calc(2*var(--e)) 0;border:1px solid color-mix(in srgb,var(--texto) 14%,transparent);border-radius:calc(var(--rc) - var(--e))}
.prs>.rot{margin:0 0 var(--e);font-size:11px;line-height:16px;letter-spacing:.14em;text-transform:uppercase}
.pr{padding:0 0 calc(2*var(--e))}.pr+.pr{padding-top:calc(2*var(--e));border-top:1px solid var(--fio)}.pr p{margin:var(--e) 0 0}
.pr-t{display:flex;align-items:center;gap:var(--e);flex-wrap:wrap;margin-bottom:calc(.5*var(--e))}.pr-t strong{font:600 14px/22px Inter,"Segoe UI",sans-serif}.pr-t .num{margin-left:auto;font-size:12px;color:var(--cinza)}.pr.fora .pr-t strong{font-weight:400;color:var(--cinza)}
.pr .dupla{align-items:center;gap:calc(2*var(--e))}.pr .dupla .pl{flex:none}
/* selo: o texto acompanha sempre o ponto. Altura 22, raio 11; o ponto de 6 fica a 8 da ponta, como em cima e embaixo */
.selo{--s:var(--texto);display:inline-flex;align-items:center;gap:6px;height:22px;border-radius:11px;padding:0 calc(8px + 11px*var(--corte) - 1px) 0 7px;border:1px solid color-mix(in srgb,var(--texto) 26%,transparent);background:color-mix(in srgb,var(--texto) 9%,transparent);font-size:11.5px;font-weight:600;line-height:1;white-space:nowrap;flex:none}
.selo::before{content:"";width:6px;height:6px;border-radius:3px;background:var(--s)}
.selo[data-s=ver]{border-style:dashed}.selo[data-s=ver]::before{background:none;box-shadow:0 0 0 1.5px var(--s)}.selo[data-s=fim]{--s:var(--cinza);color:var(--cinza);background:none;border-color:color-mix(in srgb,var(--texto) 14%,transparent)}.selo[data-s=para]::before{border-radius:0;width:2px;box-shadow:4px 0 0 var(--s);margin-right:4px}
/* linha do tempo: ponto de 14 no meio de cada etapa, o traço de 2 liga um centro ao outro */
.lt{--fundo-l:color-mix(in srgb,var(--texto) 4.5%,var(--fundo));--feito:color-mix(in srgb,var(--texto) 55%,var(--fundo));list-style:none;margin:calc(2*var(--e)) 0 0;padding:6px 0 0;display:grid;grid-auto-flow:column;grid-auto-columns:minmax(70px,1fr);overflow-x:auto;scrollbar-width:thin}
.lt li{position:relative;text-align:center;padding:0 3px;font-size:11px;line-height:14px;color:var(--cinza)}.lt li+li::before{content:"";position:absolute;top:6px;left:-50%;width:100%;height:2px;background:color-mix(in srgb,var(--texto) 16%,var(--fundo))}
.lt :is(.feita,.pulada,.atual)::before{background:var(--feito)!important}.lt .atual::before{background:linear-gradient(90deg,var(--feito),var(--texto))!important}
.lt i{position:relative;z-index:1;display:block;width:14px;height:14px;border-radius:7px;margin:0 auto 8px;background:var(--fundo-l);border:1px solid color-mix(in srgb,var(--texto) 34%,var(--fundo))}
.lt :is(.pulada,.talvez) i{border-style:dashed}.lt .feita i{background:var(--feito);border-color:var(--feito)}.lt .voltou i{border-color:var(--texto)}.lt .atual i{background:var(--texto);border-color:var(--texto);box-shadow:0 0 0 5px color-mix(in srgb,var(--texto) 16%,transparent)}
.lt b{display:block;font-weight:500;font-size:11.5px;line-height:15px}.lt span{display:block;margin-top:2px;font-variant-numeric:tabular-nums}.lt .feita b{color:color-mix(in srgb,var(--texto) 80%,var(--fundo))}.lt .atual{color:var(--texto)}.lt .atual b{font-weight:700}
.pr .diz{font-size:14px;line-height:22px;margin-top:calc(1.5*var(--e))}
.fatos{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:var(--e) calc(2*var(--e));margin-top:var(--e);padding-top:var(--e);border-top:1px solid var(--fio)}.fatos span{display:block;font-size:12px;line-height:18px;color:var(--cinza)}.fatos strong{font-weight:600;font-size:13px;line-height:20px}
.pr details{margin-top:var(--e);padding:0;border:0}.pr summary{color:var(--cinza)}
/* detalhes: um assunto por bloco, o nome do dado à esquerda e o que ele diz à direita */
.ped>details>summary{font-weight:600;font-size:13px;line-height:20px;color:var(--texto)}.dl{margin:calc(.5*var(--e)) 0 0}
.dl>div{display:grid;grid-template-columns:minmax(96px,160px) minmax(0,1fr);gap:calc(2*var(--e));padding:var(--e) 0;border-top:1px solid color-mix(in srgb,var(--texto) 7%,transparent)}.dl>div:first-child{border-top:0}
.dl dt{font-size:12px;line-height:20px;color:var(--cinza)}.dl dd{margin:0;font-size:13px;line-height:20px;max-width:68ch}.dl small{display:block;font-size:11px;line-height:16px;color:var(--cinza);margin-top:2px}
.ped textarea{margin-top:var(--e);line-height:20px;height:264px;font-size:13px}
@media(max-width:560px){.dl>div{grid-template-columns:minmax(0,1fr);gap:0}.lt{grid-auto-flow:row;padding:0 0 0 6px}.lt li{display:grid;grid-template-columns:14px minmax(0,1fr) auto;gap:var(--e);text-align:left;padding:0 0 var(--e)}.lt i{margin:0}.lt li+li::before{left:9px;top:-50%;width:2px;height:100%}.lt span{margin:0}}
.av-bar .lk{margin-left:auto;font-size:11px;padding:0}

''' + a)
c = c.replace('.av .cab .pl{margin-left:auto}', '')
open(B + 'ono.css', 'w', encoding='utf-8').write(c)

m = open('/tmp/ono/n/montar.py', encoding='utf-8').read()
a = "  el.replaceChildren(...(nos.length ? nos : vazio ? [h('div', {class: 'vazio'}, vazio)] : []));"
assert m.count(a) == 1
m = m.replace(a, "  if (nos.length && nos.length === el.children.length && nos.every((n, i) => n === el.children[i])) return;   // nada mudou: não mexe\n" + a)
for x in ["r(\"h('div', {class: 'anda'}, naVez ? p.andamento || ETAPA[p.etapa] : 'Na fila')\""]:
    m = '\n'.join(l for l in m.split('\n') if not l.startswith(x))
open('/tmp/ono/n/montar.py', 'w', encoding='utf-8').write(m)
