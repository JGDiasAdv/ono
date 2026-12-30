/* ONO · aba Tribunais · mundo do mapa. Prévia de design: os tribunais e as situações são de exemplo.
   A rede sai dos óculos do ONO: uma linha por sistema, uma parada por tribunal. O carrinho vai até o tribunal que
   está sendo consultado e os documentos voltam pela linha, um a um. Tribunal em manutenção é parada interditada. */
(function (W, D) {
  'use strict';
  var O = W.ONO, U = O.u, R = {};
  var LIN = {
    pje: [[124, 266], [196, 266], [330, 132], [430, 132]], pje2: [[430, 132], [620, 132]],
    tj: [[124, 274], [236, 274], [300, 210], [540, 210]], jus: [[124, 282], [680, 282]],
    eproc: [[124, 290], [236, 290], [300, 354], [500, 354]], esaj: [[124, 298], [196, 298], [330, 432], [640, 432]]
  };
  var TRIBS = [
    { id: 'trt6', nome: 'TRT-6', sis: 'PJe', l: 'pje', x: 430, y: 132, cima: 1, sit: 'No ar', det: 'Conferido há 2 min' },
    { id: 'trt2', nome: 'TRT-2', sis: 'PJe', l: 'pje', x: 620, y: 132, cima: 1, cls: 'manut', sit: 'Em manutenção', det: '1 pedido esperando. O ONO tenta de novo quando voltar.' },
    { id: 'tjpe', nome: 'TJPE', sis: 'PJe do TJ', l: 'tj', x: 540, y: 210, cima: 1, sit: 'No ar', det: 'Conferido há 2 min' },
    { id: 'jus', nome: 'Jus.br', sis: 'Portal nacional', l: 'jus', x: 680, y: 282, cima: 1, sit: 'No ar', det: 'Para os tribunais sem acesso próprio no ONO.' },
    { id: 'trf4', nome: 'TRF-4', sis: 'eproc', l: 'eproc', x: 500, y: 354, sit: 'No ar', det: 'Conferido há 2 min' },
    { id: 'tjsp', nome: 'TJSP', sis: 'e-SAJ', l: 'esaj', x: 640, y: 432, cls: 'rec', sit: 'No ar', det: 'Recusou 1 consulta hoje.' }
  ];
  var TREM = '<g class="trem"><rect x="-18" y="-10" width="36" height="20" rx="10"/><circle cx="-7" cy="0" r="3.5"/><circle cx="7" cy="0" r="3.5"/></g>';

  function d(p) { return 'M' + p.map(function (q) { return q[0] + ' ' + q[1]; }).join('L'); }
  function comp(p) { var s = 0, i; for (i = 1; i < p.length; i++) s += Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1]); return s; }
  /* o ponto que fica a s pixels do começo da linha */
  function em(p, s) {
    var i, l, k;
    for (i = 1; i < p.length; i++) {
      l = Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1]);
      if (s <= l || i === p.length - 1) { k = U.lim(s / l, 0, 1); return [p[i - 1][0] + (p[i][0] - p[i - 1][0]) * k, p[i - 1][1] + (p[i][1] - p[i - 1][1]) * k]; }
      s -= l;
    }
  }
  var L1 = comp(LIN.pje), C1 = L1 - 32, C2 = comp(LIN.eproc) - 32;      /* o carrinho para um pouco antes da parada */

  function monta(el) {
    var s = '', docs = '', i;
    ['pje2', 'esaj', 'eproc', 'jus', 'tj', 'pje'].forEach(function (k) {
      s += '<path class="l ' + (k === 'pje2' ? 'off' : 'l-' + k) + '" pathLength="1" d="' + d(LIN[k]) + '"/>';
    });
    for (i = 0; i < 6; i++) docs += '<rect class="doc" x="-5" y="-6" width="10" height="12" rx="2"/>';
    s += '<g class="docs">' + docs + '</g><g class="anda">' + TREM + '</g>';
    TRIBS.forEach(function (t) {
      var yn = t.cima ? t.y - 34 : t.y + 34, ys = t.cima ? t.y - 20 : t.y + 48;
      s += '<g class="par l-' + t.l + '"><circle class="est" cx="' + t.x + '" cy="' + t.y + '" r="10"/>' +
        (t.cls === 'manut' ? '<circle class="inter" cx="' + t.x + '" cy="' + t.y + '" r="13"/><path class="inter-p" d="M' + (t.x - 4) + ' ' + (t.y - 5) + 'v10M' + (t.x + 4) + ' ' + (t.y - 5) + 'v10"/>' : '') +
        (t.cls === 'rec' ? '<circle class="selo" cx="' + (t.x + 13) + '" cy="' + (t.y - 13) + '" r="8"/><text class="selo-t" x="' + (t.x + 13) + '" y="' + (t.y - 9.5) + '">1</text>' : '') +
        '<text x="' + t.x + '" y="' + yn + '">' + t.nome + '</text><text class="s" x="' + t.x + '" y="' + ys + '">' + t.sis + '</text></g>';
    });
    s += '<circle class="hub" cx="62" cy="282" r="22"/><circle class="hub" cx="116" cy="282" r="22"/><path class="hub-p" d="M82.6 273.6Q89 267 95.4 273.6"/><text x="89" y="334">ONO</text>';
    el.innerHTML = O.topo('tribunais') +
      '<div class="c-cab"><div class="c-rot"><i></i><span>Rede de tribunais · conferida há 2 min</span></div><div class="c-tit">5 no ar, 1 em manutenção</div></div><span class="t-bt">Conferir agora</span>' +
      '<div class="t-mapa"><svg viewBox="0 0 776 564" aria-hidden="true">' + s + '</svg></div>' +
      '<div class="t-lista">' + TRIBS.map(function (t) {
        return '<div class="t-lin l-' + t.l + (t.cls ? ' ' + t.cls : '') + '" data-id="' + t.id + '"><i class="chip"></i><span class="quem"><b>' + t.nome + '</b><span>' + t.sis + '</span></span>' +
          '<span class="sit"><b>' + t.sit + '</b><small>' + t.det + '</small></span></div>';
      }).join('') + '<p class="t-nota">O ONO confere quem está no ar antes de cada consulta. Tribunal parado não vira falha: o pedido espera e volta para a fila sozinho.</p></div>';
    R.l = el.querySelectorAll('.t-mapa .l'); R.par = el.querySelectorAll('.t-mapa .par'); R.est = el.querySelectorAll('.t-mapa .est');
    R.anda = el.querySelector('.anda'); R.doc = el.querySelectorAll('.doc');
    R.a = el.querySelector('.t-lin[data-id=trt6]'); R.ab = R.a.querySelector('.sit b'); R.as = R.a.querySelector('.sit small');
    R.b = el.querySelector('.t-lin[data-id=trf4]'); R.bb = R.b.querySelector('.sit b'); R.bs = R.b.querySelector('.sit small');
    R.lin = el.querySelectorAll('.t-lin, .t-nota');
  }

  function pinta(e, a, desde) {
    var i, v, p, s, q, q2, ang, t = e.t, seg = t >= 8800, pts = seg ? LIN.eproc : LIN.pje, lado;
    /* a entrada: as linhas saem dos óculos e as paradas aparecem */
    for (i = 0; i < R.l.length; i++) R.l[i].style.strokeDashoffset = (1 - U.inout(U.rampa(desde, 450 + (i ? 0 : 700) + i * 70, 1350 + (i ? 0 : 500) + i * 70))).toFixed(4);
    for (i = 0; i < R.par.length; i++) {
      v = U.rampa(desde, 1150 + i * 110, 1600 + i * 110);
      R.par[i].style.opacity = U.rampa(v, 0, .4).toFixed(3); R.est[i].setAttribute('r', (10 * U.mola(v)).toFixed(2));
    }
    for (i = 0; i < R.lin.length; i++) {
      v = U.sai(U.rampa(desde, 600 + i * 110, 1200 + i * 110));
      R.lin[i].style.transform = 'translateX(' + ((1 - v) * 32).toFixed(1) + 'px)'; R.lin[i].style.opacity = v.toFixed(3);
    }
    /* o carrinho: vai ao TRT-6 buscar os autos do pedido 3; depois, ao TRF-4, pelo pedido seguinte */
    s = seg ? C2 * (U.inout(e.prox) - U.inout(e.fim)) : C1 * (U.inout(e.loc) - U.inout(U.rampa(t, 4700, 5400)));
    p = em(pts, s); q = em(pts, Math.max(0, s - 10)); q2 = em(pts, s + 10);
    ang = Math.atan2(q2[1] - q[1], q2[0] - q[0]) * 180 / Math.PI;
    R.anda.setAttribute('transform', 'translate(' + p[0].toFixed(1) + ' ' + p[1].toFixed(1) + ') rotate(' + ang.toFixed(1) + ')');
    R.anda.style.opacity = (U.rampa(s, 4, 30) * U.rampa(desde, 1500, 1900)).toFixed(3);
    for (i = 0; i < 6; i++) {
      v = e.doc[i]; p = em(LIN.pje, L1 * (1 - U.inout(v)));
      R.doc[i].setAttribute('transform', 'translate(' + p[0].toFixed(1) + ' ' + p[1].toFixed(1) + ')');
      R.doc[i].style.opacity = U.lim(U.rampa(v, 0, .12) - U.rampa(v, .86, 1), 0, 1).toFixed(3);
    }
    lado = e.fase === 'localizar' || e.fase === 'baixar';
    R.a.classList.toggle('agora', lado);
    U.txt(R.ab, lado ? 'Consultando agora' : 'No ar');
    U.txt(R.as, e.fase === 'localizar' ? 'Abrindo o processo.' : e.fase === 'baixar' ? 'Baixando ' + U.dois(e.ndocs) + ' de 06 documentos.' : 'Conferido agora há pouco');
    lado = e.prox > .4 && e.fim < .5;
    R.b.classList.toggle('agora', lado);
    U.txt(R.bb, lado ? 'Consultando agora' : 'No ar'); U.txt(R.bs, lado ? 'Abrindo o processo.' : 'Conferido há 2 min');
  }

  O.tela.tribunais = { monta: monta, pinta: pinta };
})(window, document);
