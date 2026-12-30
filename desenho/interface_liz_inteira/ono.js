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

/* O que a pessoa abriu, fechou ou escreveu dentro de um cartão fica guardado enquanto o programa está aberto. */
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
  const el = h('section', {class: 'pr' + (lido ? '' : ' fora')}, h('div', {class: 'pr-t'}, selo(s), h('strong', {}, v ? v.situacao : s === 'Arquivado' ? 'Arquivado' : lido ? 'Consultado' : 'Não consultado'), h('span', {class: 'num'}, c.processo)),
    h('div', {class: 'c'}, [ramo, contra && 'x ' + contra].filter(Boolean).join(' · ')));
  if (!v) { const f = falhou || (lido ? '' : c.situacao && 'No cadastro: ' + c.situacao); if (f) el.append(h('p', {class: 'c pq'}, f)); return el; }
  const fato = (t, d) => d && h('div', {}, h('span', {}, t), h('strong', {}, d));
  el.append(linhaDoTempo(v), h('p', {class: 'diz'}, v.texto), h('div', {class: 'fatos'}, fato('Quem precisa agir agora', v.quem), fato('Próximo passo esperado', v.proximo), fato('Data marcada', v.marcada)),
    h('p', {class: 'c pq'}, [v.ha, v.dep.replace(/\.$/, ''), 'conferido ' + quando(x.c) + ' no ONO'].filter(Boolean).join(' · ')), ...Linha.avisos(x).map(alerta));
  const sel = h('select', {class: 'pl', 'aria-label': 'Situação do processo'}, [...new Set(Linha.SITUACOES.map(s => s[2]))].map(g => h('optgroup', {label: g}, Linha.SITUACOES.filter(s => s[2] === g).map(([k, t]) => h('option', {value: k, ...(k === l.historico.at(-1).situacao ? {selected: true} : {})}, t)))));
  el.append(l.confirmada ? h('p', {class: 'c pq'}, 'Etapa confirmada por uma pessoa ' + quando(l.confirmada)) :
    dobra(p.id + 'cor' + c.processo, false, 'Etapa lida pelo Claude nos autos. Confirmar ou corrigir', h('div', {class: 'linha-b'}, sel, h('button', {class: 'pl on', type: 'button', onclick: ev => fazer(ev.currentTarget, 'linha', {id: p.id, processo: c.processo, situacao: sel.value})}, 'Confirmar etapa'), h('span', {class: 'erro', role: 'alert'}))));
  return el;
}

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
  return {caixa, botoes: [qual, perg, c].filter(Boolean)};
}
function copiar(t, oque, cl) { return h('button', {class: 'pl ' + (cl || ''), type: 'button', onclick: ev => { const b = ev.currentTarget; navigator.clipboard.writeText(oque()).then(() => { b.lastChild.textContent = 'Copiado'; setTimeout(() => { b.lastChild.textContent = t; }, 1500); }); }}, t); }

/* ---- a resposta: primeiro o que foi perguntado, depois os detalhes, um assunto por vez */
function resposta(p) {
  const r = p.resposta, blocos = r.secoes || [], el = [];
  const dir = texto(r.resposta); if (blocos.length) dir.classList.add('direta');
  el.push(dir, ...[r.revisar_advogado && 'Envolve decisão, valor ou prazo. Um advogado deve conferir antes de usar.', p.ressalva_busca, r.ressalva].filter(Boolean).map(alerta));
  if (p.processos.length) el.push(processos(p));
  blocos.forEach((s, n) => el.push(dobra(p.id + 's' + n, true, s.titulo, h('dl', {class: 'dl'}, s.itens.map(i => h('div', {}, h('dt', {}, i.rotulo), h('dd', {}, emLinha(i.texto), i.fonte && h('small', {}, i.fonte))))))));
  if (r.fontes.length) el.push(dobra(p.id + 'f', false, `De onde veio (${r.fontes.length})`,
    h('ol', {class: 'fontes'}, r.fontes.map(f => h('li', {}, [f.documento, f.id && 'Id ' + f.id, f.data, f.folha && 'folha ' + f.folha].filter(Boolean).join(', '))))));
  return el;
}
const emTexto = r => [r.resposta, ...(r.secoes || []).map(s => s.titulo.toUpperCase() + '\n' + s.itens.map(i => `${i.rotulo}: ${i.texto}`).join('\n'))].join('\n\n');

