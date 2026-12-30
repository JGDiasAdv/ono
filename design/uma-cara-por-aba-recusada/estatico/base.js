/* ONO · uma identidade por aba. Prévia de design de 30/12/2026: não é o programa e não fala com tribunal nenhum.
   Todos os nomes, números de processo, datas e respostas daqui são de exemplo.

   A marca é uma só, em todas as abas: os óculos do ONO. O que muda de aba para aba é o mundo em volta:
   Pedidos e Configurações são papel (a pasta de autos), Ao vivo e Senhas são máquina (a leitora),
   Tribunais e Pauta são mapa (a linha). Trocar de aba abre a tela nova por dentro das lentes dos óculos.

   A encenação é a mesma em todas as abas, ao mesmo tempo: a fila tem 5 pedidos, 2 já respondidos, e o terceiro
   é localizado, baixado do tribunal, lido e respondido, em 12 segundos, em laço.

   Endereço: #pedidos, #pauta, #aovivo, #tribunais, #senhas ou #config escolhe a aba; &escuro troca a luz;
   &gif esconde a barra de baixo; &tour passeia pelas abas; &t5000 congela a encenação nesse instante. */
(function (W, D) {
  'use strict';
  var R = D.documentElement;

  var PEDIDOS = [
    { id: 'p1', nome: 'ANA EXEMPLO DE SOUZA', proc: '0000111-11.2026.5.06.0001', trib: 'TRT-6', linha: 'pje', pergunta: 'Saiu a sentença?', estado: 'pronto',
      resposta: 'Sim. Sentença de 03/12/2026: procedente em parte.', docs: 9 },
    { id: 'p2', nome: 'BRUNO AMOSTRA ROCHA', proc: '0000222-22.2026.8.17.0002', trib: 'TJPE', linha: 'tj', pergunta: 'Qual foi a última movimentação?', estado: 'pronto',
      resposta: 'Conclusos para despacho em 18/12/2026.', docs: 14 },
    { id: 'p3', nome: 'CARLA MODELO LIMA', proc: '0000333-33.2026.5.06.0003', trib: 'TRT-6', linha: 'pje', pergunta: 'Tem audiência marcada?', estado: 'vez',
      contra: 'Loja Exemplo Ltda.', vara: '3ª Vara do Trabalho do Recife', resposta: 'Sim. Audiência de instrução em 12/02/2027, às 9h40.', docs: 6 },
    { id: 'p4', nome: 'DANIEL FICTÍCIO PRADO', proc: '0000444-44.2026.5.02.0004', trib: 'TRT-2', linha: 'pje', pergunta: 'O alvará já saiu?', estado: 'espera',
      motivo: 'TRT-2 em manutenção. O ONO tenta de novo quando ele voltar.' },
    { id: 'p5', nome: 'ELISA TESTE MOURA', proc: '0000555-55.2026.4.04.0005', trib: 'TRF-4', linha: 'eproc', pergunta: 'Tem prazo aberto?', estado: 'fila' }
  ];
  var FALHA = { nome: 'FÁBIO EXEMPLO NUNES', proc: '0000666-66.2026.8.26.0006', trib: 'TJSP', linha: 'esaj', pergunta: 'Qual foi a última decisão?',
    motivo: 'O tribunal recusou a consulta. Isso não é “sem novidade”: o ONO não conseguiu ver o processo.' };
  var DOCS = ['Petição inicial', 'Procuração', 'Contestação', 'Ata de audiência', 'Laudo pericial', 'Despacho'];
  var ACHADO = 'Designo audiência de instrução para 12/02/2027, às 9h40.';
  var FONTE = 'Despacho de 15/12/2026';

  function lim(x, a, b) { return x < a ? a : x > b ? b : x; }
  function rampa(t, a, b) { return lim((t - a) / (b - a), 0, 1); }
  function inout(x) { return x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; }
  function sai(x) { return 1 - Math.pow(1 - x, 3); }
  function mola(x) { var c = 1.70158; return 1 + (c + 1) * Math.pow(x - 1, 3) + c * Math.pow(x - 1, 2); }
  function txt(el, s) { if (el && el.__t !== s) { el.__t = s; el.textContent = s; } }
  function dois(n) { return (n < 10 ? '0' : '') + n; }

  /* A encenação: 12 segundos, em laço. */
  var CICLO = 12000, D0 = 1500, DP = 500, DD = 700, PASSO = 76, GRAU = PASSO / 48 * 180 / Math.PI;
  function cena(ms) {
    var t = ((ms % CICLO) + CICLO) % CICLO, e = { t: t }, i;
    e.loc = rampa(t, 500, 1500);        /* localizando o processo */
    e.baixa = rampa(t, D0, D0 + 5 * DP + DD);
    e.doc = [];                         /* a chegada de cada documento, de 0 a 1 */
    for (i = 0; i < 6; i++) e.doc.push(rampa(t, D0 + i * DP, D0 + i * DP + DD));
    e.ndocs = 0; for (i = 0; i < 6; i++) if (e.doc[i] >= .7) e.ndocs++;
    e.le = rampa(t, 4900, 7000);        /* lendo os autos */
    e.resp = rampa(t, 7000, 8000);      /* escrevendo a resposta */
    e.prox = rampa(t, 8800, 9700);      /* o próximo pedido entra na vez */
    e.fim = rampa(t, 11100, 12000);     /* tudo volta ao começo, para o laço fechar */
    e.fase = t < 500 ? 'vez' : t < 1500 ? 'localizar' : t < 4900 ? 'baixar' : t < 7000 ? 'ler' : t < 8000 ? 'escrever' : 'pronto';
    e.etapa = t < 500 ? 0 : t < 1500 ? 1 : t < 4900 ? 2 : t < 8000 ? 3 : 4;
    e.passo = t < 500 ? 'Na vez' : t < 1500 ? 'Localizando o processo' : t < 4900 ? 'Baixando os autos no TRT-6' : t < 7000 ? 'Lendo os autos'
      : t < 8000 ? 'Escrevendo a resposta' : 'Pronto. Resposta conferida';
    e.pronto = t >= 8000 && t < 11550;
    e.prontos = e.pronto ? 3 : 2;
    return e;
  }
  /* onde o filme da leitora está: o número do quadro que está na janela (pode ser quebrado) */
  function filme(e) {
    var t = e.t, k = 0, i;
    if (t < 4900) { for (i = 1; i < 6; i++) k += inout(rampa(t, 1500 + i * 500 - 80, 1500 + i * 500 + 140)); }
    else { k = 5 - 5 * inout(rampa(e.le, 0, .2)); for (i = 0; i < 5; i++) k += inout(rampa(e.le, .24 + i * .105, .32 + i * .105)); }
    return k * (1 - inout(e.fim));
  }
  /* quanto do pedido já andou, de 0 a 1 */
  function prog(e) {
    var d = 0, i; for (i = 0; i < 6; i++) d += inout(e.doc[i]);
    return (.2 * inout(e.loc) + .35 * d / 6 + .35 * (.68 * inout(e.le) + .32 * inout(e.resp)) + .1 * inout(rampa(e.t, 8000, 8380))) * (1 - inout(e.fim));
  }

  /* as abas e o mundo de cada uma. Os nomes das abas são os do ONO; o que há dentro de cada uma é de exemplo. */
  var ABAS = [
    { id: 'pedidos', nome: 'Pedidos', mundo: 'a', n: 5 },
    { id: 'pauta', nome: 'Pauta', mundo: 'c' },
    { id: 'aovivo', nome: 'Ao vivo', mundo: 'b' },
    { id: 'tribunais', nome: 'Tribunais', mundo: 'c' },
    { id: 'senhas', nome: 'Senhas', mundo: 'b' },
    { id: 'config', nome: 'Configurações', mundo: 'a' }
  ], porId = {};
  ABAS.forEach(function (a) { porId[a.id] = a; });

  /* Os óculos. O aro é sempre o mesmo. Dentro das lentes, cada mundo põe o seu sinal:
     no papel, o marca-texto; na máquina, os raios do carretel; no mapa, o ponto que vai de uma parada à outra. */
  var ARO = '<circle class="o-l" cx="17" cy="22" r="11.5"/><circle class="o-l" cx="47" cy="22" r="11.5"/><path class="o-p" d="M27.7 17.7Q32 13.4 36.3 17.7"/><path class="o-h" d="M6.3 17.7L2.5 13.6M57.7 17.7L61.5 13.6"/>';
  function aro(cls) { return '<svg class="' + cls + '" viewBox="0 0 64 40" aria-hidden="true">' + ARO + '</svg>'; }
  function raios(cx) {
    return '<g class="o-g"><path class="o-r" d="M' + cx + ' 22v-7"/><path class="o-r" d="M' + cx + ' 22v-7" transform="rotate(120 ' + cx + ' 22)"/><path class="o-r" d="M' + cx + ' 22v-7" transform="rotate(240 ' + cx + ' 22)"/></g>';
  }
  var OCULOS = '<svg class="oculos" viewBox="0 0 64 40" role="img" aria-label="Óculos do ONO">' +
    '<g class="o-a"><path class="o-marca" d="M9 24h16"/><path class="o-marca" d="M39 24h16"/></g>' +
    '<g class="o-b">' + raios(17) + raios(47) + '</g>' +
    '<g class="o-c"><path class="o-t" d="M28.5 22h7"/><circle class="o-pt" cx="17" cy="22" r="4"/></g>' + ARO + '</svg>';
  function oculos(svg, e) {
    if (!svg) return;
    var q = svg.__q || (svg.__q = { m: svg.querySelectorAll('.o-marca'), g: svg.querySelectorAll('.o-g'), pt: svg.querySelector('.o-pt') });
    var k = inout(rampa(e.le, .78, 1)) * (1 - e.fim), a = (filme(e) * GRAU).toFixed(1);
    q.m[0].style.strokeDasharray = q.m[1].style.strokeDasharray = (16 * k).toFixed(2) + ' 16';
    q.g[0].setAttribute('transform', 'rotate(' + a + ' 17 22)'); q.g[1].setAttribute('transform', 'rotate(' + a + ' 47 22)');
    q.pt.setAttribute('cx', (17 + 30 * prog(e)).toFixed(2));
  }

  function topo(aba) {
    return '<header class="topo"><span class="marca">' + OCULOS + '<b class="nome">ONO</b></span><nav class="abas">' +
      ABAS.map(function (a) { return '<button type="button" class="aba' + (a.id === aba ? ' on' : '') + '" data-aba="' + a.id + '">' + a.nome + (a.n ? '<b>' + a.n + '</b>' : '') + '</button>'; }).join('') +
      '</nav><span class="no-ar"><i></i>5 tribunais no ar · 1 em manutenção</span><span class="ver">v1.12.1</span></header>';
  }
  function pergunta() {
    return '<div class="perg"><span class="perg-t">Nome ou número do processo, e a pergunta</span><span class="perg-b">Perguntar</span></div>';
  }
  function falha() {
    return '<div class="falha"><div class="falha-c">Precisa de você · 1</div><div class="falha-n">' + FALHA.nome + '<span>' + FALHA.proc + ' · ' + FALHA.trib + '</span></div>' +
      '<p class="falha-m">' + FALHA.motivo + '</p><div class="falha-b"><span class="bt on">Enviar PDF do processo</span><span class="bt">Tentar de novo</span></div></div>';
  }

  var O = W.ONO = { PEDIDOS: PEDIDOS, FALHA: FALHA, DOCS: DOCS, ACHADO: ACHADO, FONTE: FONTE, CICLO: CICLO, PASSO: PASSO, GRAU: GRAU, ABAS: ABAS,
    cena: cena, filme: filme, prog: prog, topo: topo, aro: aro, pergunta: pergunta, falha: falha, tela: {},
    u: { lim: lim, rampa: rampa, inout: inout, sai: sai, mola: mola, txt: txt, dois: dois } };

  /* ---------- o relógio, a troca de aba e o passeio ---------- */
  var t0 = null, fixo = null, atual = 'pedidos', troca = null, entrou = {}, DUR = 1500, lenteFixa = null, tour = false, L = null;
  /* o passeio: 36 segundos, três voltas da encenação, para o laço fechar sem salto */
  var TOUR = [['pedidos', 0], ['aovivo', 7200], ['tribunais', 13200], ['pauta', 21600], ['senhas', 26400], ['config', 31200]], TOUR_T = 36000;
  function sec(id) { return D.getElementById('tela-' + id); }
  function pintaTela(id, e, a) {
    var t = O.tela[id], el = sec(id);
    if (t && t.pinta) t.pinta(e, a, fixo !== null ? fixo : a - entrou[id]);
    oculos(el.__oc, e);
  }

  /* A tela nova aparece por dentro das duas lentes, que crescem a partir dos óculos do topo até tomarem a tela. */
  function lentes(el, p) {
    /* No começo as duas lentes crescem juntas, na proporção dos óculos (a distância entre elas acompanha o raio) e
       vão para o meio da tela; depois a distância para de crescer e as lentes se fundem até cobrir tudo. */
    var k = inout(p), r = 11.5 + 918.5 * k, d = Math.min(2.6087 * r, 486), s = sai(k), cx = 64 + 619 * s, y = 46 + 338 * s, x1 = cx - d / 2, x2 = cx + d / 2;
    var w = 3.5 + 7 * Math.min(1, k * 4), c = L.children, i;
    var m ='radial-gradient(circle ' + r.toFixed(1) + 'px at ' + x1.toFixed(1) + 'px ' + y.toFixed(1) + 'px,#000 ' + (r - 1).toFixed(1) + 'px,transparent ' + r.toFixed(1) + 'px),' +
      'radial-gradient(circle ' + r.toFixed(1) + 'px at ' + x2.toFixed(1) + 'px ' + y.toFixed(1) + 'px,#000 ' + (r - 1).toFixed(1) + 'px,transparent ' + r.toFixed(1) + 'px)';
    el.style.webkitMaskImage = m; el.style.maskImage = m;
    L.style.visibility = 'visible'; L.style.opacity = (1 - rampa(p, .36, .64)).toFixed(3); L.style.strokeWidth = w.toFixed(1);
    for (i = 0; i < 2; i++) { c[i].setAttribute('cx', (i ? x2 : x1).toFixed(1)); c[i].setAttribute('cy', y.toFixed(1)); c[i].setAttribute('r', Math.max(1, r - w / 2).toFixed(1)); }
    c[2].setAttribute('d', 'M' + (x1 + .93 * r).toFixed(1) + ' ' + (y - .374 * r).toFixed(1) + 'Q' + cx.toFixed(1) + ' ' + (y - .748 * r).toFixed(1) + ' ' + (x2 - .93 * r).toFixed(1) + ' ' + (y - .374 * r).toFixed(1));
    c[2].style.opacity = rampa(d / r, 2.2, 2.55).toFixed(3);
  }
  function acaba() {
    var de = sec(troca.de), pa = sec(troca.para);
    de.classList.remove('viva'); pa.classList.remove('entra'); pa.classList.add('viva');
    pa.style.webkitMaskImage = ''; pa.style.maskImage = ''; L.style.visibility = 'hidden';
    atual = troca.para; troca = null;
  }
  O.vai = function (id, quando) {
    if (!porId[id] || id === atual || troca) return;
    var a = typeof quando === 'number' ? quando : performance.now(), pa = sec(id);
    troca = { de: atual, para: id, t0: a }; entrou[id] = a;
    pa.classList.add('entra');
    L.style.color = W.getComputedStyle(pa).getPropertyValue('--tinta') || '#222';
  };

  function quadro() {
    W.requestAnimationFrame(quadro);
    var a = performance.now(), e, p, i, tt;
    if (t0 === null) { t0 = a; entrou[atual] = a; }
    e = cena(fixo !== null ? fixo : a - t0);
    if (tour && !troca && fixo === null) {
      tt = (a - t0) % TOUR_T;
      for (i = TOUR.length - 1; i > 0; i--) if (tt >= TOUR[i][1]) break;
      if (TOUR[i][0] !== atual) O.vai(TOUR[i][0], a - tt + TOUR[i][1]);
    }
    if (troca) {
      p = lenteFixa !== null ? lenteFixa : DUR ? rampa(a, troca.t0, troca.t0 + DUR) : 1;
      pintaTela(troca.de, e, a); pintaTela(troca.para, e, a); lentes(sec(troca.para), p);
      if (p >= 1 && lenteFixa === null) acaba();
    } else pintaTela(atual, e, a);
  }
  O.fixa = function (ms) { fixo = ms; };
  O.zera = function () { fixo = null; t0 = performance.now(); };

  function cabe() {
    var m = D.getElementById('moldura'), p = D.getElementById('palco'), w = m.clientWidth, h = m.clientHeight, k = Math.min(w / 1366, h / 768);
    if (!(k > 0)) k = 1;
    p.style.transform = 'translate(' + Math.max(0, (w - 1366 * k) / 2).toFixed(1) + 'px,' + Math.max(0, (h - 768 * k) / 2).toFixed(1) + 'px) scale(' + k.toFixed(4) + ')';
  }
  function marca() {
    [].forEach.call(D.querySelectorAll('#troca button'), function (b) {
      b.classList.toggle('on', b.getAttribute('data-luz') === R.getAttribute('data-luz') || (b.hasAttribute('data-tour') && tour));
    });
  }

  O.comeca = function () {
    var palco = D.getElementById('palco'), h = (location.hash || '').slice(1).toLowerCase().split('&'), de = null, para;
    L = D.getElementById('lentes');
    ABAS.forEach(function (a) {
      var s = D.createElement('section');
      s.className = 'tela mundo-' + a.mundo; s.id = 'tela-' + a.id; s.setAttribute('aria-label', a.nome);
      palco.insertBefore(s, L);
      if (O.tela[a.id]) O.tela[a.id].monta(s);
      s.__oc = s.querySelector('.oculos');
    });
    h.forEach(function (x) {
      if (porId[x]) atual = x;
      else if (x === 'escuro' || x === 'claro') R.setAttribute('data-luz', x);
      else if (x === 'gif') R.classList.add('v-gif');
      else if (x === 'tour') tour = true;
      else if (/^t\d+$/.test(x)) fixo = +x.slice(1);
      else if (/^lente\d+$/.test(x)) lenteFixa = +x.slice(5) / 100;
      else if (/^de=/.test(x) && porId[x.slice(3)]) de = x.slice(3);
    });
    try { if (fixo === null && W.matchMedia('(prefers-reduced-motion: reduce)').matches) { fixo = 8400; DUR = 0; tour = false; } } catch (err) {}
    sec(atual).classList.add('viva');
    if (de && de !== atual && lenteFixa !== null) {        /* para fotografar o meio de uma troca */
      para = atual; atual = de; sec(para).classList.remove('viva'); sec(de).classList.add('viva'); O.vai(para, 0);
    }
    palco.addEventListener('click', function (ev) {
      var b = ev.target && ev.target.closest ? ev.target.closest('.aba[data-aba]') : null;
      if (b) { tour = false; marca(); O.vai(b.getAttribute('data-aba')); }
    });
    [].forEach.call(D.querySelectorAll('#troca button'), function (b) {
      b.addEventListener('click', function () {
        if (b.hasAttribute('data-luz')) R.setAttribute('data-luz', b.getAttribute('data-luz'));
        if (b.hasAttribute('data-tour')) { tour = !tour; if (tour) { fixo = null; t0 = performance.now() - TOUR.filter(function (x) { return x[0] === atual; })[0][1]; } }
        marca();
      });
    });
    marca(); cabe(); W.addEventListener('resize', cabe);
    quadro();
    W.__pronto = true;
  };
})(window, document);
