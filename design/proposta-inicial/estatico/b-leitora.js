/* ONO · proposta B · Leitora. Prévia de design: dados de exemplo.
   A máquina tem dois carretéis e uma janela. Localizar mostra o número do processo na tela; baixar grava os autos no
   filme, um quadro por documento, e o filme anda; ler volta o filme e passa quadro a quadro pela janela, até o que
   responde; a resposta é escrita no visor de baixo. Os carretéis giram na medida exata em que o filme anda. */
(function (W, D) {
  'use strict';
  var O = W.ONO, U = O.u, P3 = O.PEDIDOS[2], R = {}, PASSO = 76, GRAU = PASSO / 48 * 180 / Math.PI;

  var SIMB = '<svg class="b-simb" viewBox="0 0 44 40" aria-hidden="true"><rect class="cx" x="2" y="2" width="40" height="36" rx="8"/>' +
    '<path class="f" d="M7 14v9a3 3 0 0 0 3 3h7M37 14v9a3 3 0 0 1-3 3h-7"/><rect class="j" x="17" y="21" width="10" height="10" rx="1.5"/>' +
    '<g class="g1"><circle class="r" cx="13" cy="14" r="6"/><path class="r" d="M13 14v-6"/></g><g class="g2"><circle class="r" cx="31" cy="14" r="6"/><path class="r" d="M31 14v-6"/></g></svg>';
  var RODA = '<svg viewBox="0 0 28 28" aria-hidden="true"><circle class="aro" cx="14" cy="14" r="11.5"/><g class="gira"><path class="raio" d="M14 14V7.5"/><path class="raio" d="M14 14V7.5" transform="rotate(120 14 14)"/><path class="raio" d="M14 14V7.5" transform="rotate(240 14 14)"/></g></svg>';
  var NOME = '<span class="b-nome" role="img" aria-label="ONO">' + RODA + '<b>N</b>' + RODA + '</span>';
  var CARRETEL = '<svg viewBox="0 0 96 96" aria-hidden="true"><circle class="prato" cx="48" cy="48" r="46"/><circle class="rolo" cx="48" cy="48" r="30"/>' +
    '<g class="gira"><path class="fenda" d="M48 30V10"/><path class="fenda" d="M48 30V10" transform="rotate(120 48 48)"/><path class="fenda" d="M48 30V10" transform="rotate(240 48 48)"/></g><circle class="miolo" cx="48" cy="48" r="9"/></svg>';
  var GLIFO = '<svg viewBox="0 0 32 32" aria-hidden="true"><circle class="aro" cx="16" cy="16" r="13"/><circle class="rolo" cx="16" cy="16" r="7.5"/>' +
    '<g class="gira"><path class="raio" d="M16 16V8"/><path class="raio" d="M16 16V8" transform="rotate(120 16 16)"/><path class="raio" d="M16 16V8" transform="rotate(240 16 16)"/></g>' +
    '<path class="pausa" d="M12.5 11v10M19.5 11v10"/></svg>';

  function barras(i, n) { var s = '', l; for (l = 0; l < n; l++) s += '<i style="width:' + (60 + ((i * 41 + l * 53) % 40)) + '%"></i>'; return s; }
  function pagina(i) {
    return '<div class="b-pag"><div class="c"><h3><span>Quadro ' + U.dois(i + 1) + '</span><span>' + U.dois(i + 1) + ' de 06</span></h3><h4>' + O.DOCS[i] + '</h4><div class="ls">' +
      (i === 5 ? barras(i, 2) + '<p class="ach"><span>' + O.ACHADO + '</span></p>' + barras(i + 1, 3) : barras(i, 8)) + '</div></div></div>';
  }
  function linha(p) {
    var est = p.estado === 'vez' ? 'mesa' : p.estado;
    return '<div class="b-lin ' + est + '" data-id="' + p.id + '">' + GLIFO + '<span class="quem"><b>' + p.nome + '</b><span>' + p.proc + ' · ' + p.trib + '</span></span>' +
      '<span class="oque"><small>' + p.pergunta + '</small><span>' + (p.estado === 'pronto' ? p.resposta : p.estado === 'espera' ? p.motivo : p.estado === 'vez' ? 'Na leitora' : 'Na fila') + '</span></span>' +
      '<span class="est">' + (p.estado === 'pronto' ? 'Pronto<small>' + p.docs + ' quadros</small>' : p.estado === 'espera' ? 'Esperando' : p.estado === 'vez' ? 'Na leitora' : 'Na fila') + '</span></div>';
  }

  function monta(el) {
    var q = '', pg = '', i;
    for (i = 0; i < 6; i++) { q += '<span class="b-q' + (i === 5 ? ' ach' : '') + '"><i></i></span>'; pg += pagina(i); }
    el.innerHTML = O.topo(SIMB, NOME) +
      '<div class="b-maq"><div class="b-rot"><span>Na leitora · pedido 3 de 5</span><span>TRT-6 no ar</span></div><div class="b-tit"></div>' +
      '<div class="b-passos"><span>Localizar</span><span>Baixar</span><span>Responder</span><span>Pronto</span></div>' +
      '<div class="b-fita"><span class="b-furos"></span>' + q + '</div><span class="b-car e">' + CARRETEL + '</span><span class="b-car d">' + CARRETEL + '</span><span class="b-jan"></span>' +
      '<div class="b-tela">' + pg + '<div class="b-loc"><small>Processo</small><span></span></div><div class="b-pe"><b></b><span></span></div></div>' +
      '<div class="b-visor"><div><small>Pergunta</small><span>' + P3.pergunta + ' · Carla Modelo Lima</span></div><div class="r"><small>Resposta</small><span></span></div>' +
      '<div class="f"><small></small><span>Fonte: ' + O.FONTE + ' · quadro 06</span><b>✓ CONFERIDA</b></div></div></div>' +
      '<div class="b-dir">' + O.pergunta() + '<div class="b-cab"><span>Pedidos de hoje · 5</span><span class="b-cont"></span></div>' + O.PEDIDOS.map(linha).join('') + O.falha() + '</div>';
    R.tit = el.querySelector('.b-tit'); R.passos = el.querySelectorAll('.b-passos span'); R.q = el.querySelectorAll('.b-q'); R.qi = el.querySelectorAll('.b-q i');
    R.furos = el.querySelector('.b-furos'); R.ge = el.querySelector('.b-car.e .gira'); R.gd = el.querySelector('.b-car.d .gira');
    R.re = el.querySelector('.b-car.e .rolo'); R.rd = el.querySelector('.b-car.d .rolo');
    R.pag = el.querySelectorAll('.b-pag'); R.pc = el.querySelectorAll('.b-pag .c'); R.ach = el.querySelector('.b-pag .ach span');
    R.loc = el.querySelector('.b-loc'); R.locn = R.loc.querySelector('span'); R.pe = el.querySelector('.b-pe b'); R.peq = el.querySelector('.b-pe span');
    R.resp = el.querySelector('.b-visor .r span'); R.fonte = el.querySelector('.b-visor .f'); R.conf = R.fonte.querySelector('b'); R.cont = el.querySelector('.b-cont');
    R.l3 = el.querySelector('.b-lin[data-id=p3]'); R.l3o = R.l3.querySelector('.oque span'); R.l3e = R.l3.querySelector('.est'); R.l3g = R.l3.querySelector('.gira');
    R.l5 = el.querySelector('.b-lin[data-id=p5]'); R.l5o = R.l5.querySelector('.oque span'); R.l5e = R.l5.querySelector('.est');
    R.simb = el.querySelector('.b-simb'); R.nome = el.querySelector('.b-nome');
  }

  /* onde o filme está: o número do quadro que está na janela (pode ser quebrado, no meio do caminho) */
  function filme(e) {
    var t = e.t, k = 0, i;
    if (t < 4900) { for (i = 1; i < 6; i++) k += U.inout(U.rampa(t, 1500 + i * 500 - 80, 1500 + i * 500 + 140)); }
    else { k = 5 - 5 * U.inout(U.rampa(e.le, 0, .2)); for (i = 0; i < 5; i++) k += U.inout(U.rampa(e.le, .24 + i * .105, .32 + i * .105)); }
    return k * (1 - U.inout(e.fim));
  }
  function gira(g, graus, cx) { if (g) g.setAttribute('transform', 'rotate(' + graus.toFixed(1) + ' ' + cx + ' ' + cx + ')'); }

  /* o símbolo e o nome: os carretéis giram com o filme */
  function mexe(svg, e) {
    var a = filme(e) * GRAU;
    svg.querySelector('.g1').setAttribute('transform', 'rotate(' + a.toFixed(1) + ' 13 14)'); svg.querySelector('.g2').setAttribute('transform', 'rotate(' + a.toFixed(1) + ' 31 14)');
  }
  function mexeNome(el, e) { var a = filme(e) * GRAU; [].forEach.call(el.querySelectorAll('.gira'), function (g) { gira(g, a, 14); }); }

  function pinta(e) {
    var i, t = e.t, k = filme(e), some = 1 - e.fim, rec, s, n;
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
    U.txt(R.cont, e.prontos + ' prontos · 1 esperando o tribunal');
    R.l3.classList.toggle('mesa', !e.pronto); R.l3.classList.toggle('pronto', e.pronto);
    U.txt(R.l3o, e.pronto ? P3.resposta : e.passo);
    if (R.l3.__p !== e.pronto) { R.l3.__p = e.pronto; R.l3e.innerHTML = e.pronto ? 'Pronto<small>6 quadros</small>' : 'Na leitora'; }
    gira(R.l3g, k * GRAU * 3, 16);
    s = e.prox > .4 && e.fim < .5;
    R.l5.classList.toggle('vez', s); U.txt(R.l5o, s ? 'Na vez' : 'Na fila'); U.txt(R.l5e, s ? 'Na vez' : 'Na fila');
    mexe(R.simb, e); mexeNome(R.nome, e);
  }

  O.dir.b = { monta: monta, pinta: pinta, simbolo: SIMB, nome: NOME, mexe: mexe, mexeNome: mexeNome, filme: filme, gira: gira, CARRETEL: CARRETEL, PASSO: PASSO, GRAU: GRAU };
})(window, document);
