/* ONO · proposta C · Linha. Prévia de design: dados de exemplo.
   Cada pedido é uma linha com quatro paradas. O carrinho (o próprio ONO: duas rodas e um corpo) sai da origem,
   vai até Localizar, anda um pouco a cada documento que chega até Baixar, segue lendo e escrevendo até Responder
   e chega em Pronto, onde a resposta aparece como um bilhete. A cor da linha é o sistema do tribunal. */
(function (W, D) {
  'use strict';
  var O = W.ONO, U = O.u, P3 = O.PEDIDOS[2], R = {};
  var X0 = 12, XS = [140, 300, 460, 548], NOMES = ['Localizar', 'Baixar', 'Responder', 'Pronto'], SIS = { pje: 'PJe', tj: 'PJe do TJ', eproc: 'eproc', esaj: 'e-SAJ' };

  var SIMB = '<svg class="c-simb" viewBox="0 0 44 40" aria-hidden="true"><path class="t" d="M11 28L33 12"/><circle class="e" cx="11" cy="28" r="7"/><circle class="e" cx="33" cy="12" r="7"/><circle class="pt" cx="11" cy="28" r="2.4"/></svg>';
  var ARO = '<svg viewBox="0 0 28 28" width="28" aria-hidden="true"><circle class="aro" cx="14" cy="14" r="11"/></svg>';
  var NOME = '<span class="c-nome" role="img" aria-label="ONO">' + ARO + '<svg viewBox="0 0 26 28" width="26" aria-hidden="true"><path class="n" d="M4 25V3l18 22V3"/></svg>' + ARO + '</span>';
  var TREM = '<g class="trem"><rect x="-18" y="-10" width="36" height="20" rx="10"/><circle cx="-7" cy="0" r="3.5"/><circle cx="7" cy="0" r="3.5"/></g>';

  /* a linha de um pedido parado: ate = até onde a cor vai; feitas = quantas paradas já passaram */
  function rota(y, ate, feitas, extra) {
    var s = '<svg viewBox="0 0 560 ' + (y * 2) + '" aria-hidden="true"><path class="base" d="M' + X0 + ' ' + y + 'H' + XS[3] + '"/>' +
      (ate > X0 ? '<path class="feita" d="M' + X0 + ' ' + y + 'H' + ate + '"/>' : '') + '<path class="ini' + (ate > X0 ? ' on' : '') + '" d="M' + X0 + ' ' + (y - 9) + 'V' + (y + 9) + '"/>', i;
    for (i = 0; i < 4; i++) s += '<circle class="par' + (i < feitas ? ' on' : '') + (i === 3 && feitas === 4 ? ' fim' : '') + '" cx="' + XS[i] + '" cy="' + y + '" r="8"/>' +
      (i === 3 ? '<path class="visto" d="M' + (XS[3] - 4) + ' ' + y + 'l3 3 5-6"/>' : '');
    return s + (extra || '') + '</svg>';
  }
  function linha(p) {
    var r = p.estado === 'pronto' ? rota(32, XS[3], 4)
      : p.estado === 'espera' ? rota(32, 236, 1, '<g transform="translate(236 32)">' + TREM + '</g><circle class="inter" cx="' + XS[1] + '" cy="32" r="11"/><path class="inter-p" d="M' + (XS[1] - 3.5) + ' 27.5v9M' + (XS[1] + 3.5) + ' 27.5v9"/>')
      : rota(32, X0, 0, '<g transform="translate(' + (X0 + 18) + ' 32)">' + TREM + '</g>');
    return '<div class="c-lin ' + p.estado + ' l-' + p.linha + '" data-id="' + p.id + '"><span class="quem"><b>' + p.nome + '</b><span>' + p.proc + ' · <i>' + p.trib + '</i></span></span>' + r +
      '<span class="oque"><small>' + p.pergunta + '</small><span>' + (p.estado === 'pronto' ? p.resposta : p.estado === 'espera' ? p.motivo : 'Na fila') + '</span></span></div>';
  }
  function agora() {
    var tq = '', i;
    for (i = 0; i < 6; i++) tq += '<rect class="tq" x="' + (XS[0] + (i + 1) * 160 / 6 - 9).toFixed(1) + '" y="76" width="18" height="4" rx="2"/>';
    return '<div class="c-lin agora l-pje" data-id="p3"><span class="quem"><b>' + P3.nome + '</b><span>' + P3.proc + ' · <i>' + P3.trib + '</i></span><br><em>' + P3.pergunta + '</em></span>' +
      '<svg viewBox="0 0 560 136" aria-hidden="true"><path class="base" d="M' + X0 + ' 56H' + XS[3] + '"/><path class="feita" d="M' + X0 + ' 56H' + X0 + '"/><path class="ini on" d="M' + X0 + ' 47V65"/>' +
      NOMES.map(function (n, i) { return '<circle class="par" cx="' + XS[i] + '" cy="56" r="8"/>' + (i === 3 ? '<path class="visto" d="M' + (XS[3] - 4) + ' 56l3 3 5-6"/>' : ''); }).join('') +
      tq + '<text class="leg-t" x="220" y="100"></text><g class="anda">' + TREM + '</g></svg>' +
      '<span class="oque"><div class="c-prox"><small>Próxima parada</small><b></b><span></span></div>' +
      '<div class="c-bil"><div class="toco">✓</div><div class="corpo"><small>Chegou · resposta conferida</small><b>' + P3.resposta + '</b><span>Fonte: ' + O.FONTE + '</span></div></div></span></div>';
  }
  function falhou() {
    var F = O.FALHA;
    return '<div class="c-lin falhou l-esaj"><span class="quem"><small>Precisa de você · 1</small><b>' + F.nome + '</b><span>' + F.proc + ' · <i>' + F.trib + '</i></span></span>' +
      rota(52, 236, 1, '<circle class="corte" cx="236" cy="52" r="11"/><path class="corte-x" d="M232 48l8 8M240 48l-8 8"/>') +
      '<span class="oque"><p>' + F.motivo + '</p><div class="bts"><span class="bt on">Enviar PDF do processo</span><span class="bt">Tentar de novo</span></div></span></div>';
  }

  function monta(el) {
    var P = O.PEDIDOS;
    el.innerHTML = O.topo(SIMB, NOME) +
      '<div class="c-cab"><div class="c-rot"><i></i><span>Linha TRT-6 · pedido 3 de 5</span></div><div class="c-tit"></div></div>' + O.pergunta() +
      '<div class="c-rede"><div class="c-col"><span class="c-cont"></span><span class="par">' + NOMES.map(function (n, i) { return '<span style="left:' + XS[i] + 'px">' + n + '</span>'; }).join('') + '</span>' +
      '<span class="leg">' + ['pje', 'tj', 'eproc', 'esaj'].map(function (k) { return '<span class="l-' + k + '"><i></i>' + SIS[k] + '</span>'; }).join('') + '</span></div>' +
      linha(P[0]) + linha(P[1]) + agora() + linha(P[3]) + linha(P[4]) + falhou() + '</div>';
    R.tit = el.querySelector('.c-tit'); R.cont = el.querySelector('.c-cont');
    R.l3 = el.querySelector('.c-lin.agora'); R.feita = R.l3.querySelector('.feita'); R.par = R.l3.querySelectorAll('.par'); R.tq = R.l3.querySelectorAll('.tq');
    R.anda = R.l3.querySelector('.anda'); R.leg = R.l3.querySelector('.leg-t'); R.prox = R.l3.querySelector('.c-prox'); R.pb = R.prox.querySelector('b'); R.ps = R.prox.querySelector('span');
    R.bil = R.l3.querySelector('.c-bil');
    R.l5 = el.querySelector('.c-lin[data-id=p5]'); R.l5o = R.l5.querySelector('.oque span'); R.simb = el.querySelector('.c-simb');
  }

  /* onde o carrinho está, em pixels ao longo da linha */
  function onde(e) {
    var x = X0, d = 0, i;
    x += (XS[0] - X0) * U.inout(e.loc);
    for (i = 0; i < 6; i++) d += U.inout(e.doc[i]);
    x += (XS[1] - XS[0]) * d / 6;
    x += (XS[2] - XS[1]) * (.68 * U.inout(e.le) + .32 * U.inout(e.resp));
    x += (XS[3] - XS[2]) * U.inout(U.rampa(e.t, 8000, 8380));
    return X0 + (x - X0) * (1 - U.inout(e.fim));
  }

  /* o símbolo: um ponto vai de uma parada à outra */
  function mexe(svg, e) {
    var p = (onde(e) - X0) / (XS[3] - X0), pt = svg.querySelector('.pt');
    pt.setAttribute('cx', (11 + 22 * p).toFixed(2)); pt.setAttribute('cy', (28 - 16 * p).toFixed(2));
  }

  function pinta(e) {
    var x = onde(e), t = e.t, i, chegou = U.rampa(t, 8380, 8700) * (1 - U.rampa(t, 11100, 11400)), s;
    U.txt(R.tit, e.passo);
    U.txt(R.cont, 'Pedidos de hoje · 5 · ' + e.prontos + ' prontos');
    R.feita.setAttribute('d', 'M' + X0 + ' 56H' + x.toFixed(1));
    for (i = 0; i < 4; i++) { R.par[i].classList.toggle('on', x >= XS[i] - 1); if (i === 3) R.par[i].classList.toggle('fim', x >= XS[3] - 1); }
    for (i = 0; i < 6; i++) R.tq[i].classList.toggle('on', x >= XS[0] + (i + 1) * 160 / 6 - 1);
    R.anda.setAttribute('transform', 'translate(' + x.toFixed(1) + ' 56)');
    R.anda.style.opacity = (1 - chegou).toFixed(3);
    s = e.fase === 'baixar' ? U.dois(e.ndocs) + ' de 06 documentos' : e.fase === 'ler' ? 'lendo os autos' : e.fase === 'escrever' ? 'escrevendo a resposta' : e.fase === 'localizar' ? 'localizando' : '';
    U.txt(R.leg, s); R.leg.setAttribute('x', U.lim(x, 70, 490).toFixed(1));
    R.leg.style.opacity = (e.fase === 'vez' || e.fase === 'pronto' ? 0 : 1);
    i = e.fase === 'vez' || e.fase === 'localizar' ? 0 : e.fase === 'baixar' ? 1 : e.fase === 'pronto' ? 3 : 2;
    U.txt(R.pb, NOMES[i]);
    U.txt(R.ps, e.fase === 'vez' ? 'Na vez. Sai em instantes.' : e.fase === 'localizar' ? 'Procurando o processo pelo nome.' : e.fase === 'baixar' ? 'Baixando os autos no TRT-6: ' + e.ndocs + ' de 6 documentos.'
      : e.fase === 'ler' ? 'Lendo os 6 documentos dos autos.' : e.fase === 'escrever' ? 'Escrevendo a resposta.' : 'Conferindo a resposta.');
    R.prox.style.opacity = (1 - chegou).toFixed(3);
    R.prox.style.transform = 'translateY(-50%) translateX(' + (chegou * -16).toFixed(1) + 'px)';
    R.bil.style.opacity = chegou.toFixed(3);
    R.bil.style.transform = 'translateY(-50%) translateX(' + ((1 - U.sai(chegou)) * 24).toFixed(1) + 'px)';
    s = e.prox > .4 && e.fim < .5;
    R.l5.classList.toggle('vez', s); U.txt(R.l5o, s ? 'Na vez' : 'Na fila');
    mexe(R.simb, e);
  }

  /* a linha pequena do quadro "As três": o mesmo carrinho, no mesmo relógio */
  var MINI = '<svg viewBox="-12 0 604 72" aria-hidden="true"><path class="base" d="M' + X0 + ' 28H' + XS[3] + '"/><path class="feita" d="M' + X0 + ' 28H' + X0 + '"/><path class="ini on" d="M' + X0 + ' 19V37"/>' +
    NOMES.map(function (n, i) { return '<circle class="par" cx="' + XS[i] + '" cy="28" r="8"/>' + (i === 3 ? '<path class="visto" d="M' + (XS[3] - 4) + ' 28l3 3 5-6"/>' : '') + '<text class="leg-t" x="' + XS[i] + '" y="62">' + n + '</text>'; }).join('') +
    '<g class="anda">' + TREM + '</g></svg>';
  function mini(svg, e) {
    var x = onde(e), i, p = svg.querySelectorAll('.par'), chegou = U.rampa(e.t, 8380, 8700) * (1 - U.rampa(e.t, 11100, 11400));
    svg.querySelector('.feita').setAttribute('d', 'M' + X0 + ' 28H' + x.toFixed(1));
    for (i = 0; i < 4; i++) { p[i].classList.toggle('on', x >= XS[i] - 1); if (i === 3) p[i].classList.toggle('fim', x >= XS[3] - 1); }
    svg.querySelector('.anda').setAttribute('transform', 'translate(' + x.toFixed(1) + ' 28)'); svg.querySelector('.anda').style.opacity = (1 - chegou).toFixed(3);
  }

  O.dir.c = { monta: monta, pinta: pinta, simbolo: SIMB, nome: NOME, mexe: mexe, MINI: MINI, mini: mini };
})(window, document);