function cartaoPedido(p, fechado) {
  const r = p.resposta, cli = (p.candidatos || []).find(c => c.processo === p.processos[0]);
  const titulo = cli && cli.cliente || p.busca, el = h('article', {class: 'cd ped'}), pronto = p.etapa === 'pronto' && r, recolhido = pronto && fechado && !abertos.has(p.id);
  const l1 = pronto && (r.linhas || []).length === 1 && Linha.vista(praLinha(p, r.linhas[0]));
  el.append(h('div', {class: 'cab'}, h('h2', {}, titulo), h('span', {class: 'pl mot'}, p.pergunta), recolhido && l1 && selo(l1.selo), h('span', {class: 'quando'}, (p.etapa === 'pronto' ? '' : ETAPA[p.etapa] + ', ') + quando(p.criado))));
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
      if ((r.linhas || []).length) { const m = mensagem(p); el.append(h('div', {class: 'rot msg-t'}, 'Mensagem para o cliente'), m.caixa); acoes.append(...m.botoes); }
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
  const r = E.rotinas.find(r => r.nome === 'pauta'), viva = r && ['fila', 'rodando'].includes(r.estado), f = r && r.arquivos[0];
  $('#pauta-arq').replaceChildren(...(f ? [baixar(f, true)] : []));
  $('#pauta-r').replaceChildren(...(!r ? [] : viva ? [h('div', {class: 'linha-b'}, andando(r.texto || 'Esperando a vez'), botao('Cancelar', 'rotina-cancelar', {id: r.id}))]
    : f && baixados[f] ? [h('p', {class: 'c pq'}, 'Baixado em ' + baixados[f])] : r.texto === 'Pronto.' ? [] : [h('p', {class: 'c pq'}, r.texto)]));
}
function cartaoRotina(r) {
  const viva = ['fila', 'rodando'].includes(r.estado);
  return h('article', {}, h('div', {}, h('strong', {}, r.titulo), h('div', {class: 'c'}, quando(r.quando))),
    viva ? andando(r.texto || 'Esperando a vez') : h('p', {class: 'c'}, r.texto === 'Pronto.' ? EST[r.estado] : r.texto),
    h('div', {class: 'linha-b'}, r.arquivos.map(f => baixar(f)), viva && botao('Cancelar', 'rotina-cancelar', {id: r.id}), h('span', {class: 'erro', role: 'alert'})));
}

function pendencias() {
  const l = [];
  if (E.agora.precisa) l.push(h('article', {class: 'cd'}, h('strong', {}, 'O site está esperando você'), h('p', {}, E.agora.precisa),
    h('div', {class: 'linha-b'}, h('button', {class: 'pl on', onclick: () => ir('aovivo')}, 'Abrir Ao vivo'))));
  if (E.situacao.bloqueio) l.push(h('article', {class: 'cd'}, h('strong', {}, 'O login do PJe está suspenso'),
    h('p', {class: 'c'}, 'O PJe recusou a senha e o ONO parou de tentar, para não bloquear o seu acesso. Entre no site do PJe, acerte a senha e guarde a nova em Acessos.'),
    h('div', {class: 'linha-b'}, h('button', {class: 'pl on', onclick: () => ir('acessos')}, 'Abrir Acessos'),
      botao('A senha guardada está certa', 'liberar', {}), h('span', {class: 'erro', role: 'alert'}))));
  l.forEach(enfeitar);
  E.pedidos.filter(p => p.etapa === 'escolher' || (p.etapa === 'falhou' && !p.dispensado)).forEach(p => l.push(cartaoPedido(p)));
  return l;
}

