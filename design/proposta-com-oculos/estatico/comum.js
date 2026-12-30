/* ONO · propostas de identidade. Prévia de design de 30/12/2026: não é o programa e não fala com tribunal nenhum.
   Todos os nomes, números de processo, datas e respostas daqui são de exemplo.

   Aqui fica o que as três propostas dividem: os pedidos de exemplo, o relógio da encenação e a troca de proposta.
   A encenação é sempre a mesma, para dar para comparar: a fila tem 5 pedidos, 2 já foram respondidos, e o terceiro
   é localizado, baixado do tribunal, lido e respondido. Cada proposta mostra esse mesmo momento do seu jeito.

   Endereço: #a, #b ou #c escolhe a proposta (#r, o quadro das três); &escuro troca a luz; &gif esconde a barra de troca. */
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
  /* os autos do pedido da vez: seis documentos, e a resposta está no último */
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

  /* A encenação: 12 segundos, em laço. Os tempos são os mesmos nas três propostas. */
  var CICLO = 12000, D0 = 1500, DP = 500, DD = 700;       /* documentos: o primeiro chega em D0, um a cada DP, cada um leva DD */
  function cena(ms) {
    var t = ((ms % CICLO) + CICLO) % CICLO, e = { t: t }, i;
    e.loc = rampa(t, 500, 1500);        /* localizando o processo */
    e.baixa = rampa(t, D0, D0 + 5 * DP + DD);   /* baixando os autos */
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
    e.pronto = t >= 8000 && t < 11550;  /* o terceiro pedido já conta como respondido */
    e.prontos = e.pronto ? 3 : 2;
    return e;
  }

  /* o topo é o mesmo nas três: símbolo, nome, abas e a situação dos tribunais. Os nomes das abas são de exemplo. */
  function topo(simbolo, nome) {
    return '<header class="topo">' + simbolo + nome +
      '<nav class="abas"><span class="aba on">Pedidos<b>5</b></span><span class="aba">Pauta</span><span class="aba">Ao vivo</span><span class="aba">Tribunais</span><span class="aba">Senhas</span><span class="aba">Configurações</span></nav>' +
      '<span class="no-ar"><i></i>5 tribunais no ar · 1 em manutenção</span><span class="ver">v1.12.1</span></header>';
  }
  /* o campo de perguntar e os dois botões do pedido que falhou também são os mesmos */
  function pergunta() {
    return '<div class="perg"><span class="perg-t">Nome ou número do processo, e a pergunta</span><span class="perg-b">Perguntar</span></div>';
  }
  function falha() {
    return '<div class="falha"><div class="falha-c">Precisa de você · 1</div><div class="falha-n">' + FALHA.nome + '<span>' + FALHA.proc + ' · ' + FALHA.trib + '</span></div>' +
      '<p class="falha-m">' + FALHA.motivo + '</p><div class="falha-b"><span class="bt on">Enviar PDF do processo</span><span class="bt">Tentar de novo</span></div></div>';
  }

  var O = W.ONO = { PEDIDOS: PEDIDOS, FALHA: FALHA, DOCS: DOCS, ACHADO: ACHADO, FONTE: FONTE, CICLO: CICLO, cena: cena, topo: topo, pergunta: pergunta, falha: falha, dir: {},
    u: { lim: lim, rampa: rampa, inout: inout, sai: sai, mola: mola, txt: txt, dois: dois } };

  var t0 = null, fixo = null;
  function quadro() {
    W.requestAnimationFrame(quadro);
    var a = performance.now(), d = O.dir[R.getAttribute('data-dir')];
    if (t0 === null) t0 = a;
    if (d && d.pinta) d.pinta(cena(fixo !== null ? fixo : a - t0), a);
  }
  O.fixa = function (ms) { fixo = ms; };                      /* para fotografar: congela a encenação num instante */
  O.zera = function () { fixo = null; t0 = performance.now(); };

  function cabe() {
    var m = D.getElementById('moldura'), p = D.getElementById('palco'), w = m.clientWidth, h = m.clientHeight, k = Math.min(w / 1366, h / 768);
    if (!(k > 0)) k = 1;
    p.style.transform = 'translate(' + Math.max(0, (w - 1366 * k) / 2).toFixed(1) + 'px,' + Math.max(0, (h - 768 * k) / 2).toFixed(1) + 'px) scale(' + k.toFixed(4) + ')';
  }
  function marca() {
    [].forEach.call(D.querySelectorAll('#troca button'), function (b) {
      b.classList.toggle('on', b.getAttribute('data-ir') === R.getAttribute('data-dir') || b.getAttribute('data-luz') === R.getAttribute('data-luz'));
    });
  }
  O.vai = function (dir, luz) { if (dir) R.setAttribute('data-dir', dir); if (luz) R.setAttribute('data-luz', luz); marca(); };

  O.comeca = function () {
    ['a', 'b', 'c', 'r'].forEach(function (k) { if (O.dir[k] && O.dir[k].monta && D.getElementById('dir-' + k)) O.dir[k].monta(D.getElementById('dir-' + k)); });
    var h = (location.hash || '').slice(1).toLowerCase().split(/[&\-,]/);
    h.forEach(function (x) {
      if (x === 'a' || x === 'b' || x === 'c' || x === 'r') R.setAttribute('data-dir', x);
      if (x === 'escuro' || x === 'claro') R.setAttribute('data-luz', x);
      if (x === 'gif') R.classList.add('v-gif');
      if (/^t\d+$/.test(x)) fixo = +x.slice(1);
    });
    [].forEach.call(D.querySelectorAll('#troca button'), function (b) {
      b.addEventListener('click', function () { O.vai(b.getAttribute('data-ir'), b.getAttribute('data-luz')); });
    });
    marca(); cabe(); W.addEventListener('resize', cabe);
    try { if (fixo === null && W.matchMedia('(prefers-reduced-motion: reduce)').matches) fixo = 8400; } catch (e) {}
    quadro();
    W.__pronto = true;
  };
})(window, document);
