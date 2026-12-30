/* ONO · aba Configurações · mundo do papel. Prévia de design: os campos são de exemplo.
   A mesma pasta dos pedidos, agora com a ficha do ONO: duas folhas presas no grampo. O que está escolhido
   recebe o visto e o marca-texto, um de cada vez, quando a aba abre. */
(function (W, D) {
  'use strict';
  var O = W.ONO, U = O.u, R = {};
  var TEMAS = ['Ai Meu Deus', 'Acerola', 'Goiaba', 'Morango', 'Abacaxi'];

  function opc(nome, desc) {
    return '<div class="g-op on"><svg class="g-cx" viewBox="0 0 24 24" aria-hidden="true"><rect x="2" y="2" width="20" height="20" rx="4"/><path pathLength="1" d="M6.5 12.5l4 4 7.5-9"/></svg>' +
      '<div><b><span>' + nome + '</span></b><small>' + desc + '</small></div></div>';
  }
  function grampo() { return '<span class="a-trilho"></span><span class="a-furo e"></span><span class="a-furo d"></span>'; }

  function monta(el) {
    el.innerHTML = O.topo('config') +
      '<div class="a-esq"><div class="a-rot"><span>Configurações · a ficha do ONO</span><span>Neste computador</span></div><div class="a-tit">A ficha do ONO</div></div>' +
      '<div class="g-pasta"><span class="a-orelha">ONO</span>' +
      '<div class="g-f e"><h3>Onde procurar o cliente</h3><span class="fl">fls. 01</span>' +
      opc('Infinitum', 'Com ele ligado, o Claude procura o cliente pelo nome.') + opc('Astrea', 'Só com o Astrea, a busca é feita neste computador.') +
      '<h3 class="s">Como o ONO responde</h3><p class="g-t">Ele localiza o processo, baixa os autos no tribunal, lê tudo e só então responde. Quando não consegue ver o processo, diz o motivo. Falha nunca vira “sem novidade”.</p>' + grampo() + '</div>' +
      '<div class="g-f d"><h3>Tema</h3><span class="fl">fls. 02</span><div class="g-temas">' +
      TEMAS.map(function (t, i) { return '<div class="g-tm' + (i ? '' : ' on') + '"><i></i><b><span>' + t + '</span></b>' + (i ? '' : '<small>padrão</small>') + '</div>'; }).join('') + '</div>' +
      '<h3 class="s">Seus dados</h3><p class="g-t">Ficam neste computador, fora do OneDrive. As senhas ficam no cofre do Windows, nunca em arquivo.</p><p class="g-v">ONO · versão 1.12.1</p>' + grampo() + '</div></div>';
    R.f = el.querySelectorAll('.g-f'); R.v = el.querySelectorAll('.g-op.on .g-cx path');
    R.m = el.querySelectorAll('.g-op.on b span, .g-tm.on b span');
  }

  function pinta(e, a, desde) {
    var i, v, s, k;
    for (i = 0; i < 2; i++) {
      v = U.rampa(desde, 350 + i * 260, 1250 + i * 260); s = 1 - U.sai(v);
      R.f[i].style.transform = 'translate(' + (s * 280).toFixed(1) + 'px,' + (s * -24).toFixed(1) + 'px) rotate(' + ((i ? .5 : -.6) + s * 6).toFixed(2) + 'deg)';
      R.f[i].style.opacity = U.rampa(v, 0, .3).toFixed(3);
    }
    for (i = 0; i < R.m.length; i++) {
      k = U.inout(U.rampa(desde, 1500 + i * 260, 2000 + i * 260));
      R.m[i].style.backgroundSize = (k * 100).toFixed(1) + '% 100%';
      if (R.v[i]) R.v[i].style.strokeDashoffset = (1 - U.inout(U.rampa(desde, 1380 + i * 260, 1760 + i * 260))).toFixed(3);
    }
  }

  O.tela.config = { monta: monta, pinta: pinta };
})(window, document);