/* ---------------------------------------------------------------- telas */
/* ---------------------------------------------------------------- topo e barra: o mesmo lugar de tudo na Liz */
const ICO = {'Pesquisar': 'procurar', 'Buscar pauta': 'pauta', 'Movimentações': 'girar', 'Audiências': 'agenda', 'Buscar novidades': 'sino', 'Montar relação': 'lista', 'Guardar': 'certo', 'Guardar chave': 'certo', 'Guardar tribunais': 'certo', 'Guardar pastas': 'certo',
  'Testar login': 'entrar', 'Remover': 'lixo', 'Remover acesso': 'lixo', 'Enviar QR code': 'qr', 'Digitar chave': 'chave', 'Escolher': 'pasta', 'Copiar configurações': 'copiar', 'Atualizar lista do Astrea': 'girar', 'Entrar na conta': 'entrar', 'Verificar de novo': 'girar',
  'Cancelar': 'x', 'Usar este': 'certo', 'Nenhum destes': 'x', 'Ver resposta': 'abrir', 'Recolher': 'fechar', 'Perguntar mais': 'perguntar', 'Copiar resposta': 'copiar', 'Copiar mensagem': 'copiar', 'Tentar de novo': 'girar', 'Dispensar': 'x', 'Confirmar etapa': 'certo',
  'Abrir Configurações': 'ajustes', 'Abrir Acessos': 'chave', 'Abrir Ao vivo': 'tv', 'A senha guardada está certa': 'certo', 'Enviar': 'enviar'};
