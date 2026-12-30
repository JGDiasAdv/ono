/* ONO · aba Ao vivo · mundo da máquina. Prévia de design: dados de exemplo.
   A leitora tem dois carretéis e uma janela. Baixar grava os autos no filme, um quadro por documento; ler volta o
   filme e passa quadro a quadro pela janela, até o que responde; a resposta é escrita no visor de baixo.
   Ao lado, a fita com o que o ONO está fazendo, linha por linha, no mesmo relógio. */
(function (W, D) {
  'use strict';
  var O = W.ONO, U = O.u, P3 = O.PEDIDOS[2], R = {}, PASSO = O.PASSO, GRAU = O.GRAU, ALT = 40, CABEM = 10;

  var CARRETEL = '<svg viewBox="0 0 96 96" aria-hidden="true"><circle class="prato" cx="48" cy="48" r="46"/><circle class="rolo" cx="48" cy="48" r="30"/>' +
    '<g class="gira"><path class="fenda" d="M48 30V10"/><path class="fenda" d="M48 30V10" transform="rotate(120 48 48)"/><path class="fenda" d="M48 30V10" transform="rotate(240 48 48)"/></g><circle class="miolo" cx="48" cy="48" r="9"/></svg>';
  var GLIFO = '<svg viewBox="0 0 32 32" aria-hidden="true"><circle class="aro" cx="16" cy="16" r="13"/></svg>';

  /* a fita: o instante em que cada linha aparece, e o que ela diz */
  var FITA = [[300, 'Carla Modelo Lima entrou na vez. Pedido 3 de 5.'], [620, 'Procurando o processo pelo nome.'], [1450, 'Achou o processo ' + P3.proc + ', no TRT-6.']];
  O.DOCS.forEach(function (d, i) { FITA.push([1850 + i * 500, 'Baixou o documento ' + U.dois(i + 1) + ' de 06: ' + d + '.']); });
  FITA.push([4780, 'Passou os 6 documentos para texto.'], [5050, 'Lendo os autos.'], [6560, 'Achou a resposta no ' + O.FONTE + '.'], [7050, 'Escrevendo a resposta.'],
    [8050, 'Conferiu a resposta. Pronto.'], [9300, 'Próximo da fila: Elisa Teste Moura, no TRF-4.']);

  function barras(i, n) { var s = '', l; for (l = 0; l < n; l++) s += '<i style="width:' + (60 + ((i * 41 + l * 53) % 40)) + '%"></i>'; return s; }
  function pagina(i) {
    return '<div class="b-pag"><div class="c"><h3><span>Quadro ' + U.dois(i + 1) + '</span><span>' + U.dois(i + 1) + ' de 06</span></h3><h4>' + O.DOCS[i] + '</h4><div class="ls">' +
      (i === 5 ? barras(i, 2) + '<p class="ach"><span>' + O.ACHADO + '</span></p>' + barras(i + 1, 3) : barras(i, 8)) + '</div></div></div>';
  }
  function hora(ms) { var s = Math.round(ms / 250); return '09:41:' + U.dois(s % 60); }

  function monta(el) {
    var q = '', pg = '', i;
    for (i = 0; i < 6; i++) { q += '<span class="b-q' + (i === 5 ? ' ach' : '') + '"><i></i></span>'; pg += pagina(i); }
    el.innerHTML = O.topo('aovivo') +
      '<div class="b-maq"><div class="b-rot"><span>Leitora 1 · pedido 3 de 5</span><span>TRT-6 no ar</span></div><div class="b-tit"></div>' +
      '<div class="b-passos"><span>Localizar</span><span>Baixar</span><span>Responder</span><span>Pronto</span></div>' +
      '<div class="b-fita"><span class="b-furos"></span>' + q + '</div><span class="b-car e">' + CARRETEL + '</span><span class="b-car d">' + CARRETEL + '</span><span class="b-jan"></span>' +
      '<div class="b-tela">' + pg + '<div class="b-loc"><small>Processo</small><span></span></div><div class="b-pe"><b></b><span></span></div></div>' +
      '<div class="b-visor"><div><small>Pergunta</small><span>' + P3.pergunta + ' · Carla Modelo Lima</span></div><div class="r"><small>Resposta</small><span></span></div>' +
      '<div class="f"><small></small><span>Fonte: ' + O.FONTE + ' · quadro 06</span><b>✓ CONFERIDA</b></div></div></div>' +
      '<div class="b-dir v-dir"><div class="b-cab"><span>O que o ONO está fazendo agora</span><span>3 leitoras · 1 trabalhando</span></div>' +
      '<div class="v-fita"><div class="v-rol">' + FITA.map(function (f) { return '<p><time>' + hora(f[0]) + '</time><span>' + f[1] + '</span></p>'; }).join('') + '</div></div>' +
      '<div class="b-cab"><span>As outras leitoras</span><span>Até 3 ao mesmo tempo</span></div>' +
      '<div class="v-outras"><div class="v-lt">' + GLIFO + '<span><b>Leitora 2</b><small>Livre. Entra quando chegar outro pedido.</small></span></div>' +
      '<div class="v-lt">' + GLIFO + '<span><b>Leitora 3</b><small>Livre.</small></span></div></div>' +
      '<div class="v-bts"><span class="bt">Cancelar esta consulta</span></div></div>';
    R.tit = el.querySelector('.b-tit'); R.passos = el.querySelectorAll('.b-passos span'); R.q = el.querySelectorAll('.b-q'); R.qi = el.querySelectorAll('.b-q i');
    R.furos = el.querySelector('.b-furos'); R.ge = el.querySelector('.b-car.e .gira'); R.gd = el.querySelector('.b-car.d .gira');
    R.re = el.querySelector('.b-car.e .rolo'); R.rd = el.querySelector('.b-car.d .rolo');
    R.pag = el.querySelectorAll('.b-pag'); R.pc = el.querySelectorAll('.b-pag .c'); R.ach = el.querySelector('.b-pag .ach span');
    R.loc = el.querySelector('.b-loc'); R.locn = R.loc.querySelector('span'); R.pe = el.querySelector('.b-pe b'); R.peq = el.querySelector('.b-pe span');
    R.resp = el.querySelector('.b-visor .r span'); R.fonte = el.querySelector('.b-visor .f'); R.conf = R.fonte.querySelector('b');
    R.rol = el.querySelector('.v-rol'); R.ln = el.querySelectorAll('.v-rol p');
  }
  function gira(g, graus, cx) { if (g) g.setAttribute('transform', 'rotate(' + graus.toFixed(1) + ' ' + cx + ' ' + cx + ')'); }

  function pinta(e) {
    var i, t = e.t, k = O.filme(e), some = 1 - e.fim, rec, s, n, v, soma = 0, ult = -1;
    U.txt(R.tit, e.passo);
    for (i = 0; i < 4; i++) { R.passos[i].classList.toggle('feito', e.etapa > i + 1 || (i === 3 && e.pronto)); R.passos[i].classList.toggle('agora', e.etapa === i + 1 && !(i === 3 && e.pronto)); }
    for (i = 0; i < 6; i++) {
      rec = U.rampa(t, 1640 + i * 500, 1920 + i * 500);
      R.q[i].style.transform = 'translateX(' + ((k - i) * PASSO).toFixed(1) + 'px)';
      R.qi[i].style.clipPath = 'inset(0 ' + ((1 - U.sai(rec)) * 100).toFixed(1) + '% 0 0)'; R.qi[i].style.opacity = some.toFixed(3);
      R.pag[i].style.transform = 'translateX(' + ((k - i) * 560).toFixed(1) + 'px)';
      R.pc[i].style.clipPath = 'inset(0 0 ' + ((1 - U.sai(rec)) * 100).toFixed(1) + '% 0)'; R.pc[i].style.opacity = some.toFixed(3);
    }
    R.furos.style.transform = 'translateX(' + ((k * PASSO) % 19).toFixed(1) + 'px)';
    gira(R.ge, k * GRAU, 48); gira(R.gd, k * GRAU, 48);
    R.re.setAttribute('r', (38 - k * 4).toFixed(1)); R.rd.setAttribute('r', (18 + k * 4).toFixed(1));
    n = Math.round(U.rampa(e.loc, 0, .7) * P3.proc.length);
    U.txt(R.locn, e.fase === 'vez' ? '· · ·' : P3.proc.slice(0, n));
    R.loc.style.opacity = (t < 1500 ? 1 : t > 11100 ? e.fim : 1 - U.rampa(t, 1500, 1640)).toFixed(3);
    R.ach.style.backgroundSize = (U.inout(U.rampa(e.le, .78, 1)) * 100).toFixed(1) + '% 4px';
    U.txt(R.pe, e.fase === 'vez' ? 'Na vez' : e.fase === 'localizar' ? 'Localizando' : e.fase === 'baixar' ? 'Gravando no filme' : e.fase === 'ler' ? (e.le < .22 ? 'Voltando o filme' : e.le < .78 ? 'Lendo' : 'Achado') : e.fim > 0 ? 'Voltando o filme' : 'Achado no quadro 06');
    U.txt(R.peq, e.fase === 'vez' || e.fase === 'localizar' ? 'Sem filme' : 'Quadro ' + U.dois(Math.round(k) + 1) + ' de 06');
    s = e.fase === 'escrever';
    n = Math.round(U.rampa(e.resp, .1, 1) * P3.resposta.length);
    if (R.resp.__n !== n + (s ? 'c' : '')) { R.resp.__n = n + (s ? 'c' : ''); R.resp.innerHTML = P3.resposta.slice(0, n) + (s ? '<i class="b-cursor"></i>' : ''); }
    R.resp.style.opacity = some.toFixed(3);
    R.fonte.style.opacity = (U.rampa(e.resp, .85, 1) * some).toFixed(3);
    R.conf.style.opacity = U.rampa(t, 8000, 8300).toFixed(3);
    /* a fita sobe sozinha quando enche */
    for (i = 0; i < FITA.length; i++) {
      v = U.sai(U.rampa(t, FITA[i][0], FITA[i][0] + 360)); soma += v; if (t >= FITA[i][0]) ult = i;
      R.ln[i].style.opacity = (v * some).toFixed(3);
      R.ln[i].style.transform = 'translateY(' + ((1 - v) * 12).toFixed(1) + 'px)';
    }
    for (i = 0; i < FITA.length; i++) R.ln[i].classList.toggle('nova', i === ult);
    R.rol.style.transform = 'translateY(' + (-Math.max(0, soma - CABEM) * ALT).toFixed(1) + 'px)';
  }

  O.tela.aovivo = { monta: monta, pinta: pinta };
})(window, document);
