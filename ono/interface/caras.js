'use strict';
/* Identidade nova (Claro e Escuro): três caras, conforme a aba. Edita-se aqui: não é gerado pelo montar.py.
   A, Autos: papel. Consultar, Precisa de você, Histórico e Configurações.
   B, Leitora: máquina de ler filme. Ao vivo, Acessos e Senhas.
   C, Linha: mapa de metrô. Rotinas e Tribunais.
   Nos outros cinco temas nada daqui aparece. Tudo o que a tela mostra vem do programa; o que ele não sabe fica como traço, sem texto inventado. */
const Caras = (() => {
  const CARA = {consultar: 'a', precisa: 'a', historico: 'a', config: 'a', aovivo: 'b', acessos: 'b', senhas: 'b', rotinas: 'c', tribunais: 'c'};
  const raiz = document.documentElement, nova = () => !!raiz.dataset.luz;
  const svg = (caixa, dentro, cl) => { const s = h('span', {class: 'dz ' + (cl || ''), 'aria-hidden': 'true'}); s.innerHTML = `<svg viewBox="${caixa}">${dentro}</svg>`; return s; };   // só desenho fixo daqui ou números
  const por = (el, t) => { if (el.textContent !== t) el.textContent = t; };

  /* ---- os símbolos de B e C. O de A são os óculos do ONO, que já estão no topo */
  const raios = (x, r0, r1) => [0, 120, 240].map(g => `<path class="raio" d="M${x} ${x - r0}V${x - r1}" transform="rotate(${g} ${x} ${x})"/>`).join('');
  const SIMB_B = '<rect class="cx-b" x="2" y="2" width="40" height="36" rx="8"/><path class="f" d="M7 14v9a3 3 0 0 0 3 3h7M37 14v9a3 3 0 0 1-3 3h-7"/><rect class="j" x="17" y="21" width="10" height="10" rx="1.5"/><circle class="r" cx="13" cy="14" r="6"/><path class="r" d="M13 14v-6"/><circle class="r" cx="31" cy="14" r="6"/><path class="r" d="M31 14v-6"/>';
  const SIMB_C = '<path class="t" d="M11 28L33 12"/><circle class="e" cx="11" cy="28" r="7"/><circle class="e" cx="33" cy="12" r="7"/>';
  const CARRETEL = `<circle class="prato" cx="48" cy="48" r="46"/><circle class="rolo" cx="48" cy="48" r="30"/><g class="gira">${raios(48, 18, 38)}</g><circle class="miolo" cx="48" cy="48" r="9"/>`;
  const PEQUENO = `<circle class="aro" cx="16" cy="16" r="13"/><circle class="rolo" cx="16" cy="16" r="7.5"/><path class="pausa" d="M12.5 11v10M19.5 11v10"/>`;

  /* ---- trocar de cara */
  function vestir(aba) {
    if (!nova()) return;
    const s = document.getElementById('simbolo');
    if (!s.children.length) s.append(svg('0 0 44 40', SIMB_B, 'sb'), svg('0 0 44 40', SIMB_C, 'sc'));
    raiz.dataset.cara = CARA[aba] || 'a';
  }
  /* passagem suave e curta: uma cara some enquanto a outra aparece. Dentro da mesma cara, a tela desliza como sempre */
  function passar(para) {
    if (!nova() || CARA[para] === CARA[aba] || calmo() || !document.startViewTransition) return ir(para);
    document.startViewTransition(() => ir(para, true));
  }
  function trocouTema() {
    if (nova()) { olhos.forEach(a => a.cancel()); olhos = []; } else if (!olhos.length) ler(0);   // na identidade nova os olhos ficam parados, com a estrela no centro da lente
    vestir(aba); capsula(false); if (E) desenhar(true);
  }
  /* a marca da aba escolhida: A, marca-texto passado meio torto; B, cápsula escura; C, traço da linha embaixo */
  function recorte(i, b) {
    const l = b.left - i.left, r = b.right - i.left, t = b.top - i.top, f = b.bottom - i.top, c = raiz.dataset.cara;
    if (c === 'a') { const d = (r - l) * Math.sin(Math.PI / 180) / 2; return `polygon(${l}px ${t + 3 + d}px,${r}px ${t + 3 - d}px,${r}px ${f - 3 - d}px,${l}px ${f - 3 + d}px)`; }
    if (c === 'c') return `inset(${f - 4}px ${i.right - b.right + 10}px ${i.bottom - b.bottom}px ${l + 10}px round 2px)`;
    return `inset(${t}px ${i.right - b.right}px ${i.bottom - b.bottom}px ${l}px round ${b.height / 2}px)`;
  }

  /* ---- de que tribunal é o pedido, pelo número do processo */
  const UF = 'AC AL AP AM BA CE DFT ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SE SP TO'.split(' ');
  const numero = p => p.processos[0] || ((p.candidatos || []).length === 1 ? p.candidatos[0].processo : '');
  function tribunal(p) {
    const m = numero(p).match(/^\d{7}-\d\d\.\d{4}\.(\d)\.(\d\d)/); if (!m) return 'A achar';
    const n = +m[2]; return m[1] === '5' ? n ? 'TRT-' + n : 'TST' : m[1] === '4' ? 'TRF-' + n : m[1] === '8' && UF[n - 1] ? 'TJ' + UF[n - 1] : 'Outro';
  }
  const noAr = t => { const x = E.tribunais.lista.find(x => x.id === t.replace('-', '')); return x ? t + {ok: ' no ar', manutencao: ' em manutenção', fora: ' fora do ar'}[x.estado] : ''; };
  const dado = p => (p.candidatos || []).find(c => c.processo === numero(p)) || {};
  const nome = p => dado(p).cliente || p.busca;
  const limpo = t => t.replace(/[*`#]/g, '').replace(/^\s*[-|]\s*/gm, '').replace(/\s+/g, ' ').trim();
  const viva = p => ATIVOS.includes(p.etapa), naVez = p => E.agora.pedidos.includes(p.id);
  const situ = p => p.etapa === 'pronto' ? ['pronto', 'Pronto'] : p.espera ? ['espera', 'Esperando'] : p.etapa === 'escolher' ? ['escolher', 'Escolher'] : viva(p) ? naVez(p) ? ['vez', 'Na vez'] : ['nafila', 'Na fila'] : p.etapa === 'falhou' ? p.volta ? ['espera', `Volta às ${horaDe(p.volta.em)}`] : ['falhou', 'Não terminou'] : ['nafila', 'Cancelado'];
  const frase = p => p.etapa === 'pronto' && p.resposta ? limpo(p.resposta.resposta) : p.espera ? p.espera.texto : p.etapa === 'escolher' ? `${p.candidatos.length} ${p.candidatos.length === 1 ? 'processo achado' : 'processos achados'}. Escolha quais consultar.` : viva(p) ? naVez(p) ? p.andamento || ETAPA[p.etapa] : 'Na fila' : p.motivo || ETAPA[p.etapa];

  /* ================================================================ A · Consultar: a pasta na mesa */
  let naMesa = null, M = null, faseAntes = '', filaAntes = '', folheando = [];
  const PASSOS = ['Localizar', 'Baixar', 'Responder', 'Pronto'], FOLHAS = 6;
  const tracos = (i, n) => Array.from({length: n}, (_, l) => { const x = h('i', {}); x.style.width = 62 + (i * 37 + l * 53) % 38 + '%'; return x; });
  function montarMesa() {
    const e = {}, no = (k, tag, cl, ...f) => (e[k] = h(tag, {class: cl}, ...f));
    const folhas = Array.from({length: FOLHAS}, (_, i) => { const f = h('div', {class: 'folha'}, ...(i === FOLHAS - 1 ? [no('titulo', 'h3', ''), no('fls', 'span', 'fls'), h('div', {class: 'ls'}, tracos(i, 4), no('achado', 'p', 'achado', no('marca', 'span', '')), tracos(i + 1, 9))] : [h('div', {class: 'ls'}, tracos(i, 15))]));
      f.style.setProperty('--f', FOLHAS - 1 - i); return f; });
    $('#mesa').append(h('div', {class: 'm-rot'}, no('rot', 'span', ''), no('ar', 'span', '')), no('tit', 'div', 'm-tit'), h('div', {class: 'm-passos'}, PASSOS.map(t => h('span', {}, t))),
      h('div', {class: 'pasta'}, no('orelha', 'span', 'orelha'),
        h('div', {class: 'capa'}, h('div', {class: 'etq'}, h('small', {}, 'Autos nº'), no('num', 'div', 'num'), no('parte', 'div', 'parte'), no('contra', 'div', 'contra'), no('vara', 'div', 'vara')),
          h('div', {class: 'nota-p'}, h('small', {}, 'Pergunta'), no('perg', 'span', '')), no('pe', 'div', 'pe')),
        h('div', {class: 'folhas'}, folhas, h('span', {class: 'trilho'}), h('span', {class: 'furo e'}), h('span', {class: 'furo d'}), no('aviso', 'p', 'sem-folha')),
        no('resp', 'div', 'presa', svg('0 0 16 40', '<path d="M4 12v18a4 4 0 0 0 8 0V8a6 6 0 0 0-12 0" transform="translate(2 2)"/>', 'clipe'), h('small', {}, no('rtipo', 'span', ''), no('rquando', 'b', '')), no('rtexto', 'p', ''), no('rfonte', 'em', ''),
          no('ver', 'button', 'lk', 'Ver a resposta inteira'))));
    e.ver.type = 'button'; e.ver.addEventListener('click', () => $('#l-recentes').scrollIntoView({behavior: calmo() ? 'auto' : 'smooth', block: 'start'}));
    e.passos = [...$('#mesa').querySelectorAll('.m-passos span')]; e.folhas = folhas; M = e;
  }
  /* o trecho que responde: o que o Claude tirou dos autos, com a fonte; sem isso, a situação lida nos andamentos; sem isso, só o traço marcado */
  function achado(p) {
    const r = p.resposta, i = (r.secoes || []).flatMap(s => s.itens).find(i => i.fonte && i.texto), f = r.fontes[0];
    const v = !i && (r.linhas || []).length && Linha.vista(praLinha(p, r.linhas[0])), de = i ? r.fontes.find(x => x.documento && i.fonte.includes(x.documento)) : f;
    return {titulo: i ? i.fonte : v ? 'Andamentos do tribunal' : f ? f.documento : '', marca: i ? limpo(i.texto) : v ? v.situacao : '', folha: !v && de && de.folha ? 'fls. ' + de.folha : ''};
  }
  function folhear(liga) {   // lendo: levanta folha por folha, de cima para baixo, e a de cima volta por último
    if (!liga) { folheando.forEach(a => a.cancel()); folheando = []; return; }
    if (folheando.length || calmo()) return;
    folheando = M.folhas.slice(1).map((f, k) => {
      const i = k + 1, sobe = (FOLHAS - 1 - i) * .06, desce = .5 + (i - 1) * .07, em = getComputedStyle(f).transform, deita = em === 'none' ? '' : em;
      const pe = {transform: `${deita} rotateX(0deg)`, opacity: 1}, alto = {transform: `${deita} rotateX(80deg)`, opacity: 0}, c = 'cubic-bezier(.65,0,.35,1)';
      return f.animate([{...pe, offset: 0}, {...pe, offset: sobe, easing: c}, {...alto, offset: sobe + .13}, {...alto, offset: desce, easing: c}, {...pe, offset: desce + .13}, {...pe, offset: 1}], {duration: 6000, iterations: Infinity});
    });
  }
  function mesa(p, pos, total) {
    if (!M) montarMesa();
    const el = $('#mesa'), pronto = p && p.etapa === 'pronto' && p.resposta, [est, dito] = p ? situ(p) : ['vazia', ''], fase = !p ? 'vazia' : est === 'vez' ? p.etapa : est;
    const passo = !p ? 0 : pronto ? 4 : {localizar: 1, escolher: 1, baixar: 2, responder: 3}[['falhou', 'cancelado'].includes(p.etapa) ? p.parou_em : p.etapa] || (p.processos.length ? 2 : 1);
    const t = p ? tribunal(p) : '', c = p ? dado(p) : {}, m = p && (p.andamento || '').match(/(\d+) de (\d+)/), parte = m && +m[2] > 1 ? Math.min(1, m[1] / m[2]) : 0;
    const n = !p ? 0 : pronto || fase === 'responder' ? FOLHAS : fase === 'baixar' ? Math.max(1, Math.ceil(parte * FOLHAS)) : 0;
    el.dataset.fase = fase;
    por(M.rot, p ? `Na mesa · pedido ${pos} de ${total}` : 'Mesa livre'); por(M.ar, p ? noAr(t) : '');
    por(M.tit, !p ? 'Nenhum pedido na mesa' : pronto ? p.resposta.ressalva || p.ressalva_busca ? 'Pronto, com ressalva' : 'Pronto' : est === 'vez' ? ETAPA[p.etapa] : est === 'espera' ? 'Esperando o tribunal' : est === 'escolher' ? ETAPA.escolher : dito);
    M.passos.forEach((s, i) => { s.className = i + 1 < passo || pronto ? 'feito' : i + 1 === passo ? 'agora' : ''; });
    por(M.orelha, t); por(M.num, p ? numero(p) || '· · ·' : '· · ·'); por(M.parte, p ? nome(p) : ''); por(M.contra, c.parte_contraria ? '× ' + c.parte_contraria : ''); por(M.vara, c.tribunal || ''); M.vara.hidden = !c.tribunal;
    por(M.perg, p ? p.pergunta : ''); por(M.pe, !p ? '' : fase === 'baixar' && m ? `${m[1]} de ${m[2]}` : fase === 'responder' ? 'Lendo' : pronto && p.resposta.fontes.length ? `${p.resposta.fontes.length} ${p.resposta.fontes.length === 1 ? 'fonte' : 'fontes'}` : '');
    M.folhas.forEach((f, i) => f.classList.toggle('chegou', i < n)); M.folhas[FOLHAS - 1].classList.toggle('cheia', !!pronto);
    por(M.aviso, n ? '' : !p ? 'Peça uma consulta e os autos aparecem aqui.' : fase === 'localizar' ? p.andamento || 'Procurando o processo' : fase === 'escolher' ? 'Marque os processos ao lado.' : fase === 'nafila' ? dito : '');
    const a = pronto ? achado(p) : {titulo: '', marca: '', folha: ''};
    por(M.titulo, a.titulo); por(M.marca, a.marca || '\u00a0'.repeat(36)); por(M.fls, a.folha); M.fls.hidden = !a.folha;
    const presa = pronto || ['espera', 'falhou'].includes(fase) || p && p.etapa === 'cancelado', f0 = pronto && p.resposta.fontes[0];
    M.resp.dataset.t = pronto ? 'bom' : fase === 'espera' ? 'espera' : 'ruim'; el.classList.toggle('tem-resposta', !!presa);
    if (presa) { por(M.rtipo, pronto ? 'Resposta' : dito); por(M.rquando, pronto && p.resposta.consultadoEm ? 'conferido ' + quando(p.resposta.consultadoEm) : ''); por(M.rtexto, frase(p)); por(M.rfonte, f0 ? 'Fonte: ' + [f0.documento, f0.data, f0.folha && 'fls. ' + f0.folha].filter(Boolean).join(' · ') : ''); }
    M.ver.hidden = !pronto;
    if (faseAntes !== fase) { faseAntes = fase; folhear(false); if (fase === 'responder') setTimeout(() => { if (faseAntes === 'responder') folhear(true); }, 800); }
    raiz.classList.toggle('achou', !!pronto);   // a estrela dos óculos acende no lugar
  }
  function linhaFila(p) {
    const [e, dito] = situ(p);
    return comId(h('button', {class: 'lf ' + e, type: 'button', 'aria-pressed': String(p.id === naMesa), onclick: () => { naMesa = p.id; desenhar(true); $('#tela').scrollTo({top: 0, behavior: calmo() ? 'auto' : 'smooth'}); }},
      h('span', {class: 'lf-t'}, tribunal(p)), h('span', {class: 'lf-q'}, h('b', {}, nome(p)), h('span', {}, numero(p) || 'número a achar')),
      h('span', {class: 'lf-o'}, h('small', {}, p.origem === 'liz' ? 'Pedido da Liz' : p.pergunta), h('span', {}, frase(p))), h('span', {class: 'lf-e'}, dito, h('small', {}, quando(p.criado)))), p.id);
  }
  function autos() {
    const vivos = E.pedidos.filter(p => [...ATIVOS, 'escolher'].includes(p.etapa)), ruins = E.pedidos.filter(p => p.etapa === 'falhou' && !p.dispensado);
    const l = [...vivos, ...E.pedidos.filter(p => !vivos.includes(p) && !ruins.includes(p) && p.origem !== 'liz').slice(0, 5)], todos = [...l, ...ruins];
    let p = E.pedidos.find(p => p.id === naMesa);
    if (!p) { p = vivos.find(p => naVez(p) && !p.espera) || vivos.find(p => p.etapa === 'escolher') || l.find(p => p.etapa === 'pronto') || todos[0]; naMesa = p ? p.id : null; }   // quem está na mesa só sai quando a pessoa pede outro
    mesa(p, todos.indexOf(p) + 1 || 1, Math.max(todos.length, 1));
    const age = p && p.etapa !== 'pronto'; $('[data-tela=consultar]').dataset.modo = age ? 'agir' : 'ler';
    trocar('#l-recentes', [...E.lotes.filter(l => !l.terminado || l.falharam).slice(0, 5).map(cartaoLote), ...(p ? [cartao('r', p, false)] : [])]);
    const marca = JSON.stringify([naMesa, l, ruins, E.agora.pedidos]);
    if (marca === filaAntes) return;
    filaAntes = marca;
    const pr = l.filter(p => p.etapa === 'pronto').length, esp = l.filter(p => p.espera).length, foco = document.activeElement.closest && document.activeElement.closest('.lf'), qual = foco && foco.dataset.id;
    $('#fila-a').replaceChildren(h('div', {class: 'm-rot'}, h('span', {}, l.length ? 'Pedidos · ' + l.length : 'Pedidos'), h('span', {}, [pr && `${pr} ${pr === 1 ? 'pronto' : 'prontos'}`, esp && `${esp} esperando o tribunal`].filter(Boolean).join(' · '))),
      ...(l.length ? l.map(linhaFila) : [h('div', {class: 'vazio'}, 'As respostas aparecem aqui.')]),
      ...(ruins.length ? [h('section', {class: 'falha'}, h('div', {class: 'falha-c'}, 'Precisa de você · ' + ruins.length), ruins.slice(0, 3).map(p => h('div', {class: 'falha-p'},
        h('div', {class: 'falha-n'}, h('button', {class: 'lk', type: 'button', onclick: () => { naMesa = p.id; desenhar(true); }}, nome(p)), h('span', {}, [numero(p), numero(p) && tribunal(p)].filter(Boolean).join(' · '))), h('p', {}, p.motivo))),
        h('div', {class: 'linha-b'}, enfeitar(h('span', {}, h('button', {class: 'pl on', type: 'button', onclick: () => passar('precisa')}, 'Resolver')))))] : []));
    if (qual) { const b = $(`#fila-a [data-id="${qual}"]`); if (b) b.focus({preventScroll: true}); }
  }
  const novoPedido = () => { if (nova()) { naMesa = null; if (E) desenhar(true); } };

  /* ================================================================ A · Precisa de você e Histórico */
  function bilhetes(pr) {
    pr.forEach(c => { if (!c.dataset.trib) c.dataset.trib = 'Acesso'; c.classList.add('bilhete'); });
    return pr.length ? [h('div', {class: 'cabeca'}, h('div', {class: 'm-rot'}, h('span', {}, 'Precisa de você · ' + pr.length)), h('div', {class: 'm-tit'}, pr.length === 1 ? 'Um papel espera a sua mão' : pr.length + ' papéis esperam a sua mão')), ...pr] : [];
  }
  const MES = ['janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho', 'julho', 'agosto', 'setembro', 'outubro', 'novembro', 'dezembro'];
  function arquivo(p, i, todos) {   // a gaveta: uma pasta por pedido, separadas por mês; a pasta abre no lugar
    const mes = p.criado.slice(0, 7), abre = abertos.has(p.id), [e, dito] = situ(p), l = [];
    if (!i || todos[i - 1].criado.slice(0, 7) !== mes) l.push(comId(h('div', {class: 'm-rot mes'}, h('span', {}, `${MES[+mes.slice(5) - 1]} de ${mes.slice(0, 4)}`)), 'mes-' + mes));
    const no = h('article', {class: 'arq-p ' + e + (abre ? ' aberta' : '')}, h('button', {class: 'arq-c', type: 'button', 'aria-expanded': String(abre), onclick: () => { if (!abertos.delete(p.id)) abertos.add(p.id); desenhar(true); }},
      h('span', {class: 'arq-o'}, tribunal(p)), h('span', {class: 'arq-q'}, h('b', {}, nome(p)), h('span', {}, numero(p) || 'sem número')), h('span', {class: 'arq-f'}, h('small', {}, p.origem === 'liz' ? 'Pedido da Liz' : p.pergunta), h('span', {}, frase(p))), h('span', {class: 'lf-e'}, dito, h('small', {}, quando(p.criado)))),
      abre && cartao('h', p, false));
    no.style.setProperty('--o', i % 4); l.push(comId(no, p.id)); return l;
  }

  /* ================================================================ B · Ao vivo, Acessos e Senhas */
  let F = null, volta = 0;
  const LUZES = [['Entrar', ['entrar']], ['Consultar', ['ler']], ['Baixar', ['docs', 'converter', 'planilha']], ['Ler', ['pensar']]];
  function filme() {   // cada quadro do filme é uma coisa que o ONO acabou de fazer; o carretel gira na medida em que o filme anda
    if (!nova()) return;
    const el = $('#filme');
    if (!F) {
      F = {tit: h('div', {class: 'b-tit'}), luz: h('div', {class: 'b-luz'}, LUZES.map(l => h('span', {}, l[0]))), fita: h('div', {class: 'b-fita'}, h('span', {class: 'b-furos'})), e: svg('0 0 96 96', CARRETEL, 'car'), d: svg('0 0 96 96', CARRETEL, 'car'), q: new Map()};
      el.append(F.tit, F.luz, h('div', {class: 'b-tr'}, F.fita, F.e, F.d, h('span', {class: 'b-jan'})));
    }
    const v = E.vivo, l = [...v.recentes, ...v.ativas].slice(-6), agora = v.ativas.find(x => x.quem === E.agora.navegadores[foco - 1]?.quem) || v.ativas.at(-1), fim = l.length - 1;
    por(F.tit, agora ? agora.texto : 'Nada em andamento'); [...F.luz.children].forEach((s, i) => s.classList.toggle('agora', !!agora && LUZES[i][1].includes(agora.cena)));
    const chaves = new Set(l.map(x => x.id)); let andou = 0;
    F.q.forEach((q, id) => { if (!chaves.has(id)) { q.remove(); F.q.delete(id); andou++; } });
    l.forEach((x, i) => {
      let q = F.q.get(x.id);
      if (!q) { q = h('span', {class: 'b-q' + (x.falha ? ' ruim' : '')}, h('i', {})); q.style.setProperty('--x', -1); F.fita.append(q); F.q.set(x.id, q); void q.offsetWidth; }
      q.style.setProperty('--x', fim - i); q.classList.toggle('atual', i === fim);
    });
    if (andou) volta += andou; [F.e, F.d].forEach(c => c.querySelector('.gira').style.setProperty('--g', volta * 91 + 'deg'));   // 76 de filme num rolo de raio 48
  }
  const glifo = x => nova() ? svg('0 0 32 32', PEQUENO, 'glifo' + (x.senha || x.codigo ? ' cheio-g' : '')) : null;
  function tres() {   // as três senhas são três carretéis no mesmo filme: a máquina passa para o próximo quando o site recusa
    if (!nova()) return;
    const tem = [!!(E.acessos[0] && E.acessos[0].senha), !!E.senhas.extras[2], !!E.senhas.extras[3]], el = $('#tres'), k = tem.join();
    if (el.dataset.de === k) return;
    el.dataset.de = k; el.replaceChildren(...tem.map((t, i) => h('div', {class: 'tres-c' + (t ? ' tem' : '')}, svg('0 0 96 96', CARRETEL, 'car'), h('b', {}, 'Senha ' + (i + 1)), h('span', {}, t ? 'guardada' : 'vazia'))));
  }

  /* ================================================================ C · Rotinas e Tribunais */
  const LINHA = {pauta: 'pje', movimentacoes: 'pje', audiencias: 'pje', eproc: 'eproc', novidades: 'tj', astrea: 'esaj'}, X = [12, 96, 180, 264];
  const TREM = x => `<g transform="translate(${x} 16)"><rect class="trem" x="-18" y="-10" width="36" height="20" rx="10"/><circle class="janela" cx="-7" r="3.5"/><circle class="janela" cx="7" r="3.5"/></g>`;
  function rota(r) {   // Pedida, Na fila, Trabalhando, Pronta
    if (!nova()) return null;
    const e = r.estado, ate = {espera: 1, fila: 1, rodando: 2, pronta: 3, falhou: 2, cancelada: 1}[e], x = X[ate], meio = e === 'rodando' ? x + 34 : x;
    const extra = e === 'pronta' ? `<path class="visto" d="M${x - 4} 16l3 3 5-6"/>` : e === 'falhou' ? `<circle class="corte" cx="${x}" cy="16" r="11"/><path class="corte-x" d="M${x - 4} 12l8 8M${x + 4} 12l-8 8"/>`
      : e === 'cancelada' ? `<circle class="corte cinza" cx="${x}" cy="16" r="11"/><path class="corte-x" d="M${x - 4} 16h8"/>` : e === 'espera' ? `<circle class="inter" cx="${x}" cy="16" r="11"/><path class="inter-p" d="M${x - 3.5} 11.5v9M${x + 3.5} 11.5v9"/>` : TREM(meio);
    const s = svg('0 0 276 32', `<path class="base" d="M${X[0]} 16H${X[3]}"/><path class="feita" d="M${X[0]} 16H${meio}"/><path class="ini" d="M${X[0]} 7V25"/>` + X.slice(1).map((c, i) => `<circle class="par${i + 1 <= ate ? ' on' : ''}${i === 2 && e === 'pronta' ? ' fim' : ''}" cx="${c}" cy="16" r="8"/>`).join('') + extra, 'rota');
    s.dataset.l = LINHA[r.nome] || 'pje'; return s;
  }
  const REDES = [['pje', 'PJe da Justiça do Trabalho', i => /^(PDPJ|TRT\d+|TST)$/.test(i)], ['tj', 'PJe da Justiça comum e federal', i => /^(TJPE|TRF5)$/.test(i)], ['esaj', 'Portal nacional', i => i === 'JUSBR'], ['eproc', 'eproc', () => true]];
  const PARADA = {ok: 'no ar', manutencao: 'em manutenção', fora: 'fora do ar', recusa: 'não deixa conferir', 'sem-conferir': 'sem conferir'};
  const CURTO = {PDPJ: 'Login nacional', JUSBR: 'jus.br'};
  function mapa(t, cartoes) {
    if (!t.lista.length) return [];
    const usados = new Set(), redes = REDES.map(([l, titulo, cabe]) => {
      const xs = t.lista.filter(x => !usados.has(x.id) && cabe(x.id)); xs.forEach(x => usados.add(x.id));
      return xs.length && h('section', {class: 'rede', 'data-l': l}, h('div', {class: 'rede-t'}, h('i', {}), h('b', {}, titulo), h('span', {}, `${xs.filter(x => x.estado === 'ok').length} de ${xs.length} no ar`)),
        h('ol', {class: 'paradas'}, xs.map(x => h('li', {class: 'e-' + (x.estado || 'sem-conferir'), title: x.nome + ', ' + (PARADA[x.estado] || PARADA['sem-conferir']) + (x.diz ? '. ' + x.diz : '')}, h('i', {}), h('span', {}, CURTO[x.id] || x.nome.replace(' - Justiça Federal ', ' ').replace(' - Fazenda Pública/JEFAZ', ' Fazenda')), h('span', {class: 'so-leitor'}, PARADA[x.estado] || PARADA['sem-conferir'])))));
    }).filter(Boolean);
    const caidos = t.lista.filter(x => ['manutencao', 'fora'].includes(x.estado)).length;
    const leg = h('div', {class: 'leg'}, [['ok', 'no ar'], ['manutencao', 'em manutenção'], ['fora', 'fora do ar'], ['recusa', 'sem conferir']].map(([e, n]) => h('span', {class: 'e-' + e}, h('i', {}), n)));
    const uso = t.uso.lista.length && comId(h('div', {class: 'cd'}, h('div', {class: 'cab'}, h('h2', {}, 'Consultas nos últimos 30 dias'), h('span', {class: 'c'}, 'limite de ' + t.uso.limite + ' em cada tribunal')), h('div', {class: 'trs'}, t.uso.lista.map(x => h('span', {class: 'tr'}, x.nome + ' · ' + x.total)))), 'g-uso');
    return [comId(h('div', {class: 'cd mapa'}, h('div', {class: 'mapa-t'}, h('strong', {}, !t.em ? 'Ainda sem conferência' : t.sem_internet ? 'Sem internet neste computador' : caidos ? `${caidos} ${caidos === 1 ? 'parada interditada' : 'paradas interditadas'}` : 'Nenhum tribunal em manutenção ou fora do ar'), leg), redes), 'g-mapa'),
      ...cartoes, enfeitar(cartaoAvisos(t.avisos)), uso].filter(Boolean);
  }
  /* a janela do programa veste o tema: ícone na barra de tarefas e no título, e a barra de título na cor do alto da tela */
  let vestida = '';
  function janela() {
    const c = document.createElement('canvas').getContext('2d', {willReadFrequently: true}); c.canvas.width = c.canvas.height = 1;
    for (const el of [raiz, document.body]) { c.fillStyle = getComputedStyle(el).backgroundColor; c.fillRect(0, 0, 1, 1); }
    const p = c.getImageData(0, 0, 1, 1).data, fundo = p[3] ? '#' + [p[0], p[1], p[2]].map(x => x.toString(16).padStart(2, '0')).join('') : '', tema = raiz.dataset.tema || '';
    if (vestida === tema + fundo) return;
    vestida = tema + fundo; api('vestir', {tema, fundo}).catch(() => { vestida = ''; });
  }
  addEventListener('load', () => setTimeout(janela)); new MutationObserver(() => setTimeout(janela, 700)).observe(raiz, {attributes: true, attributeFilter: ['data-tema', 'data-luz', 'data-cara']});
  new MutationObserver(janela).observe(document.body, {attributes: true, attributeFilter: ['class']});   // acabou a abertura

  return {nova, vestir, passar, trocouTema, recorte, tribunal, autos, novoPedido, bilhetes, arquivo, filme, glifo, tres, rota, mapa};
})();