const icone = n => { const i = h('span', {class: 'i', 'aria-hidden': 'true'}); i.innerHTML = ICONES[n]; return i; };
function enfeitar(el) {   // botão de ação leva o ícone no começo da cápsula; opção de escolha fica só com o texto
  el.querySelectorAll('button.pl,label.pl').forEach(b => { const t = b.textContent.trim(), n = ICO[t] || (t.startsWith('Abrir PDF') ? 'pdf' : t.startsWith('Consultar ') && b.classList.contains('on') ? 'todos' : ''); if (n && !b.querySelector('.i')) b.prepend(icone(n)); });
  return el;
}
let irPara = 'acessos', cxAntes = '';
function topo() {
  const v = E.situacao, viva = E.vivo.ativas[E.vivo.ativas.length - 1], hoje = new Date().toLocaleDateString('sv'), rot = E.rotinas.filter(r => ['fila', 'rodando'].includes(r.estado)), ped = E.pedidos.filter(p => ATIVOS.includes(p.etapa));
  const agora = rot.filter(r => r.estado === 'rodando').length + ped.filter(p => E.agora.navegador === p.id || E.agora.claude === p.id).length;
  const [est, txt, ic, onde] = E.agora.precisa ? ['ver', 'O site espera você', 'voce', 'aovivo'] : viva || agora ? ['tra', 'Trabalhando', 'espera', 'aovivo'] : v.bloqueio ? ['off', 'Login suspenso', 'tomada', 'precisa']
    : !v.pronto ? ['off', 'Falta o acesso', 'tomada', 'acessos'] : E.claude.instalado != null && !E.claude.login ? ['off', 'Falta o Claude', 'tomada', 'config'] : ['con', 'Pronto para consultar', 'certo', 'acessos'];
  irPara = onde;
  if (cxAntes !== txt) { cxAntes = txt; $('#situacao').dataset.v = est; $('#cx-t').textContent = txt; $('#cx-i').innerHTML = ICONES[ic]; $('#situacao').title = {aovivo: 'Abrir a aba Ao vivo', precisa: 'Ver o que precisa de você', acessos: 'Abrir a aba Acessos', config: 'Abrir as Configurações'}[onde]; }
  const ult = E.pedidos.map(p => p.resposta && p.resposta.consultadoEm || '').concat(E.rotinas.filter(r => r.estado === 'pronta').map(r => r.quando.replace(' ', 'T'))).sort().pop();
  const l = E.agora.precisa || aba === 'aovivo' ? '' : viva ? viva.texto : ult ? 'última consulta ' + (ult.startsWith(hoje) ? 'às ' + ult.slice(11, 16) : quando(ult)) : '';
  $('#linha').textContent = l; $('#linha').title = l;
  barra();
}
$('#situacao').addEventListener('click', () => ir(irPara));
let barraAntes = '', barraVistos = null;
function balao(p) {
  const r = p.resposta, m = h('div', {class: 'lc-m cl'}, h('span', {class: 'q'}, 'ONO')), ver = (t, a) => h('button', {class: 'lk', type: 'button', onclick: () => { if (a === 'historico' || a === 'consultar') abertos.add(p.id); ir(a); const c = $(`[data-tela="${a}"] [data-id="${p.id}"]`); if (c) c.scrollIntoView({block: 'start'}); if (innerWidth - 56 < 844) esconder(true); }}, t);
  if (ATIVOS.includes(p.etapa)) m.append(h('div', {}, p.andamento || ETAPA[p.etapa]), h('span', {class: 'lc-pensa'}, h('i'), h('i'), h('i')));
  else if (p.etapa === 'escolher') m.append(h('div', {}, `Achei ${p.candidatos.length === 1 ? '1 processo' : p.candidatos.length + ' processos'}. Escolha qual consultar.`), h('span', {class: 'extra'}, ver('Escolher', 'precisa')));
  else if (p.etapa === 'pronto' && r) m.append(h('div', {}, emLinha(r.resposta.length > 420 ? r.resposta.slice(0, 400).trimEnd() + '…' : r.resposta)), h('span', {class: 'extra'}, ver('Ver a resposta completa', 'historico')));
  else { m.classList.add('falha'); m.append(h('div', {}, p.motivo || ETAPA[p.etapa])); if (p.etapa === 'falhou') m.append(h('span', {class: 'extra'}, ver('Ver o que fazer', p.dispensado ? 'historico' : 'precisa'))); }
  return m;
}
function barra() {
  const hoje = new Date().toLocaleDateString('sv'), ps = E.pedidos.filter(p => p.criado.startsWith(hoje) || ATIVOS.includes(p.etapa)).slice(0, 20).reverse(), marca = JSON.stringify(ps), L = $('#lc-lista');
  const pensa = ps.some(p => ATIVOS.includes(p.etapa)) || E.agora.rodando; $$('.bon').forEach(b => b.classList.toggle('pensa', !!pensa));
  if (marca === barraAntes) return;
  barraAntes = marca;
  const fim = L.scrollHeight - L.scrollTop - L.clientHeight < 40, feitos = new Set(ps.filter(p => p.etapa === 'pronto').map(p => p.id)), acabou = barraVistos && [...feitos].some(i => !barraVistos.has(i)); barraVistos = feitos;
  L.replaceChildren(...(ps.length ? ps.flatMap(p => [h('div', {class: 'lc-m eu'}, h('span', {class: 'q'}, 'Você · ' + p.criado.slice(11, 16)), h('strong', {}, p.busca), h('div', {}, p.pergunta)), balao(p)])
    : [h('div', {class: 'lc-vazio'}, 'Nenhuma pergunta hoje. Escreva abaixo o cliente e o que você quer saber. A resposta aparece aqui e fica no Histórico.')]));
  if (acabou) { $$('.bon').forEach(b => { b.classList.add('feito'); setTimeout(() => b.classList.remove('feito'), 1300); }); if (corpoLc.contains('lc-oculta')) $('#lc-novo').hidden = false; }
  if (fim || acabou) L.scrollTop = L.scrollHeight;
}
const corpoLc = document.body.classList;
function esconder(v, foco) {
  corpoLc.toggle('lc-oculta', v);
  try { localStorage.setItem('ono-barra-oculta', v ? '1' : '0'); } catch { /* sem armazenamento: a barra só não lembra */ }
  if (!v) { $('#lc-novo').hidden = true; $('#lc-lista').scrollTop = 1e6; if (foco) $('#lc-busca').focus(); }
}
{ let v = '1'; try { v = localStorage.getItem('ono-barra-oculta') || '1'; } catch { /* idem */ } esconder(v === '1'); }
$('#lc-ocultar').addEventListener('click', () => { esconder(true); $('#lc-trilho').focus(); });
$('#lc-trilho').addEventListener('click', () => esconder(false, true));
$('#lc').addEventListener('keydown', ev => { if (ev.key === 'Escape') { esconder(true); $('#lc-trilho').focus(); } });
$('#lc-texto').addEventListener('keydown', ev => { if (ev.key === 'Enter' && !ev.shiftKey && !ev.isComposing) { ev.preventDefault(); $('#lc-form').requestSubmit(); } });
$('#lc-form').addEventListener('submit', async ev => {
  ev.preventDefault();
  const r = await fazer(ev.target.querySelector('.pl'), 'pedido', {busca: $('#lc-busca').value, pergunta: $('#lc-texto').value});
  if (r) { $('#lc-texto').value = ''; $('#lc-lista').scrollTop = 1e6; }   // o cliente fica, para perguntar mais
});

