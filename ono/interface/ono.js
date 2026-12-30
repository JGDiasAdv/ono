'use strict';
const CHAVE = document.querySelector('meta[name=ono-chave]').content;
const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const ATIVOS = ['localizar', 'baixar', 'responder'];
const ETAPA = {localizar: 'Procurando o processo', baixar: 'Baixando o processo', responder: 'Preparando a resposta',
  escolher: 'Escolha o processo', pronto: 'Pronto', falhou: 'Não terminou', cancelado: 'Cancelado'};
const NOME = {PDPJ: 'PJe, todos', PROJUDI: 'Projudi'};
for (let n = 1; n < 25; n++) NOME['TRT' + n] = 'TRT-' + n;
let E = null, aba = '', formsCheios = false, abertos = new Set();

/* Tudo o que vem de fora entra como texto, nunca como HTML. */
function h(tag, attrs = {}, ...filhos) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v === false || v == null) continue;
    if (k.startsWith('on')) el.addEventListener(k.slice(2), v); else el.setAttribute(k, v === true ? '' : v);
  }
  el.append(...filhos.flat().filter(f => f != null && f !== false));
  return el;
}
async function api(nome, d) {
  let r;
  try {
    r = await fetch('/api/' + nome, d === undefined ? {headers: {'X-ONO-Chave': CHAVE}}
      : {method: 'POST', headers: {'X-ONO-Chave': CHAVE, 'Content-Type': 'application/json'}, body: JSON.stringify(d)});
  } catch { throw new Error('O ONO foi fechado. Feche esta janela e abra o programa de novo.'); }
  const o = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(o.erro || 'Não funcionou. Tente de novo.');
  return o;
}
const quando = t => t ? new Date(t.replace(' ', 'T')).toLocaleString('pt-BR', {day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit'}) : '';

function dizer(perto, texto, bom) {
  const el = perto.closest('.linha-b, form, .cd').querySelector('.erro') || perto.closest('.cd').querySelector('.erro');
  if (el) { el.textContent = texto; el.classList.toggle('bom', !!bom); }
}
async function fazer(botao, nome, d, bom) {
  botao.disabled = true; dizer(botao, '');
  try { const r = await api(nome, d || {}); if (bom) dizer(botao, bom, true); await atualizar(); return r; }
  catch (e) { dizer(botao, e.message); return null; }
  finally { botao.disabled = false; }
}

/* ---------------------------------------------------------------- resposta do Claude */
function emLinha(t) {
  return t.split(/(\*\*[^*]+\*\*)/).map(p => /^\*\*[^*]+\*\*$/.test(p) ? h('strong', {}, p.slice(2, -2)) : p.replace(/`([^`]+)`/g, '$1'));
}
function texto(md) {
  const fora = h('div', {class: 'resp'}), ls = md.split('\n');
  for (let i = 0; i < ls.length; i++) {
    const l = ls[i].trim(); let m;
    if (!l) continue;
    if ((m = l.match(/^#{1,6}\s+(.*)/))) fora.append(h('h3', {}, emLinha(m[1])));
    else if (/^([-*]|\d+[.)])\s+/.test(l)) {
      const ord = /^\d/.test(l), li = h(ord ? 'ol' : 'ul', ord ? {start: parseInt(l, 10)} : {});
      const rx = ord ? /^\d+[.)]\s+/ : /^[-*]\s+/;
      while (i < ls.length && rx.test(ls[i].trim())) li.append(h('li', {}, emLinha(ls[i++].trim().replace(rx, ''))));
      i--; fora.append(li);
    } else if (l.startsWith('|')) {
      const tb = h('table'); let n = 0;
      while (i < ls.length && ls[i].trim().startsWith('|')) {
        const cs = ls[i++].trim().replace(/^\||\|$/g, '').split('|').map(c => c.trim());
        if (cs.every(c => /^:?-+:?$/.test(c))) continue;
        tb.append(h('tr', {}, cs.map(c => h(n ? 'td' : 'th', {}, emLinha(c))))); n++;
      }
      i--; fora.append(h('div', {class: 'tab'}, tb));
    } else fora.append(h('p', {}, emLinha(l)));
  }
  return fora;
}

/* ---------------------------------------------------------------- cartões */
function botao(t, nome, d, cl) { return h('button', {class: 'pl ' + (cl || ''), type: 'button', onclick: ev => fazer(ev.currentTarget, nome, d)}, t); }

/* PDF que a pessoa baixou no site do tribunal */
async function mandarPdf(arquivo) {
  let r;
  try { r = await fetch('/api/pdf', {method: 'POST', headers: {'X-ONO-Chave': CHAVE, 'Content-Type': 'application/pdf'}, body: arquivo}); }
  catch { throw new Error('Não consegui enviar o PDF. Tente de novo.'); }
  const o = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(o.erro || 'Não consegui receber o PDF.');
  return o;
}
function enviarPdf(p) {
  const t = h('span', {}, 'Enviar PDF do processo'), i = h('input', {type: 'file', accept: 'application/pdf,.pdf', onchange: async () => {
    const f = i.files[0]; if (!f) return;
    dizer(b, ''); t.textContent = 'Enviando';
    try { const r = await mandarPdf(f); await api('usar-pdf', {id: p.id, pdf: r.chave}); await atualizar(); }
    catch (e) { dizer(b, e.message); t.textContent = 'Enviar PDF do processo'; }
    i.value = '';
  }}), b = h('label', {class: 'pl', title: 'Baixe o processo inteiro no site do tribunal, pelo seu navegador comum, e envie aqui'}, i, t);
  return b;
}

/* O que a pessoa abriu, fechou ou escreveu dentro de um cartão fica guardado enquanto o programa está aberto. */
const dobras = new Map(), escritos = new Map(), feitos = new Map();
const dobra = (k, aberta, titulo, ...dentro) => h('details', {open: dobras.has(k) ? dobras.get(k) : aberta, ontoggle: ev => dobras.set(k, ev.currentTarget.open)}, h('summary', {}, titulo), ...dentro);
/* A lista do Astrea só existe depois de um login da pessoa. Enquanto falta, o cartão oferece carregar; quando chega, oferece procurar de novo. */
const listaAstrea = p => E.astrea.total ? botao('Procurar também no Astrea', 'repetir', {id: p.id}, 'on')
  : h('button', {class: 'pl', type: 'button', title: 'Abre o Astrea dentro do ONO. Faça o login uma vez e o ONO guarda a lista de processos neste computador', onclick: async ev => { if (await fazer(ev.currentTarget, 'rotina', {nome: 'astrea'})) ir('aovivo'); }}, 'Carregar lista do Astrea');
const alerta = t => h('div', {class: 'al'}, h('span', {'aria-hidden': 'true'}, '!'), h('span', {}, t));
/* Cartão que não mudou é reaproveitado: não pisca, e quem está escrevendo nele não perde o lugar. */
function cartao(lista, p, fechado) {
  const naVez = E.agora.pedidos.includes(p.id), k = lista + p.id, marca = JSON.stringify([p, fechado, abertos.has(p.id), naVez, p.falta_astrea && E.astrea.total, Caras.nova()]);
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
const curta = lt => { lt.querySelectorAll('span').forEach(x => { x.textContent = x.textContent.replace(/(\d\d\/\d\d\/)\d\d(\d\d)/, '$1$2'); }); return lt; };
function processos(p) {   // os consultados primeiro, depois os outros do mesmo cliente, com os arquivados no fim
  const r = p.resposta, c0 = (p.candidatos || []).find(c => c.processo === p.processos[0]), dono = c0 && nomeSimples(c0.cliente);
  const outros = dono ? p.candidatos.filter(c => !p.processos.includes(c.processo) && nomeSimples(c.cliente) === dono) : [];
  return [...p.processos.map(n => ({processo: n, ...(p.candidatos || []).find(c => c.processo === n)})), ...outros].map(c => {
    const l = (r.linhas || []).find(l => l.processo === c.processo), x = l && praLinha(p, l), v = x && Linha.vista(x), q = (r.consultas || {})[c.processo], meu = p.processos.includes(c.processo);
    return {c, l, x, v, meu, falhou: q && q.falhou, contra: x ? x.e : c.parte_contraria, ramo: RAMO[(c.processo.match(/^\d{7}-\d\d\.\d{4}\.(\d)/) || [])[1]] || '', selo: v ? v.selo : seloDoCadastro(c.situacao)};
  }).sort((a, b) => (b.meu - a.meu) || (a.selo === 'Arquivado') - (b.selo === 'Arquivado'));
}
/* um processo consultado: a situação grande, quem age, a linha do tempo, os avisos e os andamentos do tribunal */
function painelProc(p, i, so, avisos) {
  const {c, x, v} = i, fato = (t, d) => d && h('div', {}, h('span', {}, t), h('strong', {}, d)), ha = v && [v.ha.replace('Nesta situação ', ''), v.dep.replace(/\.$/, '')].filter(Boolean).join('. ');
  const corpo = so ? texto(p.resposta.resposta) : h('p', {}, v ? v.texto : i.falhou || ''), avs = [...avisos, ...(v ? Linha.avisos(x) : [])];
  return [h('div', {class: 'ag'}, v && h('div', {}, so && h('strong', {class: 'sit'}, v.situacao), ha && h('span', {class: 'ha'}, ha)), corpo),
    v && h('div', {class: 'fatos'}, fato('Quem precisa agir', v.quem), fato('Próximo passo', v.proximo), fato('Data marcada', v.marcada)),
    v && curta(linhaDoTempo(v)), avs.length && h('div', {class: 'avs'}, avs.map(alerta)), !i.falhou && blocoMov(p, c.processo, x ? x.n : c.cliente, i.contra), v && etapa(p, i, so)].filter(Boolean);
}
function etapa(p, {c, l}, so) {
  if (l.confirmada) return h('p', {class: 'c pq'}, 'Etapa confirmada por uma pessoa ' + quando(l.confirmada));
  const sel = h('select', {class: 'pl', 'aria-label': 'Situação do processo'}, [...new Set(Linha.SITUACOES.map(s => s[2]))].map(g => h('optgroup', {label: g}, Linha.SITUACOES.filter(s => s[2] === g).map(([k, t]) => h('option', {value: k, ...(k === l.historico.at(-1).situacao ? {selected: true} : {})}, t)))));
  return dobra(p.id + 'cor' + c.processo, false, 'Etapa lida pelo Claude. Confirmar ou corrigir', h('div', {class: 'linha-b'}, sel, h('button', {class: 'pl on', type: 'button', onclick: ev => fazer(ev.currentTarget, 'linha', {id: p.id, processo: c.processo, situacao: sel.value})}, 'Confirmar etapa'), h('span', {class: 'erro', role: 'alert'})));
}
/* vários processos consultados: uma linha para cada, que abre no lugar */
function linhaProc(p, i) {
  const {c, v} = i, k = p.id + 'pz' + c.processo, dia = v ? v.marcada || v.ha.replace('Nesta situação ', '') || v.selo : i.falhou ? '' : i.selo;
  const d = h('details', {class: 'pz', 'data-s': TIPO[i.selo], open: dobras.get(k), ontoggle: ev => { if (ev.target !== d) return; dobras.set(k, d.open); encher(); }}, h('summary', {},
    h('span', {class: 'pz-n'}, h('b', {}, v ? v.situacao : i.falhou ? 'Não consegui consultar' : 'Consultado'), h('span', {}, [!v && i.ramo, i.contra && 'x ' + i.contra, c.processo].filter(Boolean).join(' · '))),
    h('span', {class: 'ps', 'aria-hidden': 'true'}, v && v.pontos.map(o => h('i', {class: o.tipo.split(' ')[0]}))),
    h('span', {class: 'pz-d'}, h('b', {}, dia), h('span', {}, v && v.marcada ? 'data marcada' : v && v.ha ? 'nesta etapa' : '')), h('span', {class: 'sv'}, mico('seta'))));
  function encher() { if (d.open && d.children.length < 2) d.append(enfeitar(h('div', {class: 'pz-c'}, ...painelProc(p, i, false, [])))); }
  encher(); return d;
}
/* outro processo do mesmo cliente, que não foi consultado neste pedido */
const processoFora = i => h('section', {class: 'pr fora'}, h('div', {class: 'pr-t'}, selo(i.selo), h('strong', {}, i.selo === 'Arquivado' ? 'Arquivado' : 'Não consultado'), h('span', {class: 'num'}, i.c.processo)),
  h('div', {class: 'c'}, [i.ramo, i.contra && 'x ' + i.contra].filter(Boolean).join(' · ')), i.c.situacao && h('p', {class: 'c pq'}, 'No cadastro: ' + i.c.situacao));

/* ---- mensagem pronta para o cliente, com os textos do escritório */
function mensagem(p) {
  const xs = p.resposta.linhas.map(l => praLinha(p, l)), k = p.id + 'msg', guardado = escritos.get(k) || {perg: 'fase', qual: 0};
  const caixa = h('textarea', {rows: 8, 'aria-label': 'Mensagem para o cliente', oninput: () => { guardado.texto = caixa.value; escritos.set(k, guardado); }});
  caixa.className = 'msg'; caixa.rows = 1;
  const qual = xs.length > 1 && h('select', {class: 'pl', 'aria-label': 'Processo da mensagem', onchange: () => { guardado.qual = +qual.value; delete guardado.texto; pintar(); }}, xs.map((x, i) => h('option', {value: i, ...(i === guardado.qual ? {selected: true} : {})}, 'x ' + x.e)));
  const perg = h('select', {class: 'pl', 'aria-label': 'Pergunta do cliente', onchange: () => { guardado.perg = perg.value; delete guardado.texto; pintar(); }}, Linha.PERGUNTAS.map(([q, t]) => h('option', {value: q, ...(q === guardado.perg ? {selected: true} : {})}, t)));
  function pintar() { escritos.set(k, guardado); caixa.value = guardado.texto || Linha.mensagem(xs[guardado.qual], xs, guardado.perg); }
  pintar();
  const c = copiar('Copiar mensagem', () => caixa.value, 'on'); c.title = 'Confira CPF ou telefone antes de enviar. O ONO não envia nada.';
  return {caixa, escolhas: [qual, perg].filter(Boolean), copiar: c};
}
function copiar(t, oque, cl) { return h('button', {class: 'pl ' + (cl || ''), type: 'button', onclick: ev => { const b = ev.currentTarget; navigator.clipboard.writeText(oque()).then(() => { b.lastChild.textContent = 'Copiado'; setTimeout(() => { b.lastChild.textContent = t; }, 1500); }); }}, t); }

/* ---- a resposta: primeiro a situação, depois os andamentos do tribunal, e o que o Claude leu fica guardado embaixo */
function resposta(p, itens) {
  const r = p.resposta, blocos = r.secoes || [], el = [], meus = itens.filter(i => i.meu), fora = itens.filter(i => !i.meu), so = meus.length === 1;
  const avisos = [r.revisar_advogado && 'Envolve decisão, valor ou prazo. Um advogado deve conferir antes de usar.', p.ressalva_busca, r.ressalva].filter(Boolean);
  if (so) el.push(...painelProc(p, meus[0], true, avisos));
  else { el.push(h('div', {class: 'ag'}, texto(r.resposta)), avisos.length && h('div', {class: 'avs'}, avisos.map(alerta)), meus.length && h('div', {class: 'pzs'}, meus.map(i => linhaProc(p, i)))); }
  if (fora.length) el.push(h('div', {class: 'prs'}, h('div', {class: 'rot'}, fora.length === 1 ? 'Outro processo deste cliente' : `Outros ${fora.length} processos deste cliente`), fora.map(processoFora)));
  if (blocos.length) el.push(dobra(p.id + 's', false, `O que o Claude leu nos autos (${blocos.reduce((a, s) => a + s.itens.length, 0)})`, blocos.map(s => h('div', {class: 'sc'}, h('h4', {}, s.titulo),
    h('dl', {class: 'dl'}, s.itens.map(i => h('div', {}, h('dt', {}, i.rotulo), h('dd', {}, emLinha(i.texto), i.fonte && h('small', {}, i.fonte)))))))));
  if (r.fontes.length) el.push(dobra(p.id + 'f', false, `De onde veio (${r.fontes.length})`,
    h('ol', {class: 'fontes'}, r.fontes.map(f => h('li', {}, [f.documento, f.id && 'Id ' + f.id, f.data, f.folha && 'folha ' + f.folha].filter(Boolean).join(', '))))));
  return el.filter(Boolean);
}
const emTexto = r => [r.resposta, ...(r.secoes || []).map(s => s.titulo.toUpperCase() + '\n' + s.itens.map(i => `${i.rotulo}: ${i.texto}`).join('\n'))].join('\n\n');

/* Escolher vários: o que foi marcado fica guardado enquanto o programa está aberto, mesmo se o cartão for refeito. */
const escolhidos = new Map(), horaDe = t => t.slice(11, 16);
const outrosDoCliente = p => { const seu = c => p.processos.includes(c.processo), donos = new Set((p.candidatos || []).filter(seu).map(c => nomeSimples(c.cliente)).filter(Boolean)); return (p.candidatos || []).filter(c => !seu(c) && donos.has(nomeSimples(c.cliente))); };
function escolha(p, pode) {
  if (!escolhidos.has(p.id)) escolhidos.set(p.id, new Set(pode.filter(c => c.digitado || pode.length === 1).map(c => c.processo)));
  const sim = escolhidos.get(p.id), caixas = new Map(), dito = h('span', {}), nota = h('p', {class: 'c pq'}); let todosB = null, alvo = [], rotulo = '';
  const consultar = h('button', {class: 'pl on', type: 'button', onclick: ev => fazer(ev.currentTarget, 'escolher', {id: p.id, processos: pode.map(c => c.processo).filter(n => sim.has(n))}).then(mostra)}, dito);
  function mostra() {
    caixas.forEach((x, n) => { x.checked = sim.has(n); });
    dito.textContent = !sim.size ? 'Marque os processos' : sim.size === 1 ? 'Consultar 1 processo' : `Consultar ${sim.size} processos`; consultar.disabled = !sim.size;
    nota.hidden = sim.size < 6; nota.textContent = `São ${Math.ceil(sim.size / 5)} pedidos de até 5 processos. O ONO trabalha neles ao mesmo tempo, e cada um traz a sua resposta.`;
    if (todosB) todosB.textContent = alvo.every(c => sim.has(c.processo)) ? 'desmarcar todos' : rotulo;
  }
  const r = {nota, consultar,
    caixa: n => { const x = h('input', {type: 'checkbox', onchange: () => { if (x.checked) sim.add(n); else sim.delete(n); mostra(); }}); caixas.set(n, x); mostra(); return x; },
    todos: (quais, inteiro) => { alvo = quais; rotulo = inteiro ? 'marcar todos' : `marcar os ${quais.length} não arquivados`;
      todosB = h('button', {class: 'lk', type: 'button', onclick: () => { if (alvo.every(c => sim.has(c.processo))) sim.clear(); else alvo.forEach(c => sim.add(c.processo)); mostra(); }}); mostra(); return todosB; }};
  mostra(); return r;
}
function cartaoPedido(p, fechado) {
  const r = p.resposta, cli = (p.candidatos || []).find(c => c.processo === p.processos[0]);
  const titulo = cli && cli.cliente || p.busca, pronto = p.etapa === 'pronto' && r, recolhido = pronto && fechado && !abertos.has(p.id), itens = pronto && !recolhido && processos(p), el = h('article', {class: 'cd ped' + (itens || p.leu && ATIVOS.includes(p.etapa) ? ' novo' : '')});
  const l1 = pronto && (r.linhas || []).length === 1 && Linha.vista(praLinha(p, r.linhas[0]));
  el.append(h('div', {class: 'cab'}, h('h2', {}, titulo), h('span', {class: 'pl mot'}, p.origem === 'liz' ? 'Pedido da Liz' : p.pergunta), p.parte && h('span', {class: 'c pq'}, `parte ${p.parte[0]} de ${p.parte[1]}`), l1 && (recolhido || p.processos.length === 1) && selo(l1.selo), h('span', {class: 'quando'}, (p.etapa === 'pronto' ? '' : (p.espera ? 'Esperando o tribunal' : ETAPA[p.etapa]) + ', ') + quando(p.criado))));
  const acoes = h('div', {class: 'linha-b'});
  if (ATIVOS.includes(p.etapa)) {
    const naVez = E.agora.pedidos.includes(p.id);
    if (p.espera) {
      el.append(alerta(`${p.espera.texto}. O ONO não vai procurar agora: ele busca sozinho quando ${p.espera.sites.length ? 'o tribunal' : 'a internet'} voltar, com o programa aberto.`));
      acoes.append(enviarPdf(p), botao('Tentar mesmo assim', 'assim-mesmo', {id: p.id}));
    } else el.append(andando(naVez ? p.andamento || ETAPA[p.etapa] : 'Na fila'));
    if (p.leu) p.processos.forEach(n => { const c = (p.candidatos || []).find(c => c.processo === n) || {}; if (p.processos.length > 1) el.append(h('div', {class: 'rot'}, n)); el.append(blocoMov(p, n, c.cliente, c.parte_contraria)); });   // o que o tribunal mostrou, antes da resposta do Claude
    acoes.append(botao('Cancelar', 'cancelar', {id: p.id}));
  } else if (p.etapa === 'escolher') {
    if (p.ressalva_busca) el.append(alerta(p.ressalva_busca));
    const nomes = new Set(p.candidatos.map(c => nomeSimples(c.cliente)).filter(Boolean)), ordem = [...p.candidatos].sort((a, b) => !!b.digitado - !!a.digitado || (seloDoCadastro(a.situacao) === 'Arquivado') - (seloDoCadastro(b.situacao) === 'Arquivado'));
    if (nomes.size > 1) el.append(alerta(`Há ${nomes.size} nomes diferentes nesta busca. Confirme CPF ou telefone antes de escolher.`));
    const pode = ordem.filter(c => c.atende !== false), vivos = pode.filter(c => seloDoCadastro(c.situacao) !== 'Arquivado'), m = escolha(p, pode);
    el.append(h('div', {class: 'prs'}, h('div', {class: 'rot'}, ordem.length === 1 ? '1 processo' : ordem.length + ' processos', nomes.size < 2 && vivos.length > 1 && [' ', m.todos(vivos, vivos.length === pode.length)]), ordem.map(c => h('section', {class: 'pr'},
      h('div', {class: 'pr-t'}, h('label', {class: 'esc'}, c.atende !== false && m.caixa(c.processo), selo(seloDoCadastro(c.situacao)), h('strong', {}, c.cliente || (c.digitado ? 'O número que você digitou' : 'Cliente sem nome no cadastro'))), h('span', {class: 'num'}, c.processo)),
      h('div', {class: 'dupla'}, h('span', {class: 'c'}, [c.digitado && c.cliente && 'o que você digitou', c.parte_contraria && 'x ' + c.parte_contraria, c.tribunal, c.situacao, c.encontrado_em.length && 'no ' + c.encontrado_em.map(x => x[0].toUpperCase() + x.slice(1)).join(' e no ')].filter(Boolean).join(' · ')),
        c.atende === false ? h('span', {class: 'c pq'}, 'O ONO ainda não baixa deste tribunal') : ordem.length > 1 && botao('Só este', 'escolher', {id: p.id, processo: c.processo}))))));
    if (pode.length) { el.append(m.nota); acoes.append(m.consultar); }
    if (p.falta_astrea) acoes.append(listaAstrea(p));
    acoes.append(botao('Nenhum destes', 'cancelar', {id: p.id}));
  } else if (pronto) {
    if (recolhido) {
      acoes.append(h('button', {class: 'pl', onclick: () => { abertos.add(p.id); desenhar(true); }}, 'Ver resposta'));
    } else {
      const um = p.processos.length === 1 && itens[0];
      el.append(h('p', {class: 'id'}, um ? [um.ramo, um.contra && 'x ' + um.contra, um.c.processo, r.consultadoEm && 'conferido ' + quando(r.consultadoEm)].filter(Boolean).join(' · ') : `${p.processos.length} processos consultados. Toque em um para ver os andamentos.`), ...resposta(p, itens));
      if ((r.linhas || []).length) { const m = mensagem(p); el.append(dobra(p.id + 'm', false, 'Mensagem para o cliente', h('div', {class: 'linha-b'}, m.escolhas), m.caixa)); acoes.append(m.copiar); }
      (r.pdfs || []).forEach((f, i) => acoes.append(botao(r.pdfs.length > 1 ? `Abrir PDF ${i + 1}` : 'Abrir PDF', 'abrir', {arquivo: f})));
      acoes.append(copiar('Copiar resposta', () => emTexto(r)),
        p.tipo !== 'autos' && p.origem !== 'liz' && botao('Ler o processo inteiro', 'aprofundar', {id: p.id}) || '',
        outrosDoCliente(p).length ? botao(outrosDoCliente(p).length === 1 ? 'Consultar o outro processo' : `Escolher entre os outros ${outrosDoCliente(p).length}`, 'outros', {id: p.id}) : '',
        h('button', {class: 'pl', onclick: () => { $('#busca').value = p.processos.join(' '); $('#pergunta').value = ''; ir('consultar'); $('#pergunta').focus(); }}, 'Perguntar mais'),
        fechado && h('button', {class: 'pl', onclick: () => { abertos.delete(p.id); desenhar(true); }}, 'Recolher') || '');
    }
  } else if (['falhou', 'cancelado'].includes(p.etapa)) {
    el.append(alerta(p.motivo));
    if (p.volta) el.append(h('p', {class: 'c volta'}, `O ONO tenta de novo sozinho às ${horaDe(p.volta.em)} (${p.volta.vez} de ${p.volta.de}). Deixe o programa aberto.`));
    if (p.etapa === 'falhou' && ['config', 'claude'].includes(p.acao)) acoes.append(h('button', {class: 'pl on', onclick: () => Caras.passar('config')}, 'Abrir Configurações'));
    if (p.etapa === 'falhou' && (p.acao === 'astrea' || p.falta_astrea && !p.processos.length)) acoes.append(E.astrea.total ? '' : listaAstrea(p));
    if (p.etapa === 'falhou' && p.acao === 'acessos') acoes.append(h('button', {class: 'pl on', onclick: () => Caras.passar('acessos')}, 'Abrir Acessos'));
    if (p.etapa === 'falhou' && p.processos.length && !['acessos', 'config', 'claude'].includes(p.acao)) acoes.append(enviarPdf(p));
    acoes.append(botao('Tentar de novo', 'repetir', {id: p.id}));
    if (p.volta) acoes.append(botao('Não tentar mais', 'parar-de-tentar', {id: p.id}));
    if (p.etapa === 'falhou' && !p.dispensado && aba === 'precisa') acoes.append(botao('Dispensar', 'dispensar', {id: p.id}));
  }
  acoes.append(h('span', {class: 'erro', role: 'alert'}));
  el.append(acoes);
  return enfeitar(el);
}

const EST = {fila: 'Na fila', rodando: 'Trabalhando', pronta: 'Pronta', falhou: 'Não terminou', cancelada: 'Cancelada'};
/* Baixar: põe uma cópia em Downloads. O botão diz o que aconteceu e passa a abrir o arquivo baixado. */
const nomeArq = f => f.split(/[\\/]/).pop(), baixados = {};
function baixar(f, inteiro) {
  const ja = baixados[f], i = h('span', {class: 'i', 'aria-hidden': 'true'}); i.innerHTML = ICONES[ja ? 'certo' : 'baixar'];
  return h('button', {class: 'pl', type: 'button', title: ja || f, onclick: async ev => {
    if (ja) return fazer(ev.currentTarget, 'abrir', {arquivo: f});
    const r = await fazer(ev.currentTarget, 'baixar', {arquivo: f}); if (r) { baixados[f] = r.arquivo; desenhar(true); }
  }}, i, ja ? 'Abrir planilha' : inteiro ? nomeArq(f) : 'Baixar');
}
function pauta() {   // o resultado aparece ao lado do botão que pediu
  const r = E.rotinas.find(r => r.nome === 'pauta' && r.estado !== 'espera') || E.rotinas.find(r => r.nome === 'pauta'), viva = r && ['fila', 'rodando'].includes(r.estado), f = r && r.arquivos[0];
  $('#pauta-arq').replaceChildren(...(f ? [baixar(f, true)] : []));
  $('#pauta-r').replaceChildren(...(!r ? [] : viva ? [h('div', {class: 'linha-b'}, andando(r.texto || 'Esperando a vez'), botao('Cancelar', 'rotina-cancelar', {id: r.id}))]
    : f && baixados[f] ? [h('p', {class: 'c pq'}, 'Baixado em ' + baixados[f])] : r.texto === 'Pronto.' ? [] : [h('p', {class: 'c pq'}, r.texto)]));
}
function cartaoRotina(r) {
  const viva = ['fila', 'rodando'].includes(r.estado), espera = r.estado === 'espera';
  return h('article', {'data-e': r.estado}, h('div', {}, h('strong', {}, r.titulo), h('div', {class: 'c'}, quando(r.quando))), Caras.rota(r),
    viva ? andando(r.texto || 'Esperando a vez') : h('p', {class: 'c'}, r.texto === 'Pronto.' ? EST[r.estado] : r.texto),
    h('div', {class: 'linha-b'}, r.arquivos.map(f => baixar(f)), (viva || espera) && botao('Cancelar', 'rotina-cancelar', {id: r.id}), h('span', {class: 'erro', role: 'alert'})));
}

function pendencias() {
  const l = [];
  if (E.agora.precisa) l.push(h('article', {class: 'cd'}, h('strong', {}, 'O site está esperando você'), h('p', {}, E.agora.precisa),
    h('div', {class: 'linha-b'}, h('button', {class: 'pl on', onclick: () => Caras.passar('aovivo')}, 'Abrir Ao vivo'))));
  if (E.situacao.bloqueio) l.push(h('article', {class: 'cd'}, h('strong', {}, 'O login do PJe está suspenso'),
    h('p', {class: 'c'}, (maiuscula(E.situacao.bloqueio.split(' — ')[1]) || 'O PJe recusou a senha') + '. O ONO parou de tentar, para não bloquear o seu acesso. Entre no site do PJe, acerte a senha e guarde a nova em Acessos.'),
    h('div', {class: 'linha-b'}, h('button', {class: 'pl on', onclick: () => Caras.passar('acessos')}, 'Abrir Acessos'), h('button', {class: 'pl', onclick: () => Caras.passar('senhas')}, 'Abrir Senhas'),
      botao('A senha guardada está certa', 'liberar', {}), h('span', {class: 'erro', role: 'alert'}))));
  E.senhas.logins.filter(x => x.parado && x.id !== 'PDPJ').forEach(x => l.push(comId(h('article', {class: 'cd'}, h('strong', {}, `O login do ${NOME[x.id] || x.id} está suspenso`),
    h('p', {class: 'c'}, `${comoFoi(x)}. O ONO parou de tentar, para não bloquear o seu acesso. Entre no site do tribunal, confira a senha e guarde a certa.`),
    h('div', {class: 'linha-b'}, h('button', {class: 'pl on', onclick: () => Caras.passar('senhas')}, 'Abrir Senhas'), botao('Tentar de novo', 'senhas-tentar', {login: x.id}), h('span', {class: 'erro', role: 'alert'}))), 'login-' + x.id)));
  const s = E.situacao, falta = s.cpf && s.cofre && !s.bloqueio ? [!s.senha && 'a senha do PJe', !s.pdpj_2fa && 'o autenticador do PJe, para o código não ficar esperando você'].filter(Boolean) : [];
  if (falta.length) l.push(comId(h('article', {class: 'cd'}, h('strong', {}, 'Falta para o ONO entrar sozinho'), h('p', {class: 'c'}, maiuscula(falta.join(' e ')) + '.'),
    h('div', {class: 'linha-b'}, h('button', {class: 'pl on', onclick: () => Caras.passar('acessos')}, 'Abrir Acessos'))), 'falta-acesso'));
  l.forEach(enfeitar);
  E.pedidos.filter(p => p.etapa === 'escolher' || (p.etapa === 'falhou' && !p.dispensado && !p.volta)).forEach(p => { const c = cartaoPedido(p); c.dataset.trib = Caras.tribunal(p); l.push(c); });
  return l;
}

/* ---------------------------------------------------------------- senhas: até três, e o que aconteceu com elas em cada login */
const quais = l => l.length === 1 ? `a Senha ${l[0]}` : `as Senhas ${l.slice(0, -1).join(', ')} e ${l[l.length - 1]}`;
const maiuscula = t => t && t[0].toUpperCase() + t.slice(1);
function comoFoi(x) {
  if (x.parado) return maiuscula(x.aviso || (x.id === 'PDPJ' && E.situacao.bloqueio.split(' — ')[1]) || `recusou ${quais(x.ruins)}`);
  return (x.entrou ? x.boa ? `Entrou com a Senha ${x.boa}` : 'Entrou com uma senha que já foi trocada' : '') + (x.ruins.length ? `${x.entrou ? '. Recusou' : 'Recusou'} ${quais(x.ruins)}` : '');
}
function senhas() {
  const S = E.senhas, um = !!(E.acessos[0] && E.acessos[0].senha);
  estado('#s1-e', um, um ? 'guardada' : 'não guardada');
  [2, 3].forEach(n => { const tem = !!S.extras[n]; $('#s' + n).placeholder = tem ? 'guardada' : ''; $(`[data-tira="${n}"]`).hidden = !tem; });
  Caras.tres();
  const el = $('#l-logins'), novo = JSON.stringify([S.logins, E.situacao.bloqueio]); $('#c-logins').hidden = !S.logins.length;
  if (el.dataset.de === novo) return;
  el.dataset.de = novo;
  el.replaceChildren(...S.logins.map(x => enfeitar(h('div', {class: 'item'}, h('div', {}, h('strong', {}, NOME[x.id] || x.id), h('div', {class: 'c pq'}, comoFoi(x) + (x.em ? `, ${quando(x.em)}` : ''))),
    x.parado ? botao('Tentar de novo', 'senhas-tentar', {login: x.id}) : h('span', {class: 'est' + (x.entrou ? ' ok' : '')}, x.entrou ? 'funcionando' : 'falta tentar outra'), h('span', {class: 'erro', role: 'alert'})))));
}

/* ---------------------------------------------------------------- tribunais em manutenção ou fora do ar */
const GRUPOS = [['manutencao', 'Em manutenção', 'O próprio site avisa que está em manutenção.'], ['fora', 'Fora do ar', 'O próprio site avisa que está indisponível, não respondeu ou respondeu com erro.'],
  ['recusa', 'Não deixam conferir', 'O site recusou a visita do ONO. Isso não quer dizer que ele esteja parado: o ONO tenta a pesquisa normalmente.']];
const HORARIO = (i, f) => i.slice(0, 10) === f.slice(0, 10) ? `${i.slice(8, 10)}/${i.slice(5, 7)}, das ${i.slice(11, 16)} às ${f.slice(11, 16)}` : `de ${i.slice(8, 10)}/${i.slice(5, 7)} às ${i.slice(11, 16)} até ${f.slice(8, 10)}/${f.slice(5, 7)} às ${f.slice(11, 16)}`;
function cartaoAvisos(a) {   // manutenção que o tribunal já marcou: o Claude procura nos sites oficiais e o ONO confere a página
  return comId(h('div', {class: 'cd'}, h('div', {class: 'cab meio'}, h('h2', {}, 'Manutenção marcada'), botao('Pesquisar avisos', 'avisos', {}, a.pesquisando ? 'ponta espera' : 'ponta')),
    h('p', {class: 'c pq'}, a.pesquisando ? 'O Claude está procurando nos sites dos tribunais.' : a.em ? `Pesquisado ${quando(a.em)}, em ${a.procurados} ${a.procurados === 1 ? 'tribunal' : 'tribunais'}. ${a.lista.length ? '' : 'Não achei aviso, e isso não garante que não haverá manutenção.'}` : a.ligado ? 'A primeira pesquisa sai depois das 17h.' : 'A pesquisa diária está desligada em Configurações.'),
    a.erro && h('p', {class: 'c'}, 'A última pesquisa falhou: ' + a.erro),
    a.lista.length > 0 && h('div', {class: 'trl'}, a.lista.map((x, n) => h('section', {class: 'pr'}, h('div', {class: 'pr-t'}, h('strong', {}, x.nome), h('span', {class: 'num'}, HORARIO(x.inicio, x.fim))),
      x.trecho && h('div', {class: 'c'}, '“' + x.trecho + '”'),
      h('div', {class: 'c pq'}, x.conferido ? 'Conferido na página do tribunal. O lote da noite desvia deste horário.' : 'Não consegui conferir na página. Abra o aviso antes de confiar.'),
      h('div', {class: 'linha-b'}, botao('Abrir o aviso', 'aviso-site', {n}), h('span', {class: 'erro', role: 'alert'}))))),
    a.nao_li.length > 0 && h('p', {class: 'c pq'}, 'Sem leitura do site: ' + a.nao_li.join(', ') + '.')), 'g-avisos');
}
function cartaoLote(l) {   // uma ordem com muitos processos ocupa um cartão só
  const falhos = l.pedidos.filter(p => p.etapa === 'falhou'), parado = l.pedidos.find(p => p.etapa === 'baixar' && p.andamento), feitos = l.prontos + l.falharam + l.cancelados;
  return enfeitar(comId(h('div', {class: 'cd'}, h('div', {class: 'cab'}, h('h2', {}, `Lote de ${l.total} ${l.total === 1 ? 'processo' : 'processos'}`), h('span', {class: 'pl mot'}, l.origem === 'pessoa' ? l.pergunta : 'Pedido por ' + l.origem), h('span', {class: 'quando'}, quando(l.criado))),
    h('p', {class: 'c'}, [`${l.prontos} ${l.prontos === 1 ? 'pronto' : 'prontos'}`, l.total > feitos && `${l.total - feitos} na fila`, l.falharam && `${l.falharam} sem resposta`, l.cancelados && `${l.cancelados} ${l.cancelados === 1 ? 'cancelado' : 'cancelados'}`].filter(Boolean).join(' · ')),
    !l.terminado && parado && h('p', {class: 'c pq'}, parado.andamento),
    falhos.length > 0 && h('div', {class: 'trl'}, falhos.map(p => h('section', {class: 'pr'}, h('div', {class: 'pr-t'}, h('strong', {}, p.processo)), h('div', {class: 'c'}, p.motivo)))),
    h('div', {class: 'linha-b'}, l.falharam > 0 && botao('Tentar os que falharam', 'lote-repetir', {id: l.id}), !l.terminado && botao('Cancelar o lote', 'lote-cancelar', {id: l.id}), h('span', {class: 'erro', role: 'alert'}))), 'lote-' + l.id));
}
function tribunais() {
  const t = E.tribunais, caidos = t.lista.filter(x => ['manutencao', 'fora'].includes(x.estado)), b = $('#n-tribunais'), n = String(caidos.length || '');
  if (b.textContent !== n) { b.hidden = !n; b.textContent = n; if (typeof capsula === 'function') capsula(false); }
  if (aba !== 'tribunais') return;
  $('#tr-t').textContent = (t.relogio ? t.relogio + ' ' : '') + (t.sem_internet ? 'Este computador está sem internet, ou a rede está bloqueando os tribunais.' : t.conferindo ? 'Conferindo os tribunais' + (t.em ? '. O que está abaixo é da última conferência.' : '.')
    : t.em ? `Conferidos ${quando(t.em)}. O ONO confere ao abrir, antes de cada pesquisa e, nos que caíram, a cada 5 minutos.` : 'Ainda não conferidos.');
  $('#b-tribunais').disabled = t.conferindo;
  const esperam = x => E.pedidos.filter(p => p.espera && p.espera.sites.includes(x.id)).length;
  const cartoes = GRUPOS.map(([k, titulo, explica]) => {
    const l = t.lista.filter(x => x.estado === k || (k === 'recusa' && x.estado === 'sem-conferir'));
    return l.length && comId(h('div', {class: 'cd'}, h('div', {class: 'cab'}, h('h2', {}, titulo), h('span', {class: 'c'}, String(l.length))), h('p', {class: 'c pq'}, explica),
      k === 'recusa' ? h('div', {class: 'trs'}, l.map(x => h('span', {class: 'tr', title: x.diz}, x.nome)))
        : h('div', {class: 'trl'}, l.map(x => h('section', {class: 'pr'}, h('div', {class: 'pr-t'}, h('strong', {}, x.nome), h('span', {class: 'num'}, 'desde ' + quando(x.desde))),
          x.diz && h('div', {class: 'c'}, /^o (site|certificado) /.test(x.diz) ? x.diz[0].toUpperCase() + x.diz.slice(1) : 'O site diz: “' + x.diz + '”'),
          h('div', {class: 'c pq'}, x.liberado ? `Você disse que o site abre. Até ${quando(x.liberado)}, o ONO tenta as pesquisas normalmente.` : (x.como || 'Conferido') + ', ' + quando(x.em) + '. O ONO olha de novo em até 5 minutos.'),
          h('div', {class: 'linha-b'}, botao('Abrir o site', 'tribunal-site', {id: x.id}), !x.liberado && botao('Para mim está abrindo', 'tribunal-abre', {id: x.id}), h('span', {class: 'erro', role: 'alert'})), esperam(x) > 0 && h('div', {class: 'c'}, esperam(x) === 1 ? '1 pesquisa esperando' : esperam(x) + ' pesquisas esperando'))))), 'g-' + k);
  }).filter(Boolean).map(enfeitar);
  if (Caras.nova()) return trocar('#l-tribunais', Caras.mapa(t, cartoes), 'A lista aparece aqui depois da primeira conferência.');
  const bons = t.lista.filter(x => x.estado === 'ok');
  cartoes.unshift(enfeitar(cartaoAvisos(t.avisos)));
  if (t.em && !caidos.length && !t.sem_internet) cartoes.unshift(comId(h('div', {class: 'cd'}, h('strong', {}, 'Nenhum tribunal em manutenção ou fora do ar')), 'g-nada'));
  if (bons.length) cartoes.push(comId(h('div', {class: 'cd'}, h('div', {class: 'cab'}, h('h2', {}, 'Funcionando'), h('span', {class: 'c'}, String(bons.length))), h('div', {class: 'trs'}, bons.map(x => h('span', {class: 'tr'}, x.nome)))), 'g-ok'));
  if (t.uso.lista.length) cartoes.push(comId(h('div', {class: 'cd'}, h('div', {class: 'cab'}, h('h2', {}, 'Consultas nos últimos 30 dias'), h('span', {class: 'c'}, 'limite de ' + t.uso.limite + ' em cada tribunal')),
    h('div', {class: 'trs'}, t.uso.lista.map(x => h('span', {class: 'tr'}, x.nome + ' · ' + x.total)))), 'g-uso'));
  trocar('#l-tribunais', cartoes, 'A lista aparece aqui depois da primeira conferência.');
}

/* ---------------------------------------------------------------- telas */
/* ---------------------------------------------------------------- topo e barra: o mesmo lugar de tudo na Liz */
const ICO = {'Pesquisar': 'procurar', 'Buscar pauta': 'pauta', 'Usar PDF': 'pdf', 'Enviar PDF do processo': 'pdf', 'Conferir agora': 'girar', 'Ler o processo inteiro': 'abrir', 'Guardar ritmo': 'certo', 'Pesquisar avisos': 'procurar', 'Abrir o aviso': 'procurar', 'Tentar os que falharam': 'girar', 'Tentar mesmo assim': 'girar', 'Movimentações': 'girar', 'Abrir o site': 'procurar', 'Para mim está abrindo': 'certo', 'Carregar lista do Astrea': 'lista', 'Procurar também no Astrea': 'procurar', 'Audiências': 'agenda', 'Buscar novidades': 'sino', 'Montar relação': 'lista', 'Guardar': 'certo', 'Guardar chave': 'certo', 'Guardar tribunais': 'certo', 'Guardar pastas': 'certo', 'Guardar senhas': 'certo', 'Gerar arquivo': 'baixar', 'Trazer acessos': 'entrar', 'Abrir Senhas': 'chave',
  'Testar login': 'entrar', 'Remover': 'lixo', 'Remover acesso': 'lixo', 'Encerrar o ONO': 'x', 'Enviar QR code': 'qr', 'Digitar chave': 'chave', 'Escolher': 'pasta', 'Copiar configurações': 'copiar', 'Atualizar lista do Astrea': 'girar', 'Entrar na conta': 'entrar', 'Verificar de novo': 'girar',
  'Cancelar': 'x', 'Usar este': 'certo', 'Nenhum destes': 'x', 'Ver resposta': 'abrir', 'Recolher': 'fechar', 'Perguntar mais': 'perguntar', 'Copiar resposta': 'copiar', 'Copiar mensagem': 'copiar', 'Tentar de novo': 'girar', 'Dispensar': 'x', 'Confirmar etapa': 'certo',
  'Abrir Configurações': 'ajustes', 'Abrir Acessos': 'chave', 'Abrir Ao vivo': 'tv', 'A senha guardada está certa': 'certo', 'Enviar': 'enviar'};
const icone = n => { const i = h('span', {class: 'i', 'aria-hidden': 'true'}); i.innerHTML = ICONES[n]; return i; };
function enfeitar(el) {   // botão de ação leva o ícone no começo da cápsula; opção de escolha fica só com o texto
  el.querySelectorAll('button.pl,label.pl').forEach(b => { const t = b.textContent.trim(), n = ICO[t] || (t.startsWith('Abrir PDF') ? 'pdf' : t.startsWith('Consultar ') && b.classList.contains('on') ? 'todos' : ''); if (n && !b.querySelector('.i')) b.prepend(icone(n)); });
  return el;
}
let irPara = 'acessos', cxAntes = '';
function topo() {
  const v = E.situacao, viva = E.vivo.ativas[E.vivo.ativas.length - 1], hoje = new Date().toLocaleDateString('sv'), rot = E.rotinas.filter(r => ['fila', 'rodando'].includes(r.estado)), ped = E.pedidos.filter(p => ATIVOS.includes(p.etapa) && !p.espera);
  const agora = rot.filter(r => r.estado === 'rodando').length + ped.filter(p => E.agora.pedidos.includes(p.id)).length;
  const [est, txt, ic, onde] = E.agora.precisa ? ['ver', 'O site espera você', 'voce', 'aovivo'] : viva || agora ? ['tra', 'Trabalhando', 'espera', 'aovivo'] : v.bloqueio ? ['off', 'Login suspenso', 'tomada', 'precisa']
    : !v.pronto ? ['off', 'Falta o acesso', 'tomada', 'acessos'] : E.claude.instalado != null && !E.claude.login ? ['off', 'Falta o Claude', 'tomada', 'config'] : ['con', 'Pronto para consultar', 'certo', 'acessos'];
  irPara = onde;
  if (cxAntes !== txt) { cxAntes = txt; $('#situacao').dataset.v = est; $('#cx-t').textContent = txt; $('#cx-i').innerHTML = ICONES[ic]; $('#situacao').title = {aovivo: 'Abrir a aba Ao vivo', precisa: 'Ver o que precisa de você', acessos: 'Abrir a aba Acessos', config: 'Abrir as Configurações'}[onde]; }
  const ult = E.pedidos.map(p => p.resposta && p.resposta.consultadoEm || '').concat(E.rotinas.filter(r => r.estado === 'pronta').map(r => r.quando.replace(' ', 'T'))).sort().pop();
  const l = E.agora.precisa || aba === 'aovivo' ? '' : viva ? viva.texto : ult ? 'última consulta ' + (ult.startsWith(hoje) ? 'às ' + ult.slice(11, 16) : quando(ult)) : '';
  $('#linha').textContent = l; $('#linha').title = l;
}
$('#situacao').addEventListener('click', () => Caras.passar(irPara));

const calmo = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
const CURVA = {entra: 'cubic-bezier(.05,.7,.1,1)', anda: 'cubic-bezier(.2,0,0,1)', viagem: 'cubic-bezier(.5,0,.1,1)'};
let trocando = false;   // na troca de aba a tela inteira já entra animada
function trocar(alvo, nos, vazio) {
  const el = $(alvo), tinha = new Map([...el.children].filter(n => n.dataset.id).map(n => [n.dataset.id, n.getBoundingClientRect().top])), cheia = el.children.length > 0;
  if (nos.length && nos.length === el.children.length && nos.every((n, i) => n === el.children[i])) return;   // nada mudou: não mexe
  el.replaceChildren(...(nos.length ? nos : vazio ? [h('div', {class: 'vazio'}, vazio)] : []));
  if (trocando || !cheia || calmo() || !el.offsetParent) return;
  for (const n of el.children) {
    if (!n.dataset.id) continue;
    if (!tinha.has(n.dataset.id)) { n.animate([{opacity: 0, transform: 'translateY(8px)'}, {opacity: 1, transform: 'none'}], {duration: 250, easing: CURVA.entra}); continue; }
    const d = tinha.get(n.dataset.id) - n.getBoundingClientRect().top;
    if (Math.abs(d) > 1) n.animate([{transform: `translateY(${d}px)`}, {transform: 'none'}], {duration: 250, easing: CURVA.anda});
  }
}
/* rodinha de espera: a lista é refeita a cada novidade; a fase vem do relógio, para o giro não voltar ao começo */
function andando(t) { const el = h('div', {class: 'anda'}, t); el.style.setProperty('--fase', -(performance.now() % 1000) + 'ms'); return el; }
let antes = '';
function desenhar(forcar) {
  if (!E) return;
  const v = E.situacao, agora = JSON.stringify([aba, E.pedidos, E.rotinas, E.agora, E.vivo, v, E.claude, E.astrea, E.config, E.tribunais, E.senhas, E.acessos, E.lotes, $('#filtro').value]);
  if (!forcar && agora === antes) return;
  antes = agora;
  const foco = document.activeElement, dentro = foco && foco.closest('.lista[id]') && foco.tagName === 'BUTTON' && foco.closest('#l-recentes,#l-historico,#l-precisa,#l-rotinas');
  const marca = dentro && [dentro.id, [...dentro.querySelectorAll('button')].indexOf(foco)];
  const pr = pendencias();
  if ($('#n-precisa').textContent !== String(pr.length || '')) { $('#n-precisa').hidden = !pr.length; $('#n-precisa').textContent = pr.length || ''; capsula(false); }
  $('#versao').textContent = 'v' + E.versao;
  ritmo(!!(E.agora.rodando || E.agora.navegador || E.agora.claude) && !E.agora.precisa);
  topo();
  tribunal();
  const av = (E.agora.tela && aba === 'aovivo' ? '' : E.agora.precisa) || (v.cofre ? '' : 'O Gerenciador de Credenciais do Windows não respondeu. Sem ele o ONO não consegue guardar a senha.');
  $('#aviso').hidden = !av; $('#aviso').textContent = av;
  if (aba === 'consultar' && Caras.nova()) Caras.autos();
  else if (aba === 'consultar') {
    const vivos = E.pedidos.filter(p => [...ATIVOS, 'escolher'].includes(p.etapa));
    trocar('#l-recentes', [...E.lotes.filter(l => !l.terminado || l.falharam).slice(0, 5).map(cartaoLote), ...[...vivos, ...E.pedidos.filter(p => !vivos.includes(p) && p.origem !== 'liz').slice(0, 5)].map((p, i) => cartao('r', p, i > 0))],
      'As respostas aparecem aqui.');
  }
  if (aba === 'rotinas') pauta();
  if (aba === 'rotinas') trocar('#l-rotinas', E.rotinas.filter(r => !r.nome.startsWith('login')).map(r => comId(cartaoRotina(r), r.id)), 'Nenhuma rotina executada ainda.');
  if (aba === 'precisa') trocar('#l-precisa', Caras.nova() ? Caras.bilhetes(pr) : pr, 'Nada precisa de você agora.');
  tribunais();
  if (aba === 'historico') {
    const f = $('#filtro').value.trim().toLowerCase();
    trocar('#l-historico', E.pedidos.filter(p => !f || JSON.stringify([p.busca, p.pergunta, p.processos, p.candidatos, p.origem === 'liz' && 'Pedido da Liz']).toLowerCase().includes(f)).flatMap(Caras.nova() ? Caras.arquivo : p => cartao('h', p, true)),
      f ? 'Nada encontrado com esse texto.' : 'Nenhuma pesquisa feita ainda.');
  }
  if (marca) { const b = document.getElementById(marca[0]).querySelectorAll('button')[marca[1]]; if (b) b.focus({preventScroll: true}); }
  config();
}
const comId = (el, id) => { el.dataset.id = id; return el; };

function estado(sel, ok, t) { const e = $(sel); e.textContent = t; e.classList.toggle('ok', !!ok); }
function chips(sel, itens, marcados) {
  $(sel).replaceChildren(...itens.map(([v, t, dica]) => h('label', {title: dica}, h('input', {type: 'checkbox', value: v, ...(marcados.includes(v) ? {checked: true} : {})}), h('span', {}, t))));
}
const marcados = sel => $$(sel + ' input:checked').map(i => i.value);
function opcoes(sel, itens) { $(sel).replaceChildren(...itens.map(([v, t]) => h('option', {value: v}, t))); }

function encher() {   // só na abertura e depois de copiar do robô antigo: nunca apaga o que a pessoa está digitando
  const c = E.config, L = E.listas, ep = L.eproc;
  $('#ac-t').replaceChildren(...[['PJe', ['PDPJ', ...L.pjes]], ['eproc', ep]].map(([g, ts]) => h('optgroup', {label: g}, ts.map(t => h('option', {value: t}, NOME[t] || t)))));
  chips('#k-trts', L.trts.map(n => [n, String(n)]), c.trts); chips('#k-eproc', ep.map(t => [t, t]), c.eproc); chips('#k-pje2', L.pje2.map(t => [t, t]), c.pje2);
  $('#lembrar').checked = c.lembrar_dispositivo;
  RITMO.forEach(([id, k]) => { $('#' + id).value = c[k]; }); $('#u-avisos').checked = c.pesquisar_avisos; $('#u-fundo').checked = c.segundo_plano;
  $('#u-infinitum').checked = c.usar_infinitum; $('#u-astrea').checked = c.usar_astrea; $('#u-drive').checked = c.usar_drive;
  $('#pp').value = c.pasta_processos; $('#pa').value = c.pasta_pautas;
  formsCheios = true;
}
function config() {
  if (!formsCheios) encher();
  const s = E.situacao, cl = E.claude, a = E.astrea;
  $('#c-importar').hidden = !s.robo_antigo || !!s.cpf;
  acessos(); senhas(); $('#f-levar').hidden = !s.pronto;
  const cf = E.config, onde = [cf.usar_infinitum && 'Infinitum', cf.usar_astrea && (a.total ? `Astrea (${a.total} processos)` : 'Astrea (falta a lista)'), cf.usar_drive && 'Drive'].filter(Boolean);
  estado('#e-busca', cf.usar_infinitum || cf.usar_drive || (cf.usar_astrea && a.total), onde.join(', ').replace(/, (?=[^,]*$)/, ' e ') || 'nenhum, só pelo número');
  estado('#e-claude', cl.login, cl.instalado == null ? 'verificando' : !cl.instalado ? 'não instalado' : cl.login ? 'conectado' : 'sem login');
  $('#t-claude').textContent = cl.instalado === false ? 'Instale o Claude Code neste computador e clique em Verificar de novo.'
    : 'O ONO usa o Claude deste computador com a sua conta. Ele só lê a pasta do pedido, consulta o Infinitum e, se você ligar, procura no Drive. Não envia nem altera nada.';
  $('#b-claude').hidden = !cl.instalado || cl.login;
  const rot = n => E.rotinas.find(r => r.nome === n), fr = r => r ? (['fila', 'rodando'].includes(r.estado) ? r.texto || 'Na fila' : r.texto) : '';
  $('#r-astrea').textContent = fr(rot('astrea')) || (a.em ? 'Atualizada em ' + quando(a.em) : 'Ainda não carregada');
}

/* Cápsula: mede a aba escolhida e vai até ela. Sem animar quando só a largura mudou (fonte, tema, janela). */
function capsula(anima) {
  const nav = $('#abas'), b = nav.querySelector('.on'), ind = $('#ind');
  if (!b) return;
  if (!anima) nav.classList.remove('pronta');
  if (!anima) ind.replaceChildren(...$$('#abas button').map(x => { const c = h('span', {class: 'pl'}); c.innerHTML = x.innerHTML; c.querySelectorAll('[id]').forEach(y => y.removeAttribute('id')); return c; }));
  const rb = b.getBoundingClientRect(), ri = ind.getBoundingClientRect();
  ind.style.clipPath = Caras.nova() ? Caras.recorte(ri, rb) : `inset(${rb.top - ri.top}px ${ri.right - rb.right}px ${ri.bottom - rb.bottom}px ${rb.left - ri.left}px round ${rb.height / 2}px)`;
  if (!anima) void ind.offsetWidth;
  nav.classList.add('pronta'); nav.classList.toggle('rola', nav.scrollWidth > nav.clientWidth + 1);
  const l = b.offsetLeft - 4, r = l + b.offsetWidth + 8;   // janela estreita: a linha das abas rola até a escolhida
  if (l < nav.scrollLeft || r > nav.scrollLeft + nav.clientWidth) nav.scrollTo({left: l < nav.scrollLeft ? l : r - nav.clientWidth, behavior: anima && !calmo() ? 'smooth' : 'auto'});
}
function ir(nova, junto) {   // junto: a cara inteira já está se dissolvendo na outra, e a tela não desliza
  const bs = $$('#abas button'), de = bs.findIndex(b => b.dataset.aba === aba), para = bs.findIndex(b => b.dataset.aba === nova), primeira = !aba;
  aba = nova; Caras.vestir(nova);
  $$('[data-tela]').forEach(s => { s.hidden = s.dataset.tela !== nova; });
  bs.forEach(b => { b.classList.toggle('on', b.dataset.aba === nova); b.setAttribute('aria-selected', b.dataset.aba === nova); });
  capsula(!primeira && !junto);
  $('#tela').scrollTo(0, 0); trocando = true; desenhar(true); trocando = false;
  if (primeira || junto || de === para || calmo()) return;
  // a tela nova chega do lado da aba clicada, junto com a cápsula
  $(`[data-tela="${nova}"]`).animate([{opacity: 0, transform: `translateX(${Math.sign(para - de) * 16}px)`}, {opacity: 1, transform: 'none'}], {duration: 250, easing: CURVA.entra});
}
let caiu = false;
async function atualizar() {
  try { E = await api('estado'); caiu = false; }
  catch (e) { if (!caiu) { caiu = true; $('#aviso').hidden = false; $('#aviso').textContent = e.message; antes = ''; } return; }
  if (!aba) ir(E.situacao.pronto ? 'consultar' : 'acessos'); else desenhar();
}

/* ---------------------------------------------------------------- eventos */
setTimeout(() => { enfeitar(document.body); });
$('#abas').addEventListener('click', ev => { const b = ev.target.closest('[data-aba]'); if (b) Caras.passar(b.dataset.aba); });
$('#filtro').addEventListener('input', () => desenhar());
[['Status', 'Qual é o status atual do processo?'], ['Última movimentação', 'Qual foi a última movimentação e o que ela significa?'],
 ['Resumo', 'Faça um resumo do processo: partes, pedidos, decisões, valores, situação atual e próximo passo.'],
 ['Próxima audiência', 'Há audiência ou perícia marcada? Informe data, hora e local ou link.'], ['Prazos', 'Há prazo em curso para o nosso cliente? Qual e até quando?']]
  .forEach(([t, p]) => $('#sugestoes').append(h('button', {class: 'pl', type: 'button', onclick: () => { $('#pergunta').value = p; $('#pergunta').focus(); }}, t)));

const enviar = (sel, f) => $(sel).addEventListener('submit', ev => { ev.preventDefault(); f(ev.submitter || ev.target.querySelector('.on'), ev.target); });
let pdfPronto = null;
function mostrarPdf(r, nome) { pdfPronto = r; $('#pdf-t').textContent = r ? `PDF, ${r.folhas} ${r.folhas === 1 ? 'folha' : 'folhas'}` : 'Usar PDF'; $('#b-pdf').title = r ? nome + '. Clique para trocar' : 'Para tribunal que recusa o ONO: baixe o processo no site e envie o PDF aqui'; }
$('#pdf').addEventListener('change', async () => {
  const f = $('#pdf').files[0], b = $('#b-pdf'); if (!f) return;
  dizer(b, ''); mostrarPdf(null); $('#pdf-t').textContent = 'Enviando';
  try { const r = await mandarPdf(f); mostrarPdf(r, f.name); if (r.processo) $('#busca').value = r.processo; $('#pergunta').focus(); }
  catch (e) { mostrarPdf(null); dizer(b, e.message); }
  $('#pdf').value = '';
});
enviar('#f-pedido', async b => { const r = await fazer(b, 'pedido', {busca: $('#busca').value, pergunta: $('#pergunta').value, pdf: pdfPronto ? pdfPronto.chave : ''}); if (r) { $('#busca').value = ''; $('#pergunta').value = ''; mostrarPdf(null); Caras.novoPedido(); } });
$('#pergunta').addEventListener('keydown', ev => { if (ev.key === 'Enter' && !ev.shiftKey) { ev.preventDefault(); $('#f-pedido').requestSubmit(); } });
/* Acessos: o formulário mostra um tribunal por vez. O que já está guardado nunca volta para a tela. */
let codigosAgora = {}, relogio = 0, testado = '';
const doAcesso = () => E.acessos.find(a => a.id === $('#ac-t').value) || {id: $('#ac-t').value};
function acessos() {
  const a = doAcesso(), pje = a.id === 'PDPJ', um = E.listas.pjes.includes(a.id), trt = pje || a.id.startsWith('TRT'), geral = E.acessos[0] || {}, L = E.acessos.filter(x => x.proprio);
  $('#ac-ul').textContent = pje || um ? 'CPF' : 'Usuário'; $('#ac-u').disabled = um;
  $('#ac-u').placeholder = a.usuario || (pje ? '000.000.000-00' : 'PE012345');
  $('#ac-s').placeholder = a.senha ? 'guardada' : pje || !geral.senha ? '' : 'a mesma do PJe, todos';
  $('#ac-teste').hidden = um && !trt;
  $('#ac-d').textContent = pje ? 'Vale para todo PJe que não tiver senha própria.' : um ? 'Preencha só se a senha deste tribunal for diferente. O CPF e o autenticador são os mesmos de todo PJe.'
    : 'Em branco, o ONO usa a senha do PJe.';
  $('#ac-x').hidden = pje || !a.proprio;
  estado('#ac-2fa', a.codigo, a.codigo ? 'Autenticador guardado' : 'Autenticador não guardado');
  const r = E.rotinas.find(x => x.nome === (trt ? 'login_trt' : 'login_eproc'));
  $('#ac-r').textContent = r && testado === a.id ? (['fila', 'rodando'].includes(r.estado) ? r.texto || 'Na fila' : r.texto) : '';
  const linhas = L.map(x => h('button', {class: 'ac', type: 'button', 'data-ac': x.id, 'aria-current': String(x.id === a.id), title: 'Alterar'}, Caras.glifo(x),
    h('strong', {}, NOME[x.id] || x.id), h('span', {class: 'c'}, x.usuario),
    h('span', {class: 'est' + (x.senha || (x.id !== 'PDPJ' && geral.senha) ? ' ok' : '')}, x.senha || x.id === 'PDPJ' ? 'senha' : 'senha do PJe'),
    codigosAgora[x.id] ? h('span', {class: 'cod'}, codigosAgora[x.id]) : h('span', {class: 'est' + (x.codigo ? ' ok' : '')}, 'código')));
  const novo = JSON.stringify([L, a.id, codigosAgora, geral.senha, Caras.nova()]), el = $('#l-acessos');
  $('#c-guardados').hidden = !L.length;
  if (el.dataset.de === novo) return;
  const foco = document.activeElement.dataset?.ac; el.dataset.de = novo; el.replaceChildren(...linhas);
  if (foco) el.querySelector(`[data-ac="${foco}"]`)?.focus({preventScroll: true});
  $('#ac-nota').textContent = 'Tribunal que não está nesta lista usa a senha de “PJe, todos”.';
}
function limparAcesso() {
  $('#ac-u').value = $('#ac-s').value = $('#ch').value = ''; $('#qr-erro').textContent = ''; $('#qr-res').replaceChildren(); dizer($('#ac-u'), '');
  $('#ac-s').type = 'password'; $('#ac-v').textContent = 'mostrar'; $('#ac-v').setAttribute('aria-pressed', false);
}
$('#ac-t').addEventListener('change', () => { limparAcesso(); acessos(); });
$('#l-acessos').addEventListener('click', ev => {
  const b = ev.target.closest('[data-ac]'); if (!b || ![...$('#ac-t').options].some(o => o.value === b.dataset.ac)) return;
  $('#ac-t').value = b.dataset.ac; limparAcesso(); acessos(); $('#ac-s').focus();
});
$('#ac-v').addEventListener('click', () => {
  const ver = $('#ac-s').type === 'password'; $('#ac-s').type = ver ? 'text' : 'password';
  $('#ac-v').textContent = ver ? 'ocultar' : 'mostrar'; $('#ac-v').setAttribute('aria-pressed', ver);
});
enviar('#f-acesso', async b => {
  const t = $('#ac-t').value, r = await fazer(b, 'acesso', {tribunal: t, usuario: $('#ac-u').value, senha: $('#ac-s').value});
  if (r) { limparAcesso(); dizer(b, `${NOME[t] || t}: guardado.`, true); }
});
/* Levar os acessos para o ONO de outro computador */
enviar('#f-levar', async b => {
  const r = await fazer(b, 'acessos-levar', {senha: $('#lv-s').value, outra: $('#lv-o').value});
  if (r) { $('#lv-s').value = $('#lv-o').value = ''; dizer(b, `Pronto. O arquivo “${r.arquivo}” está em Downloads.`, true); }
});
$('#tz-a').addEventListener('change', ev => { const a = ev.target.files[0]; $('#tz-t').textContent = a ? a.name : 'Escolher arquivo'; });
enviar('#f-trazer', async b => {
  const a = $('#tz-a').files[0];
  if (!a) return dizer(b, 'Escolha o arquivo de acessos.');
  if (a.size > 1e6) return dizer(b, 'Esse não é um arquivo de acessos do ONO.');
  const arquivo = await new Promise(ok => { const l = new FileReader(); l.onload = () => ok(l.result); l.readAsDataURL(a); });
  const r = await fazer(b, 'acessos-trazer', {arquivo, senha: $('#tz-s').value});
  if (r) { $('#tz-s').value = $('#tz-a').value = ''; $('#tz-t').textContent = 'Escolher arquivo'; encher(); config(); dizer(b, `Pronto: ${r.senhas} senha(s) e ${r.codigos} autenticador(es). Apague o arquivo e use Testar login.`, true); }
});
$('#b-s1').addEventListener('click', () => Caras.passar('acessos'));
const esconder = (id, ver) => { const b = $(`[data-ver="${id}"]`); $('#' + id).type = ver ? 'text' : 'password'; b.textContent = ver ? 'ocultar' : 'mostrar'; b.setAttribute('aria-pressed', ver); };
$$('[data-ver]').forEach(b => b.addEventListener('click', () => esconder(b.dataset.ver, $('#' + b.dataset.ver).type === 'password')));
$$('[data-tira]').forEach(b => b.addEventListener('click', async () => { if (await fazer(b, 'senha-extra-apagar', {n: +b.dataset.tira})) dizer($('#f-senhas .on'), `Senha ${b.dataset.tira}: removida.`, true); }));
enviar('#f-senhas', async b => {
  const cheias = [2, 3].filter(n => $('#s' + n).value);
  if (!cheias.length) return dizer(b, 'Digite a senha.');
  for (const n of cheias) { if (!await fazer(b, 'senha-extra', {n, senha: $('#s' + n).value})) return; $('#s' + n).value = ''; esconder('s' + n, false); }
  dizer(b, cheias.length > 1 ? 'Senhas 2 e 3: guardadas.' : `Senha ${cheias[0]}: guardada.`, true);
});
$('#ac-teste').addEventListener('click', ev => {
  const t = $('#ac-t').value, n = t.startsWith('TRT') ? +t.slice(3) : E.config.trts.length === 1 ? E.config.trts[0] : 6, trt = t === 'PDPJ' || t.startsWith('TRT'); testado = t;
  fazer(ev.currentTarget, 'rotina', trt ? {nome: 'login_trt', trt: n} : {nome: 'login_eproc', tribunal: t});
});
let tirarAte = 0;
$('#ac-x').addEventListener('click', async ev => {   // dois cliques, sem janela de confirmação
  const b = ev.currentTarget, t = $('#ac-t').value;
  if (Date.now() > tirarAte) { tirarAte = Date.now() + 5000; b.textContent = `Confirmar: remover ${NOME[t] || t}`; setTimeout(() => { b.textContent = 'Remover'; }, 5000); return; }
  tirarAte = 0; b.textContent = 'Remover'; if (await fazer(b, 'acesso-apagar', {tribunal: t})) { limparAcesso(); dizer(b, `${NOME[t] || t}: removido. Volta a usar a senha do PJe.`, true); }
});
$('#ac-chave').addEventListener('click', () => { const f = $('#f-chave'); f.hidden = !f.hidden; $('#ac-chave').setAttribute('aria-expanded', !f.hidden); if (!f.hidden) $('#ch').focus(); });
enviar('#f-chave', async b => {
  const r = await fazer(b, 'chave', {chave: $('#ch').value, tribunal: $('#ac-t').value});
  if (r) { $('#ch').value = ''; $('#f-chave').hidden = true; $('#ac-chave').setAttribute('aria-expanded', false); $('#qr-res').replaceChildren(); mostrarQr(r); }
});
enviar('#f-pastas', b => fazer(b, 'config', {pasta_processos: $('#pp').value, pasta_pautas: $('#pa').value}, 'Guardado.'));
$$('[data-pasta]').forEach(b => b.addEventListener('click', async () => { const r = await fazer(b, 'pasta'); if (r && r.pasta) $('#' + b.dataset.pasta).value = r.pasta; }));
$$('[data-liga]').forEach(i => i.addEventListener('change', async () => {
  const v = i.checked; i.checked = await fazer(i, 'config', {[i.dataset.liga]: v}, v ? 'Ligado.' : 'Desligado.') ? v : !v;   // se não guardou, a caixa volta
}));
$$('[data-rotina]').forEach(f => f.addEventListener('submit', ev => {
  ev.preventDefault();
  const quem = ev.submitter || f.querySelector('.on'), d = {nome: quem.dataset.nome || f.dataset.rotina};
  [...f.elements].forEach(e => { if (e.name) d[e.name] = e.type === 'checkbox' ? e.checked : e.value; });
  fazer(quem, 'rotina', d, d.nome === 'pauta' ? '' : 'Na fila. Acompanhe em Ao vivo.');
}));
const RITMO = [['r-pje', 'pje_juntos'], ['r-ler', 'leituras'], ['r-lim', 'limite_tribunal'], ['r-lote', 'lote_por_noite']];
enviar('#f-ritmo', b => fazer(b, 'config', Object.fromEntries(RITMO.map(([id, k]) => [k, $('#' + id).value])), 'Guardado.'));
const ACOES = {
  tribunais: b => fazer(b, 'tribunais'),
  importar: async b => { if (await fazer(b, 'importar')) { encher(); config(); } },
  'trts-todos': () => $$('#k-trts input').forEach(i => { i.checked = true; }), 'trts-nenhum': () => $$('#k-trts input').forEach(i => { i.checked = false; }),
  'salvar-tribunais': b => fazer(b, 'config', {trts: marcados('#k-trts').map(Number), eproc: marcados('#k-eproc'), pje2: marcados('#k-pje2')}, 'Guardado.'),
  astrea: b => fazer(b, 'rotina', {nome: 'astrea'}), claude: b => fazer(b, 'claude'), 'claude-login': b => fazer(b, 'claude-login', {}, 'Termine o login na janela que abriu e clique em Verificar de novo.'),
  'ver-codigos': verCodigos,
};
$$('[data-acao]').forEach(b => b.addEventListener('click', () => ACOES[b.dataset.acao](b)));
let apagarAte = 0;
$('#b-apagar').addEventListener('click', async ev => {   // dois cliques, sem janela de confirmação
  const b = ev.currentTarget;
  if (Date.now() > apagarAte) { apagarAte = Date.now() + 6000; b.textContent = 'Clique de novo para confirmar'; setTimeout(() => { b.textContent = 'Remover acesso'; }, 6000); return; }
  apagarAte = 0; b.textContent = 'Remover acesso'; await fazer(b, 'apagar-acesso', {}, 'Acesso removido.');
});

$('#b-encerrar').addEventListener('click', async ev => {
  const b = ev.currentTarget;
  if (await fazer(b, 'encerrar', {}, 'Encerrando. O ONO termina o que está rodando e fecha. Pode fechar esta janela.')) b.disabled = true;
});

/* Autenticador */
async function verCodigos(b) {
  clearTimeout(relogio);
  try {
    const r = await api('codigos', {});
    codigosAgora = {}; r.codigos.forEach(c => { const t = c.tribunal.split('-')[0]; codigosAgora[t] = codigosAgora[t] || c.codigo; });
    b.textContent = r.codigos.length ? 'compare com o aplicativo' : 'nenhum código guardado'; acessos();
    relogio = setTimeout(() => { codigosAgora = {}; b.textContent = 'ver códigos de agora'; acessos(); }, r.codigos.length ? 30000 - Date.now() % 30000 : 3000);
  } catch (e) { $('#qr-erro').textContent = e.message; }
}
function mostrarQr(r) {
  const el = $('#qr-res');
  r.guardadas.forEach(g => el.append(h('div', {class: 'item'}, h('span', {}, `${NOME[g.tribunal] || g.tribunal}: guardado. Código de agora:`), h('span', {class: 'cod'}, g.codigo))));
  (r.perguntas || []).forEach(p => {
    const sel = h('select', {class: 'pl', 'aria-label': 'Tribunal desta conta'}, h('option', {value: ''}, 'De qual tribunal é?'), E.listas.destinos.map(d => h('option', {value: d}, NOME[d] || d)));
    if (E.listas.destinos.includes($('#ac-t').value)) sel.value = $('#ac-t').value;   // já sugere o tribunal que está na tela
    const item = h('div', {class: 'item'}, h('span', {}, p.rotulo), sel, h('button', {class: 'pl on', type: 'button', onclick: async () => {
      $('#qr-erro').textContent = '';
      try { const x = await api('qr-atribuir', {id: p.id, tribunal: sel.value}); item.remove(); mostrarQr(x); await atualizar(); } catch (e) { $('#qr-erro').textContent = e.message; }
    }}, 'Guardar'));
    el.append(item);
  });
  if (r.ignoradas) el.append(h('p', {class: 'c pq'}, `${r.ignoradas} conta(s) que não são de tribunal foram ignoradas e não foram guardadas.`));
}
async function lerQr(arquivos) {
  const erro = $('#qr-erro'); erro.textContent = ''; $('#qr-res').replaceChildren();
  for (const a of arquivos) {
    if (!a.type.startsWith('image/')) { erro.textContent = 'Envie uma imagem, em PNG ou JPG.'; continue; }
    if (a.size > 15e6) { erro.textContent = 'A imagem é grande demais. Recorte só o QR code.'; continue; }
    const dados = await new Promise(ok => { const l = new FileReader(); l.onload = () => ok(l.result); l.readAsDataURL(a); });
    try { mostrarQr(await api('qr', {imagem: dados})); } catch (e) { erro.textContent = e.message; }
  }
  $('#qr').value = ''; await atualizar();
}
$('#qr').addEventListener('change', ev => lerQr([...ev.target.files]));
const solta = $('#c-acesso');
['dragover', 'dragleave', 'drop'].forEach(t => solta.addEventListener(t, ev => { ev.preventDefault(); solta.classList.toggle('em', t === 'dragover'); if (t === 'drop') lerQr([...ev.dataTransfer.files]); }));
document.addEventListener('paste', ev => { const f = [...ev.clipboardData.files]; if (aba === 'acessos' && f.length) { ev.preventDefault(); lerQr(f); } });

const dia = n => { const d = new Date(); d.setDate(d.getDate() + n); return d.toLocaleDateString('sv-SE'); };
$('#p-ini').value = dia(0); $('#p-fim').value = dia(7);

/* ícones lucide-static 1.94.0 (licença ISC), os mesmos da Liz */
const ICONES = Object.fromEntries(Object.entries({x: '<path d="M18 6 6 18"/><path d="m6 6 12 12"/>', procurar: '<path d="m21 21-4.34-4.34"/><circle cx="11" cy="11" r="8"/>', pauta: '<path d="M16 2v3"/><path d="M21 10.69V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h7.25"/><path d="m22 21-1.875-1.875"/><path d="M3 9h18"/><path d="M8 2v3"/><circle cx="18" cy="17" r="3"/>', girar: '<path d="M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8"/><path d="M21 3v5h-5"/><path d="M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16"/><path d="M8 16H3v5"/>', agenda: '<path d="M8 2v3"/><path d="M16 2v3"/><rect x="3" y="3" width="18" height="18" rx="2"/><path d="M3 9h18"/>', sino: '<path d="M10.268 21a2 2 0 0 0 3.464 0"/><path d="M3.262 15.326A1 1 0 0 0 4 17h16a1 1 0 0 0 .74-1.673C19.41 13.956 18 12.499 18 8A6 6 0 0 0 6 8c0 4.499-1.411 5.956-2.738 7.326"/>', lista: '<path d="M3 5h.01"/><path d="M3 12h.01"/><path d="M3 19h.01"/><path d="M8 5h13"/><path d="M8 12h13"/><path d="M8 19h13"/>', entrar: '<path d="m10 17 5-5-5-5"/><path d="M15 12H3"/><path d="M15 3h4a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-4"/>', lixo: '<path d="M10 11v6"/><path d="M14 11v6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6"/><path d="M3 6h18"/><path d="M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>', qr: '<rect width="5" height="5" x="3" y="3" rx="1"/><rect width="5" height="5" x="16" y="3" rx="1"/><rect width="5" height="5" x="3" y="16" rx="1"/><path d="M21 16h-3a2 2 0 0 0-2 2v3"/><path d="M21 21v.01"/><path d="M12 7v3a2 2 0 0 1-2 2H7"/><path d="M3 12h.01"/><path d="M12 3h.01"/><path d="M12 16v.01"/><path d="M16 12h1"/><path d="M21 12v.01"/><path d="M12 21v-1"/>', chave: '<path d="M2.586 17.414A2 2 0 0 0 2 18.828V21a1 1 0 0 0 1 1h3a1 1 0 0 0 1-1v-1a1 1 0 0 1 1-1h1a1 1 0 0 0 1-1v-1a1 1 0 0 1 1-1h.172a2 2 0 0 0 1.414-.586l.814-.814a6.5 6.5 0 1 0-4-4z"/><circle cx="16.5" cy="7.5" r=".5" fill="currentColor"/>', pasta: '<path d="M20 20a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.9a2 2 0 0 1-1.69-.9L9.6 3.9A2 2 0 0 0 7.93 3H4a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2Z"/>', copiar: '<rect width="14" height="14" x="8" y="8" rx="2" ry="2"/><path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2"/>', enviar: '<path d="M10.03 15.76a3 3 0 0 0-1.8-1.8l-5.71-2.08a1 1 0 0 1 .1-1.8l17-7a1 1 0 0 1 1.3 1.3l-7 17a1 1 0 0 1-1.86-.04z"/><path d="M20.7 3.3 9.34 14.66"/>', pdf: '<path d="M6 22a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h8a2.4 2.4 0 0 1 1.704.706l3.588 3.588A2.4 2.4 0 0 1 20 8v12a2 2 0 0 1-2 2z"/><path d="M14 2v5a1 1 0 0 0 1 1h5"/><path d="M10 9H8"/><path d="M16 13H8"/><path d="M16 17H8"/>', perguntar: '<path d="M2.992 16.342a2 2 0 0 1 .094 1.167l-1.065 3.29a1 1 0 0 0 1.236 1.168l3.413-.998a2 2 0 0 1 1.099.092 10 10 0 1 0-4.777-4.719"/>', abrir: '<path d="m6 9 6 6 6-6"/>', fechar: '<path d="m18 15-6-6-6 6"/>', ajustes: '<path d="M9.671 4.136a2.34 2.34 0 0 1 4.659 0 2.34 2.34 0 0 0 3.319 1.915 2.34 2.34 0 0 1 2.33 4.033 2.34 2.34 0 0 0 0 3.831 2.34 2.34 0 0 1-2.33 4.033 2.34 2.34 0 0 0-3.319 1.915 2.34 2.34 0 0 1-4.659 0 2.34 2.34 0 0 0-3.32-1.915 2.34 2.34 0 0 1-2.33-4.033 2.34 2.34 0 0 0 0-3.831A2.34 2.34 0 0 1 6.35 6.051a2.34 2.34 0 0 0 3.319-1.915"/><circle cx="12" cy="12" r="3"/>', tv: '<rect width="20" height="14" x="2" y="3" rx="2"/><line x1="8" x2="16" y1="21" y2="21"/><line x1="12" x2="12" y1="17" y2="21"/>', tomada: '<path d="M12 22v-5"/><path d="M15 8V2"/><path d="M17 8a1 1 0 0 1 1 1v4a4 4 0 0 1-4 4h-4a4 4 0 0 1-4-4V9a1 1 0 0 1 1-1z"/><path d="M9 8V2"/>', espera: '<path d="M21 12a9 9 0 1 1-6.219-8.56"/>', todos: '<path d="M12.83 2.18a2 2 0 0 0-1.66 0L2.6 6.08a1 1 0 0 0 0 1.83l8.58 3.91a2 2 0 0 0 1.66 0l8.58-3.9a1 1 0 0 0 0-1.83z"/><path d="M2 12a1 1 0 0 0 .58.91l8.6 3.91a2 2 0 0 0 1.65 0l8.58-3.9A1 1 0 0 0 22 12"/><path d="M2 17a1 1 0 0 0 .58.91l8.6 3.91a2 2 0 0 0 1.65 0l8.58-3.9A1 1 0 0 0 22 17"/>', voce: '<path d="M18 11V6a2 2 0 0 0-2-2 2 2 0 0 0-2 2"/><path d="M14 10V4a2 2 0 0 0-2-2 2 2 0 0 0-2 2v2"/><path d="M10 10.5V6a2 2 0 0 0-2-2 2 2 0 0 0-2 2v8"/><path d="M18 8a2 2 0 1 1 4 0v6a8 8 0 0 1-8 8h-2c-2.8 0-4.5-.86-5.99-2.34l-3.6-3.6a2 2 0 0 1 2.83-2.82L7 15"/>', fecharbarra: '<rect width="18" height="18" x="3" y="3" rx="2"/><path d="M15 3v18"/><path d="m8 9 3 3-3 3"/>', baixar: '<path d="M12 15V3"/><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="m7 10 5 5 5-5"/>', certo: '<path d="M20 6 9 17l-5-5"/>', contraste: '<circle cx="12" cy="12" r="10"/><path d="M12 18a6 6 0 0 0 0-12z"/>',
  sol: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2m-7.07-17.07 1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/>',
  lua: '<path d="M20.985 12.486a9 9 0 1 1-9.473-9.472c.405-.022.617.46.402.803a6 6 0 0 0 8.268 8.268c.344-.215.825-.004.803.401"/>'})
  .map(([k, v]) => [k, `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${v}</svg>`]));
const temaAgora = () => document.documentElement.dataset.luz || document.documentElement.dataset.tema || '';
function mostrarTema() {
  const i = TEMAS.findIndex(t => t[0] === temaAgora()), prox = TEMAS[(i + 1) % TEMAS.length];
  $('#tema-t').textContent = TEMAS[i][1]; $('#tema-i').innerHTML = ICONES[TEMAS[i][0] ? /claro$/.test(TEMAS[i][0]) ? 'sol' : 'lua' : 'contraste']; $('#tema').title = `Tema ${TEMAS[i][1]}. Tocar para o tema ${prox[1]}`;
  return prox;
}
$('#tema').addEventListener('click', () => {
  const muda = () => { aplicarTema(mostrarTema()[0], true); mostrarTema(); Caras.trocouTema(); };
  if (document.startViewTransition && !calmo()) document.startViewTransition(muda); else muda();   // um tema se dissolve no outro
});
mostrarTema();

/* ---------------------------------------------------------------- ao vivo: o ONO, a página do tribunal e o que está acontecendo */
let pedia = false, grande = false, cena = '', escolhido = 0, foco = 1;
const NAV = {};   // um por navegador: a janelinha dele e o último quadro que chegou
$('#av-ono').append((o => { o.removeAttribute('id'); o.removeAttribute('width'); o.removeAttribute('height'); return o; })($('#oculos').cloneNode(true)));
$('.grade').append(...Array.from({length: 20}, (_, n) => { const c = h('i', {}); c.style.setProperty('--n', n); return c; }));
const QUEM = new Proxy({}, {get: (_, q) => q.startsWith('claude') ? 'Claude' : 'Navegador ' + (q.replace(/\D/g, '') || 1)}), VOLTA = ['ler', 'docs', 'planilha'];   // nestas, a informação vem do site para o ONO
function ampliar(sim) {   // a janela cresce do lugar em que está
  const j = $('#av-jan'), a = j.getBoundingClientRect(); $('#av').classList.toggle('grande', sim);
  const b = j.getBoundingClientRect();
  if (a.width && b.width && Math.abs(a.width - b.width) > 1 && !calmo()) j.animate([{transform: `translate(${a.left - b.left}px,${a.top - b.top}px) scale(${a.width / b.width})`}, {transform: 'none'}], {duration: 400, easing: CURVA.anda});
}
function navegadorEmFoco() {   // quem espera a pessoa; senão o que ela escolheu; senão fica no mesmo enquanto ele trabalha
  const l = E.agora.navegadores, viva = [...E.vivo.ativas].reverse().map(v => l.find(x => x.quem === v.quem)).find(Boolean);
  return l.find(x => x.precisa && x.tela) || l.find(x => x.n === escolhido) || l.find(x => x.n === foco && (x.rodando || x.usando)) || viva || l[0];
}
function navegadores(f) {
  const l = E.agora.navegadores, lendo = E.vivo.ativas.filter(v => v.quem.startsWith('claude')).length, n = l.filter(x => x.rodando || x.usando).length;
  $('#navs-t').textContent = (n ? `${n} de ${l.length} trabalhando` : 'Todos livres') + (lendo ? ` · Claude em ${lendo} ${lendo > 1 ? 'pedidos' : 'pedido'}` : '');
  l.forEach(x => {
    let v = NAV[x.n];
    if (!v) {
      const img = h('img', {alt: '', draggable: 'false'}), site = h('span', {}), ponto = h('i', {}), t = h('span', {}), d = h('span', {class: 'c'});
      const b = h('button', {class: 'nv', type: 'button', onclick: () => { escolhido = escolhido === x.n ? 0 : x.n; foco = escolhido || foco; tribunal(); }}, h('span', {class: 'av-bar'}, ponto, h('i', {}), h('i', {}), site),
        h('span', {class: 'nv-q'}, h('span', {class: 'lin'}), h('span', {class: 'lin'}), h('span', {class: 'lin'}), img), h('span', {class: 'nv-t'}, t, d));
      v = NAV[x.n] = {b, img, site, ponto, t, d, url: '', nome: '', olha: false, corre: false}; $('#navs').append(b);
    }
    const viva = E.vivo.ativas.find(q => q.quem === x.quem), on = x.rodando || x.usando;
    v.b.hidden = x.n > 3 && !on && x.n !== f.n;   // os outros só aparecem quando trabalham
    v.b.classList.toggle('on', on); v.ponto.classList.toggle('ativo', on); v.b.setAttribute('aria-pressed', x.n === f.n);
    v.t.textContent = QUEM[x.quem] + (viva && viva.sobre ? ' · ' + viva.sobre : ''); v.d.textContent = x.precisa ? 'Espera você: ' + x.precisa : viva ? viva.texto.replace(/^[\d.-]{20,}:\s*/, '').replace(/^./, c => c.toUpperCase()) : on ? 'Terminando' : 'Livre'; v.b.title = v.t.textContent + '\n' + v.d.textContent;
    v.site.textContent = x.tela ? v.nome || 'Abrindo a página' : '';
    v.olha = x.tela && aba === 'aovivo'; if (v.olha) assistir(x.n);
  });
}
function mostrarQuadro() {   // a janela grande usa a mesma imagem da janelinha escolhida
  const v = NAV[foco], img = $('#trib-i'); if (!v) return;
  if (v.url) { if (img.src !== v.url) img.src = v.url; img.alt = 'Imagem de ' + (v.nome || 'uma página em branco'); } else img.removeAttribute('src');
}
function tribunal() {
  const f = navegadorEmFoco(), a = f; foco = f.n;
  const sua = !!(a.tela && a.precisa), q = $('#trib-q'), chegou = sua && !pedia;
  pedia = sua;
  // quando o site precisa da pessoa, a tela Ao vivo abre sozinha, menos se ela estiver escrevendo em outro lugar
  if (chegou && aba !== 'aovivo' && !document.activeElement.matches('input,textarea')) return ir('aovivo');
  navegadores(f);
  if (aba !== 'aovivo') return;
  mostrarQuadro(); Caras.filme();
  const ativa = E.vivo.ativas.find(v => v.quem === f.quem) || (escolhido ? null : E.vivo.ativas[E.vivo.ativas.length - 1]), nova = sua ? 'entrar' : ativa ? ativa.cena : 'calma';
  $('#av').classList.toggle('calma', !ativa); $('#av').classList.toggle('volta', VOLTA.includes(nova));
  $('#av-sobre').textContent = ativa ? ativa.sobre || QUEM[ativa.quem] : 'Nada em andamento';
  if (nova !== cena) { cena = nova; $$('.av-c').forEach(c => c.classList.toggle('on', c.dataset.c === cena)); }
  $('#trib-t').hidden = !sua; $('#trib-t').textContent = sua ? a.precisa : ''; $('#trib-d').hidden = !sua;
  q.classList.toggle('sua', sua); q.classList.toggle('site', a.tela && (sua || grande || ['entrar', 'ler'].includes(cena)));
  if (sua) q.tabIndex = 0; else q.removeAttribute('tabindex');
  const abre = a.tela && (sua || grande); if ($('#av').classList.contains('grande') !== abre) ampliar(abre);
  $('#trib-b').hidden = !a.tela || sua; $('#trib-b').textContent = grande ? 'reduzir' : 'ampliar'; $('#trib-b').setAttribute('aria-pressed', grande);
  $('#av-site').textContent = a.tela ? NAV[f.n].nome || 'Abrindo a página' : ativa ? QUEM[ativa.quem] : 'O navegador abre aqui quando houver trabalho';
  const p = ativa && ativa.parte; $('#av-p').classList.toggle('on', p != null); $('#av-p i').style.setProperty('--p', p || 0); $('#av-p').setAttribute('aria-valuenow', Math.round((p || 0) * 100));
  terminal();
}
/* A linha de agora é digitada; se só o contador mudou, continua de onde o texto ainda é igual. */
let digita = {id: null, texto: '', k: 0, relogio: 0}, terminalAntes = '';
function terminal() {
  const v = E.vivo, t = $('#av-term'), marca = JSON.stringify(v);
  if (marca === terminalAntes && t.children.length) return;
  terminalAntes = marca;
  const embaixo = t.scrollHeight - t.scrollTop - t.clientHeight < 24;   // quem subiu para ler não é puxado de volta
  let sobre = ''; const linha = (x, cl) => { const s = x.sobre !== sobre && x.sobre; sobre = x.sobre; return h('div', {class: 'ln ' + cl}, h('span', {}, x.quando.slice(11)), h('span', {class: 'p'}, '>'), h('span', {class: 't'}, x.texto, s && h('span', {class: 'cv'}, ' · ' + s))); };   // o assunto só aparece quando muda
  t.replaceChildren(...v.recentes.map(x => linha(x, x.falha ? 'fl' : '')), ...v.ativas.map(x => linha(x, 'atual')));
  const x = v.ativas[v.ativas.length - 1];
  if (!x) { t.append(h('div', {class: 'ln'}, h('span', {}), h('span', {class: 'p'}, '>'), h('span', {class: 't'}, v.recentes.length ? 'Esperando o próximo pedido' : 'Nada em andamento. Peça algo em Consultar ou em Rotinas e acompanhe aqui.', h('span', {class: 'cur'})))); digita.id = null; }
  else {
    let k = 0;
    if (digita.id === x.id) while (k < digita.k && x.texto[k] === digita.texto[k]) k++;
    digita = {...digita, id: x.id, texto: x.texto, k: calmo() ? x.texto.length : k}; digitar();
  }
  if (embaixo) t.scrollTop = t.scrollHeight;
}
function digitar() {
  clearTimeout(digita.relogio);
  const t = $('#av-term .ln:last-child .t');
  if (!t || digita.id == null) return;
  t.replaceChildren(digita.texto.slice(0, digita.k), h('span', {class: 'cur'}));
  if (digita.k < digita.texto.length) { digita.k++; digita.relogio = setTimeout(digitar, 18); }
}
async function assistir(n) {
  const v = NAV[n];
  if (v.corre) return;
  v.corre = true; let quadro = 0;
  while (v.olha) {
    try {
      const r = await fetch(`/api/tela?nav=${n}&n=${quadro}`, {headers: {'X-ONO-Chave': CHAVE}});
      if (r.status !== 200) { await new Promise(ok => setTimeout(ok, 400)); continue; }
      const k = +r.headers.get('X-Quadro'), novo = k !== quadro; quadro = k;
      if (!novo) continue;
      const velho = v.url; v.url = URL.createObjectURL(await r.blob()); v.nome = r.headers.get('X-Site') || ''; v.img.src = v.url;
      v.site.textContent = v.nome || 'Abrindo a página';
      if (foco === n) { mostrarQuadro(); $('#av-site').textContent = v.nome || 'Abrindo a página'; }
      if (velho) URL.revokeObjectURL(velho);
    } catch { await new Promise(ok => setTimeout(ok, 1000)); }
  }
  if (v.url) URL.revokeObjectURL(v.url);
  v.url = v.nome = ''; v.img.removeAttribute('src'); if (foco === n) mostrarQuadro();
  v.corre = false;
}
$('#trib-b').addEventListener('click', () => { grande = !grande; tribunal(); });
let vez = Promise.resolve();   // um gesto por vez, na ordem em que a pessoa fez
const gesto = d => { if (pedia) vez = vez.then(() => api('tela', {...d, nav: foco})).catch(() => {}); };
const lugar = ev => { const r = $('#trib-i').getBoundingClientRect(); return {x: (ev.clientX - r.left) / r.width, y: (ev.clientY - r.top) / r.height}; };
$('#trib-q').addEventListener('click', ev => { $('#trib-q').focus({preventScroll: true}); gesto({tipo: 'clique', ...lugar(ev)}); });
$('#trib-q').addEventListener('wheel', ev => { if (pedia) { ev.preventDefault(); gesto({tipo: 'rolar', ...lugar(ev), dy: ev.deltaY}); } }, {passive: false});
$('#trib-q').addEventListener('paste', ev => { ev.preventDefault(); ev.stopPropagation(); gesto({tipo: 'texto', texto: ev.clipboardData.getData('text')}); });
$('#trib-q').addEventListener('keydown', ev => {
  if (!pedia || ev.isComposing || ev.key === 'Dead' || ev.metaKey) return;
  if (ev.key === 'Escape') return $('#abas .on').focus();
  if (ev.ctrlKey && !ev.altKey) { if (ev.key.toLowerCase() === 'a') { ev.preventDefault(); gesto({tipo: 'tecla', tecla: 'Control+a'}); } return; }   // Ctrl+V chega como colar
  if (ev.key.length === 1) { ev.preventDefault(); gesto({tipo: 'texto', texto: ev.key}); }
  else if (['Enter', 'Tab', 'Backspace', 'Delete', 'ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown', 'Home', 'End', 'PageUp', 'PageDown'].includes(ev.key)) {
    ev.preventDefault(); gesto({tipo: 'tecla', tecla: (ev.shiftKey ? 'Shift+' : '') + ev.key});
  }
});

/* ---------------------------------------------------------------- avatar */
/* Lê como gente lê: o olhar pousa em cada palavra, salta para a seguinte e, no fim da linha, volta de uma vez para o começo da linha de baixo.
   São três linhas, e a última acaba antes, como num parágrafo. Enquanto pousa, ainda desliza um pouco, para nunca travar. O passeio cabe dentro da lente. */
const LEITURA = (() => {
  const POUSO = 230, SALTO = 190, VOLTA = 340, DESLIZE = .5, vao = 2 * 4.8 / 3, q = [];
  let t = 0;
  const marca = (x, y, easing) => q.push({t, transform: `translate(${x.toFixed(2)}px,${y}px)`, easing});
  [[-1.8, 4], [0, 4], [1.8, 3]].forEach(([y, palavras]) => {
    for (let i = 0; i < palavras; i++) {
      const x = -4.8 + i * vao, fim = i === palavras - 1;
      marca(x, y, 'linear'); t += POUSO;
      marca(x + (fim ? 0 : DESLIZE), y, 'cubic-bezier(.45,0,.25,1)'); t += fim ? VOLTA : SALTO;
    }
  });
  marca(-4.8, -1.8, 'linear');
  return {quadros: q.map(({t: em, ...k}) => ({...k, offset: em / t})), duracao: t};
})();
let olhos = [], passo = 1;
const ler = espera => { if (!calmo() && !Caras.nova()) olhos = $$('.oculos .olhar').map(o => o.animate(LEITURA.quadros, {duration: LEITURA.duracao, delay: espera, iterations: Infinity, fill: 'backwards'})); };
function ritmo(trabalhando) {   // trabalhando, lê mais depressa; o ritmo muda sem o olhar pular de lugar
  const novo = trabalhando ? 1.5 : 1;
  if (novo !== passo) { passo = novo; olhos.forEach(a => a.updatePlaybackRate(novo)); }
}

/* ---------------------------------------------------------------- abertura */
const inicio = Date.now(), corpo = document.body;
let aberto = false;
function medir() {   // onde o óculos fica grande e quanto a assinatura anda: tudo sai da posição final
  if (aberto) return;
  $('#assinatura').style.setProperty('--px', Math.round(2 * devicePixelRatio) / devicePixelRatio + 'px');
  const o = $('#oculos'), c = $('#cena').getBoundingClientRect(), a = $('#assinatura'), n = $('#ass-nucleo');
  o.style.transform = 'none'; const r = o.getBoundingClientRect(); o.style.transform = '';
  const x = r.left + r.width / 2, y = r.top + r.height / 2;
  const k = Math.min(c.width * .56 / 70, c.height * .4 / 28);
  corpo.style.setProperty('--grande', `translate(${c.width / 2 - x}px,${c.height / 2 - y}px) scale(${k})`);
  const ra = a.getBoundingClientRect(), rn = n.getBoundingClientRect(), nx = (rn.left + rn.width / 2 - ra.left) * a.offsetWidth / ra.width;
  a.style.setProperty('--nx', nx + 'px'); a.style.setProperty('--dx', a.offsetWidth / 2 - nx + 'px');
}
function revelar(direto) {
  if (aberto) return;
  aberto = true; removeEventListener('resize', medir);
  try { sessionStorage.setItem('ono-aberto', '1'); } catch { /* sem armazenamento: só repete a abertura */ }
  const cena = $('#cena');
  if (direto) { corpo.classList.remove('abrindo'); cena.remove(); return; }
  // O óculos e o nome já são os do canto: só voltam para casa, juntos, na mesma curva. Não há troca de peça no fim.
  const o = $('#oculos'), de = getComputedStyle(o).transform, voos = [['#ia-voa', '#h-ia'], ['.t5', '#h-n']].filter(v => $(v[1]).offsetWidth).map(([s, d]) => [$(s), $(d), $(s).getBoundingClientRect(), $(d).getBoundingClientRect()]);
  corpo.classList.remove('abrindo');
  const viagem = {duration: 850, easing: CURVA.viagem, fill: 'backwards'};
  o.animate([{transform: de}, {transform: 'none'}], viagem);
  voos.forEach(([sai, chega, a, b]) => {   // I.A e N sobem da assinatura no mesmo passo
    sai.style.visibility = 'hidden';
    chega.animate([{transform: `translate(${a.left - b.left}px,${a.top - b.top}px) scale(${a.width / b.width})`}, {transform: 'none'}], viagem);
  });
  // quando o N pousa, os dois O nascem encostados nele e abrem, um para cada lado, com a mesma medida: meia letra
  [['#h-o1', 50], ['#h-o2', -50]].forEach(([s, x]) => $(s).animate([{opacity: 0, transform: `translateX(${x}%) scale(.5)`}, {opacity: 1, transform: 'none'}], {duration: 600, delay: viagem.duration, easing: CURVA.entra, fill: 'backwards'}));
  const surge = (els, atraso, y, dur) => els.forEach((e, i) => e.animate([{opacity: 0, transform: `translateY(${y}px)`}, {opacity: 1, transform: 'none'}], {duration: dur, delay: atraso + i * 60, easing: CURVA.entra, fill: 'backwards'}));
  surge([$('#h-dp'), $('#situacao'), $('#versao'), $('#linha'), $('#tema')].filter(e => e.offsetWidth), 720, 0, 250);
  surge([$('#abas'), $('#aviso'), $('main')].filter(e => e.offsetWidth), 600, 16, 450);
  cena.animate([{opacity: 1}, {opacity: 0}], {duration: 350, fill: 'forwards'}).onfinish = () => cena.remove();
}
document.fonts.ready.then(() => { capsula(false); medir(); });
addEventListener('resize', () => capsula(false));
{ const nav = $('#abas'), pontas = () => { nav.style.setProperty('--fe', Math.min(24, nav.scrollLeft) + 'px'); nav.style.setProperty('--fd', Math.min(24, Math.max(0, nav.scrollWidth - nav.clientWidth - nav.scrollLeft)) + 'px'); };   // só esmaece o lado que tem mais abas
  nav.addEventListener('scroll', pontas, {passive: true}); new ResizeObserver(pontas).observe(nav); $$('#abas button').forEach(b => new ResizeObserver(pontas).observe(b)); pontas(); }
{ const o = new ResizeObserver(() => capsula(false)); $$('#abas button').forEach(b => o.observe(b)); }   // fonte, tema ou contador mudam a largura das abas
let jaViu = false;
try { jaViu = !!sessionStorage.getItem('ono-aberto'); } catch { /* idem */ }
if (jaViu || calmo()) { ler(0); revelar(true); }
else {
  medir(); ler(3500); addEventListener('resize', medir);
  atualizar().finally(() => setTimeout(revelar, Math.max(0, 6400 - (Date.now() - inicio))));
  ['keydown', 'pointerdown'].forEach(t => addEventListener(t, () => revelar(), {once: true}));   // quem tem pressa pula
}

atualizar();
let batida = 0;
setInterval(() => { if (batida++ % 2 || aba === 'aovivo') atualizar(); }, 1000);   // na tela Ao vivo, de segundo em segundo
