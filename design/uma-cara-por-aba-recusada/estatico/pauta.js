/* ONO · aba Pauta · mundo do mapa. Prévia de design: as audiências são de exemplo.
   O dia é uma linha, das 8h às 17h, e cada audiência é uma parada. Quando a aba abre, o carrinho percorre o dia
   e as paradas vão aparecendo. A das 9h40 é a que o pedido de hoje achou nos autos. */
(function (W, D) {
  'use strict';
  var O = W.ONO, U = O.u, R = {}, X0 = 64, X1 = 1238, Y = 254, H0 = 8, H1 = 17;
  var AUD = [
    { h: 8.5, hora: '8h30', tipo: 'Una', nome: 'JOANA EXEMPLO BRITO', vara: '1ª Vara do Trabalho do Recife', modo: 'Presencial' },
    { h: 9 + 40 / 60, hora: '9h40', tipo: 'Instrução', nome: 'CARLA MODELO LIMA', vara: '3ª Vara do Trabalho do Recife', modo: 'Presencial', hoje: 1 },
    { h: 11, hora: '11h00', tipo: 'Conciliação', nome: 'GUSTAVO AMOSTRA REIS', vara: '2ª Vara do Trabalho de Olinda', modo: 'Por vídeo' },
    { h: 14, hora: '14h00', tipo: 'Instrução', nome: 'HELENA TESTE PIRES', vara: '5ª Vara do Trabalho do Recife', modo: 'Presencial' },
    { h: 15.5, hora: '15h30', tipo: 'Una', nome: 'IGOR MODELO SALES', vara: '4ª Vara do Trabalho do Recife', modo: 'Por vídeo' }
  ];
  var DIAS = [['Seg', '08', 2], ['Ter', '09', 4], ['Qua', '10', 0], ['Qui', '11', 3], ['Sex', '12', 5]];
  var TREM = '<g class="trem"><rect x="-18" y="-10" width="36" height="20" rx="10"/><circle cx="-7" cy="0" r="3.5"/><circle cx="7" cy="0" r="3.5"/></g>';
  function xh(h) { return X0 + (h - H0) * (X1 - X0) / (H1 - H0); }

  function monta(el) {
    var s = '<path class="base" d="M' + X0 + ' ' + Y + 'H' + X1 + '"/><path class="feita" d="M' + X0 + ' ' + Y + 'H' + X0 + '"/>', c = '', h, x;
    for (h = H0; h <= H1; h++) s += '<path class="tk" d="M' + xh(h).toFixed(1) + ' ' + (Y + 8) + 'v6"/>' + (h === 14 ? '' : '<text x="' + xh(h).toFixed(1) + '" y="' + (Y + 30) + '">' + h + 'h</text>');   /* às 14h a haste da audiência passa por cima */
    AUD.forEach(function (a, j) {
      var cima = j % 2 === 0;
      x = xh(a.h);
      s += '<g class="pp"><path class="haste" d="M' + x.toFixed(1) + ' ' + Y + 'V' + (cima ? Y - 40 : Y + 40) + '"/><circle class="par" cx="' + x.toFixed(1) + '" cy="' + Y + '" r="10"/></g>';
      c += '<div class="p-card' + (a.hoje ? ' hoje' : '') + '" style="left:' + U.lim(x - 116, 16, 1054).toFixed(0) + 'px;top:' + (cima ? Y - 40 - 152 : Y + 40) + 'px"><div class="h">' + a.hora + '<em>' + a.tipo + '</em></div>' +
        '<b>' + a.nome + '</b><span>' + a.vara + '</span><small>' + a.modo + (a.hoje ? ' · pedido de hoje' : ' · TRT-6') + '</small></div>';
    });
    s += '<g class="anda">' + TREM + '</g>';
    el.innerHTML = O.topo('pauta') +
      '<div class="c-cab"><div class="c-rot"><i></i><span>Pauta · TRT-6 · buscada hoje, às 7h02</span></div><div class="c-tit">Sexta, 12/02/2027 · 5 audiências</div></div><span class="t-bt">Buscar a pauta de novo</span>' +
      '<div class="p-dias">' + DIAS.map(function (d, i) { return '<span class="p-dia' + (i === 4 ? ' on' : '') + '">' + d[0] + ' ' + d[1] + '<b>' + (d[2] || '—') + '</b></span>'; }).join('') + '</div>' +
      '<div class="p-linha"><svg viewBox="0 0 1302 508" aria-hidden="true">' + s + '</svg>' + c + '</div>';
    R.feita = el.querySelector('.p-linha .feita'); R.anda = el.querySelector('.p-linha .anda'); R.pp = el.querySelectorAll('.pp'); R.par = el.querySelectorAll('.p-linha .par');
    R.haste = el.querySelectorAll('.haste'); R.card = el.querySelectorAll('.p-card');
  }

  function pinta(e, a, desde) {
    var p = U.inout(U.rampa(desde, 500, 3000)), xc = X0 + (X1 - X0) * p, i, v, cima;
    R.feita.setAttribute('d', 'M' + X0 + ' ' + Y + 'H' + xc.toFixed(1));
    R.anda.setAttribute('transform', 'translate(' + xc.toFixed(1) + ' ' + Y + ')');
    R.anda.style.opacity = (U.rampa(desde, 350, 600) * (1 - U.rampa(p, .95, 1))).toFixed(3);
    for (i = 0; i < AUD.length; i++) {
      v = U.sai(U.lim((xc - xh(AUD[i].h)) / 110, 0, 1)); cima = i % 2 === 0;
      R.pp[i].style.opacity = U.rampa(v, 0, .3).toFixed(3); R.par[i].setAttribute('r', (10 * U.mola(U.rampa(v, 0, .7))).toFixed(2));
      R.haste[i].setAttribute('d', 'M' + xh(AUD[i].h).toFixed(1) + ' ' + Y + 'V' + (Y + (cima ? -40 : 40) * v).toFixed(1));
      R.card[i].style.opacity = U.rampa(v, .25, 1).toFixed(3);
      R.card[i].style.transform = 'translateY(' + ((1 - v) * (cima ? 16 : -16)).toFixed(1) + 'px)';
    }
  }

  O.tela.pauta = { monta: monta, pinta: pinta };
})(window, document);