function trocar(alvo, nos, vazio) {
  const el = $(alvo);
  el.replaceChildren(...(nos.length ? nos : vazio ? [h('div', {class: 'vazio'}, vazio)] : []));
}
let antes = '';
function desenhar(forcar) {
  if (!E) return;
  const v = E.situacao, agora = JSON.stringify([aba, E.pedidos, E.rotinas, E.agora, E.vivo, v, E.claude, E.astrea, $('#filtro').value]);
  if (!forcar && agora === antes) return;
  antes = agora;
  const foco = document.activeElement, dentro = foco && foco.closest('.lista[id]') && foco.tagName === 'BUTTON' && foco.closest('#l-recentes,#l-historico,#l-precisa,#l-rotinas');
  const marca = dentro && [dentro.id, [...dentro.querySelectorAll('button')].indexOf(foco)];
  const pr = pendencias();
  $('#n-precisa').hidden = !pr.length; $('#n-precisa').textContent = pr.length;
  $('#versao').textContent = 'v' + E.versao;
  const topo = $('.topo');
  topo.classList.toggle('lendo', !!(E.agora.rodando || E.agora.navegador || E.agora.claude) && !E.agora.precisa);
  topo.classList.toggle('espera', !!(E.agora.precisa || pr.length) && !topo.classList.contains('lendo'));
  topo();
  tribunal();
  const av = (E.agora.tela && aba === 'aovivo' ? '' : E.agora.precisa) || (v.cofre ? '' : 'O Gerenciador de Credenciais do Windows não respondeu. Sem ele o ONO não consegue guardar a senha.');
  $('#aviso').hidden = !av; $('#aviso').textContent = av;
  if (aba === 'consultar') {
    const vivos = E.pedidos.filter(p => [...ATIVOS, 'escolher'].includes(p.etapa));
    trocar('#l-recentes', [...vivos, ...E.pedidos.filter(p => !vivos.includes(p)).slice(0, 5)].map((p, i) => cartao('r', p, i > 0)),
      'As respostas aparecem aqui.');
  }
  if (aba === 'rotinas') pauta();
  if (aba === 'rotinas') trocar('#l-rotinas', E.rotinas.filter(r => !r.nome.startsWith('login')).map(cartaoRotina), 'Nenhuma rotina executada ainda.');
  if (aba === 'precisa') trocar('#l-precisa', pr, 'Nada precisa de você agora.');
  if (aba === 'historico') {
    const f = $('#filtro').value.trim().toLowerCase();
    trocar('#l-historico', E.pedidos.filter(p => !f || JSON.stringify([p.busca, p.pergunta, p.processos, p.candidatos]).toLowerCase().includes(f)).map(p => cartao('h', p, true)),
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
  $('#u-infinitum').checked = c.usar_infinitum; $('#u-astrea').checked = c.usar_astrea;
  $('#pp').value = c.pasta_processos; $('#pa').value = c.pasta_pautas;
  formsCheios = true;
}
function config() {
  if (!formsCheios) encher();
  const s = E.situacao, cl = E.claude, a = E.astrea;
  $('#c-importar').hidden = !s.robo_antigo || !!s.cpf;
  acessos();
  estado('#e-busca', E.config.usar_infinitum || a.total, a.total ? `${a.total} processos do Astrea` : E.config.usar_infinitum ? 'Infinitum' : 'nenhum ligado');
  estado('#e-claude', cl.login, cl.instalado == null ? 'verificando' : !cl.instalado ? 'não instalado' : cl.login ? 'conectado' : 'sem login');
  $('#t-claude').textContent = cl.instalado === false ? 'Instale o Claude Code neste computador e clique em Verificar de novo.'
    : 'O ONO usa o Claude deste computador com a sua conta. Ele só lê a pasta do pedido e consulta o Infinitum. Não envia nem altera nada.';
  $('#b-claude').hidden = !cl.instalado || cl.login;
  const rot = n => E.rotinas.find(r => r.nome === n), fr = r => r ? (['fila', 'rodando'].includes(r.estado) ? r.texto || 'Na fila' : r.texto) : '';
  $('#r-astrea').textContent = fr(rot('astrea')) || (a.em ? 'Atualizada em ' + quando(a.em) : 'Ainda não carregada');
}

function ir(nova) {
  aba = nova;
  $$('[data-tela]').forEach(s => { s.hidden = s.dataset.tela !== nova; });
  $$('#abas button').forEach(b => { b.classList.toggle('on', b.dataset.aba === nova); b.setAttribute('aria-selected', b.dataset.aba === nova); });
  $('#tela').scrollTo(0, 0); desenhar(true);
}
let caiu = false;
async function atualizar() {
  try { E = await api('estado'); caiu = false; }
  catch (e) { if (!caiu) { caiu = true; $('#aviso').hidden = false; $('#aviso').textContent = e.message; antes = ''; } return; }
  if (!aba) ir(E.situacao.pronto ? 'consultar' : 'acessos'); else desenhar();
}

/* ---------------------------------------------------------------- eventos */
setTimeout(() => { enfeitar(document.body); $('#lc-ocultar').append(icone('fecharbarra')); });
$('#abas').addEventListener('click', ev => { const b = ev.target.closest('[data-aba]'); if (b) ir(b.dataset.aba); });
$('#filtro').addEventListener('input', () => desenhar());
[['Status', 'Qual é o status atual do processo?'], ['Última movimentação', 'Qual foi a última movimentação e o que ela significa?'],
 ['Resumo', 'Faça um resumo do processo: partes, pedidos, decisões, valores, situação atual e próximo passo.'],
 ['Próxima audiência', 'Há audiência ou perícia marcada? Informe data, hora e local ou link.'], ['Prazos', 'Há prazo em curso para o nosso cliente? Qual e até quando?']]
  .forEach(([t, p]) => $('#sugestoes').append(h('button', {class: 'pl', type: 'button', onclick: () => { $('#pergunta').value = p; $('#pergunta').focus(); }}, t)));

const enviar = (sel, f) => $(sel).addEventListener('submit', ev => { ev.preventDefault(); f(ev.submitter || ev.target.querySelector('.on'), ev.target); });
enviar('#f-pedido', async b => { const r = await fazer(b, 'pedido', {busca: $('#busca').value, pergunta: $('#pergunta').value}); if (r) { $('#busca').value = ''; $('#pergunta').value = ''; } });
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
  const linhas = L.map(x => h('button', {class: 'ac', type: 'button', 'data-ac': x.id, 'aria-current': String(x.id === a.id), title: 'Alterar'},
    h('strong', {}, NOME[x.id] || x.id), h('span', {class: 'c'}, x.usuario),
    h('span', {class: 'est' + (x.senha || (x.id !== 'PDPJ' && geral.senha) ? ' ok' : '')}, x.senha || x.id === 'PDPJ' ? 'senha' : 'senha do PJe'),
    codigosAgora[x.id] ? h('span', {class: 'cod'}, codigosAgora[x.id]) : h('span', {class: 'est' + (x.codigo ? ' ok' : '')}, 'código')));
  const novo = JSON.stringify([L, a.id, codigosAgora, geral.senha]), el = $('#l-acessos');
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
$$('[data-liga]').forEach(i => i.addEventListener('change', () => fazer(i, 'config', {[i.dataset.liga]: i.checked})));
$$('[data-rotina]').forEach(f => f.addEventListener('submit', ev => {
  ev.preventDefault();
  const quem = ev.submitter || f.querySelector('.on'), d = {nome: quem.dataset.nome || f.dataset.rotina};
  [...f.elements].forEach(e => { if (e.name) d[e.name] = e.type === 'checkbox' ? e.checked : e.value; });
  fazer(quem, 'rotina', d, d.nome === 'pauta' ? '' : 'Na fila. Acompanhe em Ao vivo.');
}));
const ACOES = {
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
function mostrarTema() {
  const i = TEMAS.findIndex(t => t[0] === (document.documentElement.dataset.tema || '')), prox = TEMAS[(i + 1) % TEMAS.length];
  $('#tema-t').textContent = TEMAS[i][1]; $('#tema-i').innerHTML = ICONES[i ? i % 2 ? 'sol' : 'lua' : 'contraste']; $('#tema').title = `Tema ${TEMAS[i][1]}. Tocar para o tema ${prox[1]}`;
  return prox;
}
$('#tema').addEventListener('click', () => { aplicarTema(mostrarTema()[0]); mostrarTema(); });
mostrarTema();

/* ---------------------------------------------------------------- ao vivo: o ONO, a página do tribunal e o que está acontecendo */
let olhando = false, pedia = false, quadro = 0, grande = false, cena = '';
$('#av-ono').append((o => { o.removeAttribute('id'); o.removeAttribute('width'); o.removeAttribute('height'); return o; })($('#oculos').cloneNode(true)));
$('.grade').append(...Array.from({length: 20}, (_, n) => { const c = h('i', {}); c.style.setProperty('--n', n); return c; }));
const QUEM = {navegador: 'Navegador do ONO', claude: 'Claude'}, VOLTA = ['ler', 'docs', 'planilha'];   // nestas, a informação vem do site para o ONO
function ampliar(sim) {   // a janela cresce do lugar em que está
  const j = $('#av-jan'), a = j.getBoundingClientRect(); $('#av').classList.toggle('grande', sim);
  const b = j.getBoundingClientRect();
  if (a.width && b.width && Math.abs(a.width - b.width) > 1 && !calmo()) j.animate([{transform: `translate(${a.left - b.left}px,${a.top - b.top}px) scale(${a.width / b.width})`}, {transform: 'none'}], {duration: 400, easing: CURVA.anda});
}
function tribunal() {
  const a = E.agora, sua = !!(a.tela && a.precisa), q = $('#trib-q'), chegou = sua && !pedia;
  pedia = sua;
  // quando o site precisa da pessoa, a tela Ao vivo abre sozinha, menos se ela estiver escrevendo em outro lugar
  if (chegou && aba !== 'aovivo' && !document.activeElement.matches('input,textarea')) return ir('aovivo');
  olhando = a.tela && aba === 'aovivo';
  if (aba !== 'aovivo') return;
  const ativa = E.vivo.ativas[E.vivo.ativas.length - 1], nova = sua ? 'entrar' : ativa ? ativa.cena : 'calma';
  $('#av').classList.toggle('calma', !ativa); $('#av').classList.toggle('volta', VOLTA.includes(nova));
  $('#av-sobre').textContent = ativa ? ativa.sobre || QUEM[ativa.quem] : 'Nada em andamento';
  if (nova !== cena) { cena = nova; $$('.av-c').forEach(c => c.classList.toggle('on', c.dataset.c === cena)); }
  $('#trib-t').hidden = !sua; $('#trib-t').textContent = sua ? a.precisa : ''; $('#trib-d').hidden = !sua;
  q.classList.toggle('sua', sua); q.classList.toggle('site', a.tela && (sua || grande || ['entrar', 'ler'].includes(cena)));
  if (sua) q.tabIndex = 0; else q.removeAttribute('tabindex');
  const abre = a.tela && (sua || grande); if ($('#av').classList.contains('grande') !== abre) ampliar(abre);
  $('#trib-b').hidden = !a.tela || sua; $('#trib-b').textContent = grande ? 'reduzir' : 'ampliar'; $('#trib-b').setAttribute('aria-pressed', grande);
  if (!a.tela) $('#av-site').textContent = ativa ? QUEM[ativa.quem] : 'O navegador abre aqui quando houver trabalho';
  const p = ativa && ativa.parte; $('#av-p').classList.toggle('on', p != null); $('#av-p i').style.setProperty('--p', p || 0); $('#av-p').setAttribute('aria-valuenow', Math.round((p || 0) * 100));
  terminal();
  if (olhando) assistir();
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
let assistindo = false;
async function assistir() {
  if (assistindo) return;
  assistindo = true; quadro = 0;
  const img = $('#trib-i');
  while (olhando) {
    try {
      const r = await fetch('/api/tela?n=' + quadro, {headers: {'X-ONO-Chave': CHAVE}});
      if (r.status !== 200) { await new Promise(ok => setTimeout(ok, 400)); continue; }
      const n = +r.headers.get('X-Quadro'), novo = n !== quadro; quadro = n;
      if (!novo) continue;
      const velho = img.src; img.src = URL.createObjectURL(await r.blob()); if (velho) URL.revokeObjectURL(velho);
      const site = r.headers.get('X-Site'); img.alt = 'Imagem de ' + (site || 'uma página em branco'); if (E.agora.tela) $('#av-site').textContent = site || 'Abrindo a página';
    } catch { await new Promise(ok => setTimeout(ok, 1000)); }
  }
  if (img.src) URL.revokeObjectURL(img.src);
  img.removeAttribute('src'); assistindo = false;
}
$('#trib-b').addEventListener('click', () => { grande = !grande; tribunal(); });
let vez = Promise.resolve();   // um gesto por vez, na ordem em que a pessoa fez
const gesto = d => { if (pedia) vez = vez.then(() => api('tela', d)).catch(() => {}); };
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

/* ---------------------------------------------------------------- abertura */
const inicio = Date.now();
let aberto = false;
function voarNome() {   // o "I.A" da assinatura sobe até o nome do programa, como na Liz
  const de = $('#ia-voa'), ate = $('#h-ia'), dp = $('#h-dp'), a = de.getBoundingClientRect();
  requestAnimationFrame(() => requestAnimationFrame(() => {
    const b = ate.getBoundingClientRect(), cs = getComputedStyle(ate);
    const c = h('span', {class: 'ia-voando'}, 'I.A');
    c.style.cssText = `left:${b.left}px;top:${b.top}px;font:${cs.font};color:${cs.color}`;
    ate.style.opacity = dp.style.opacity = '0'; document.body.append(c); de.style.opacity = '0';
    c.animate([{transform: `translate(${a.left - b.left}px,${a.top + a.height / 2 - b.top - b.height / 2}px)`}, {transform: 'none'}],
      {duration: 1400, delay: 150, easing: 'cubic-bezier(.45,0,.2,1)', fill: 'both'}).onfinish = () => {
      ate.style.opacity = ''; dp.style.transition = 'opacity .4s'; dp.style.opacity = ''; c.remove();
    };
  }));
}
function revelar(direto) {
  if (aberto) return;
  aberto = true; document.body.classList.remove('abrindo');
  try { sessionStorage.setItem('ono-aberto', '1'); } catch { /* sem armazenamento: só repete a abertura */ }
  if (direto) { $('#cena').remove(); return; }
  // o mergulho é no "O" da direita: a posição dele depende do tamanho da janela
  $('#cena').style.setProperty('--lx', 19.5 * 3.5 * Math.max(innerWidth / 640, innerHeight / 360) + 'px');
  document.body.classList.add('pronto'); voarNome();
  setTimeout(() => { $('#cena').remove(); document.body.classList.remove('pronto'); }, 2100);
}
let jaViu = false;
try { jaViu = !!sessionStorage.getItem('ono-aberto'); } catch { /* idem */ }
if (jaViu || matchMedia('(prefers-reduced-motion: reduce)').matches) revelar(true);
else {
  atualizar().finally(() => setTimeout(revelar, Math.max(0, 6400 - (Date.now() - inicio))));
  ['keydown', 'pointerdown'].forEach(t => addEventListener(t, () => revelar(), {once: true}));   // quem tem pressa pula
}

atualizar();
let batida = 0;
setInterval(() => { if (batida++ % 2 || aba === 'aovivo') atualizar(); }, 1000);   // na tela Ao vivo, de segundo em segundo
