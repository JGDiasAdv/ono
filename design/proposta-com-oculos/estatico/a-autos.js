/* ONO · proposta A · Autos. Prévia de design: dados de exemplo.
   A pasta fica aberta na mesa: a etiqueta da capa à esquerda, as folhas à direita, presas pelo grampo.
   Localizar escreve o número na etiqueta; baixar traz as folhas, uma a uma, e numera cada uma; ler folheia tudo,
   volta para a folha que responde e passa o marca-texto; responder prende a resposta por cima. */
(function (W, D) {
  'use strict';
  var O = W.ONO, U = O.u, P3 = O.PEDIDOS[2], R = {};

  /* O símbolo do canto: os óculos do ONO, os de verdade, no lugar da folha da primeira proposta.
     O desenho é o do programa (desenho/oculos.py, função linear, ONO 1.17.0), sem mudar nenhuma medida: duas lentes de
     raio 15 com centro em -20 e 20, as dobras das hastes, o "N" entre as lentes, a íris, o ponto de luz e a estrela.
     Só as cores são as desta proposta. Os olhos ficam parados: a estrela está sempre inteira e no centro da lente. */
  var LENTE = '<circle class="cheio" r="15"/><path class="t" d="M-15 0A15 15 0 1 1 15 0A15 15 0 1 1 -15 0Z"/><path class="t" d="M13.27 -7H17.90A2 2 0 0 1 19.90 -5V5"/>';
  var OLHO = '<circle class="iris" r="8"/><circle class="luz" cx="-3.1" cy="-3.1" r="1.4"/>' +
    '<path class="estrela" transform="scale(0.2121)" d="M0 -66 C 4 -12, 12 -4, 66 0 C 12 4, 4 12, 0 66 C -4 12, -12 4, -66 0 C -12 -4, -4 -12, 0 -66 Z"/>';
  var SIMB = '<svg class="a-simb" viewBox="-40.9 -16.36 81.8 32.72" aria-hidden="true">' +
    '<g transform="translate(-20 0) scale(-1 1)">' + LENTE + '</g><g transform="translate(20 0)">' + LENTE + '</g>' +
    '<g transform="translate(-20 0)">' + OLHO + '</g><g transform="translate(20 0)">' + OLHO + '</g>' +
    '<path class="t n" d="M-3.25 4.8V-4.8L3.25 4.8V-4.8"/></svg>';
  var ARO = '<svg viewBox="0 0 28 28" aria-hidden="true"><circle cx="14" cy="14" r="10.5"/></svg>';
  var NOME = '<span class="a-nome" role="img" aria-label="ONO">' + ARO + '<b>N</b>' + ARO + '</span>';

  function barras(i, de, ate) { var s = '', l; for (l = de; l < ate; l++) s += '<i style="width:' + (62 + ((i * 37 + l * 53) % 38)) + '%"></i>'; return s; }
  function folha(i) {
    var fim = i === 5, s = '<div class="a-f" data-i="' + i + '" style="z-index:' + (i + 1) + '"><h3>' + O.DOCS[i] + '</h3><span class="fl">fls. ' + U.dois(i + 1) + '</span><div class="ls">';
    if (fim) s += '<span class="regua"></span>' + barras(i, 0, 4) + '<p class="ach"><span>' + O.ACHADO + '</span></p>' + barras(i, 5, 14);
    else s += barras(i, 0, 16);
    return s + '</div></div>';
  }
  function linha(p) {
    var est = p.estado === 'vez' ? 'mesa' : p.estado;
    return '<div class="a-lin ' + est + '" data-id="' + p.id + '"><span class="aba-t">' + p.trib + '</span><span class="quem"><b>' + p.nome + '</b><span>' + p.proc + '</span></span>' +
      '<span class="oque"><small>' + p.pergunta + '</small><span>' + (p.estado === 'pronto' ? p.resposta : p.estado === 'espera' ? p.motivo : p.estado === 'vez' ? 'Na mesa' : 'Na fila') + '</span></span>' +
      '<span class="est">' + (p.estado === 'pronto' ? 'Pronto<small>' + p.docs + ' fls.</small>' : p.estado === 'espera' ? 'Esperando' : p.estado === 'vez' ? 'Na mesa' : 'Na fila') + '</span></div>';
  }

  function monta(el) {
    var f = '', i;
    for (i = 0; i < 6; i++) f += folha(i);
    el.innerHTML = O.topo(SIMB, NOME) +
      '<div class="a-esq"><div class="a-rot"><span>Na mesa · pedido 3 de 5</span><span>TRT-6 no ar</span></div><div class="a-tit"></div>' +
      '<div class="a-passos"><span>Localizar</span><span>Baixar</span><span>Responder</span><span>Pronto</span></div></div>' +
      '<div class="a-pasta"><div class="a-corpo"><span class="a-orelha">TRT-6</span>' +
      '<div class="a-etq"><small>Autos nº</small><div class="num"></div><div class="parte">Carla Modelo Lima</div><div class="contra">× ' + P3.contra + '</div><div class="vara">' + P3.vara + '</div></div>' +
      '<div class="a-nota"><small>Pergunta</small><span>' + P3.pergunta + '</span></div><div class="a-fls"></div></div>' +
      '<div class="a-folhas">' + f + '<span class="a-trilho"></span><span class="a-furo e"></span><span class="a-furo d"></span></div>' +
      '<div class="a-resp"><svg class="a-clipe" viewBox="0 0 16 40" aria-hidden="true"><path d="M4 12v18a4 4 0 0 0 8 0V8a6 6 0 0 0-12 0" fill="none" stroke="#8b8a84" stroke-width="2" stroke-linecap="round" transform="translate(2 2)"/></svg>' +
      '<small><span>Resposta</span><b></b></small><p></p><em>Fonte: ' + O.FONTE + ' · fls. 06</em></div></div>' +
      '<div class="a-dir">' + O.pergunta() + '<div class="a-cab"><span>Pedidos de hoje · 5</span><span class="a-cont"></span></div>' + O.PEDIDOS.map(linha).join('') + O.falha() + '</div>';
    R.tit = el.querySelector('.a-tit'); R.passos = el.querySelectorAll('.a-passos span'); R.num = el.querySelector('.a-etq .num');
    R.contra = el.querySelector('.a-etq .contra'); R.vara = el.querySelector('.a-etq .vara'); R.fls = el.querySelector('.a-fls');
    R.f = el.querySelectorAll('.a-f'); R.fl = el.querySelectorAll('.a-f .fl'); R.regua = el.querySelector('.regua'); R.ach = el.querySelector('.ach span');
    R.resp = el.querySelector('.a-resp'); R.rp = R.resp.querySelector('p'); R.rb = R.resp.querySelector('b'); R.cont = el.querySelector('.a-cont');
    R.l3 = el.querySelector('.a-lin[data-id=p3]'); R.l3o = R.l3.querySelector('.oque span'); R.l3e = R.l3.querySelector('.est');
    R.l5 = el.querySelector('.a-lin[data-id=p5]'); R.l5o = R.l5.querySelector('.oque span'); R.l5e = R.l5.querySelector('.est');
    R.simb = el.querySelector('.a-simb');
  }

  /* o símbolo: quando a resposta é achada, a estrela das duas lentes acende, sem sair do lugar */
  function mexe(svg, e) {
    var m = svg.querySelectorAll('.estrela'), k = U.inout(U.rampa(e.le, .78, 1)) * (1 - e.fim);
    m[0].style.opacity = m[1].style.opacity = (.45 + .55 * k).toFixed(3);
  }

  function pinta(e) {
    var i, a, s, f, some = 1 - e.fim, le = e.le, sobe, desce, topo = 5, n;
    U.txt(R.tit, e.passo);
    for (i = 0; i < 4; i++) { R.passos[i].classList.toggle('feito', e.etapa > i + 1 || (i === 3 && e.pronto)); R.passos[i].classList.toggle('agora', e.etapa === i + 1); }
    n = Math.round(U.rampa(e.loc, 0, .7) * P3.proc.length);
    U.txt(R.num, e.fase === 'vez' ? '· · ·' : P3.proc.slice(0, n)); R.num.style.opacity = e.fase === 'vez' ? .4 : some;
    R.contra.style.opacity = R.vara.style.opacity = (U.rampa(e.loc, .6, 1) * some).toFixed(3);
    for (i = 0; i < 6; i++) {
      a = e.doc[i]; s = 1 - U.sai(a);
      sobe = i === 0 ? 0 : U.rampa(le, (5 - i) * .05, (5 - i) * .05 + .14);
      desce = i === 0 ? 0 : U.rampa(le, .38 + (i - 1) * .04, .38 + (i - 1) * .04 + .14);
      f = U.inout(sobe) - U.inout(desce);
      if (f > .5 && i <= topo) topo = i - 1;
      R.f[i].style.transform = 'translate(' + (s * 400 + (5 - i) * 1.5).toFixed(1) + 'px,' + (s * -28 + (5 - i) * 1.5).toFixed(1) + 'px) rotate(' + (s * 7).toFixed(2) + 'deg) rotateX(' + (f * 104).toFixed(1) + 'deg)';
      R.f[i].style.opacity = (U.rampa(a, 0, .25) * (1 - U.rampa(f, .62, 1)) * some).toFixed(3);
      R.fl[i].style.transform = 'rotate(-4deg) scale(' + U.mola(U.rampa(a, .72, 1)).toFixed(3) + ')';
      R.fl[i].style.opacity = U.rampa(a, .72, .8);
    }
    U.txt(R.fls, e.fase === 'vez' || e.fase === 'localizar' ? 'Sem folhas ainda' : e.fase === 'baixar' ? 'Folhas · ' + U.dois(e.ndocs) + ' de 06'
      : e.fase === 'ler' && le < .7 ? 'Lendo · fls. ' + U.dois(topo + 1) : '06 folhas · lidas');
    R.fls.style.opacity = (.75 * some).toFixed(3);
    R.regua.style.opacity = (U.rampa(le, .6, .65) - U.rampa(le, .8, .86)).toFixed(3);
    R.regua.style.transform = 'translateY(' + (U.inout(U.rampa(le, .62, .82)) * 80).toFixed(1) + 'px)';
    R.ach.style.backgroundSize = (U.inout(U.rampa(le, .78, 1)) * 100).toFixed(1) + '% 100%';
    R.resp.style.opacity = (U.rampa(e.resp, 0, .3) * some).toFixed(3);
    R.resp.style.transform = 'translateY(' + ((1 - U.sai(U.rampa(e.resp, 0, .5))) * 40).toFixed(1) + 'px) rotate(-1.2deg)';
    U.txt(R.rp, P3.resposta.slice(0, Math.round(U.rampa(e.resp, .25, 1) * P3.resposta.length)));
    U.txt(R.rb, e.pronto || e.t >= 8000 ? '✓ conferida' : '');
    U.txt(R.cont, e.prontos + ' prontos · 1 esperando o tribunal');
    R.l3.classList.toggle('mesa', !e.pronto); R.l3.classList.toggle('pronto', e.pronto);
    U.txt(R.l3o, e.pronto ? P3.resposta : e.passo);
    if (R.l3.__p !== e.pronto) { R.l3.__p = e.pronto; R.l3e.innerHTML = e.pronto ? 'Pronto<small>6 fls.</small>' : 'Na mesa'; }
    s = e.prox > .4 && e.fim < .5;
    R.l5.classList.toggle('vez', s); U.txt(R.l5o, s ? 'Na vez' : 'Na fila'); U.txt(R.l5e, s ? 'Na vez' : 'Na fila');
    mexe(R.simb, e);
  }

  O.dir.a = { monta: monta, pinta: pinta, simbolo: SIMB, nome: NOME, mexe: mexe };
})(window, document);
