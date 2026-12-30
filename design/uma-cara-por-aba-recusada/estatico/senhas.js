/* ONO · aba Senhas · mundo da máquina. Prévia de design: nenhuma senha de verdade aparece aqui, só pontos.
   O cofre tem três gavetas, uma por senha, na ordem em que o ONO tenta. A que está em uso tem o carretel girando.
   As regras ao lado são as do ONO: cada senha vai uma vez só, e aviso de bloqueio para tudo. */
(function (W, D) {
  'use strict';
  var O = W.ONO, U = O.u, R = {};

  function anel(n) {
    return '<svg viewBox="0 0 72 72" aria-hidden="true"><circle class="aro" cx="36" cy="36" r="31"/><g class="gira"><path class="raio" d="M36 36V16"/><path class="raio" d="M36 36V16" transform="rotate(120 36 36)"/>' +
      '<path class="raio" d="M36 36V16" transform="rotate(240 36 36)"/></g><circle class="miolo" cx="36" cy="36" r="7"/></svg>';
  }
  function gaveta(i, cls, nome, nota, est) {
    var p = '', j; for (j = 0; j < 10; j++) p += '<i></i>';
    return '<div class="s-chave ' + cls + '" style="top:' + (136 + i * 160) + 'px">' + anel(i + 1) + '<div><small>' + nome + '</small><div class="s-pts">' + p + '</div><span class="d">' + nota + '</span></div>' + est + '</div>';
  }
  function regra(n, t) { return '<div class="s-regra"><i>' + n + '</i><span>' + t + '</span></div>'; }

  function monta(el) {
    el.innerHTML = O.topo('senhas') +
      '<div class="b-maq"><div class="b-rot"><span>Senhas do PJe · 2 de 3 guardadas</span><span>No cofre do Windows</span></div><div class="b-tit">Cada senha vai uma vez só</div>' +
      '<div class="b-passos"><span class="feito">A senha nunca aparece na tela: só os pontos</span></div>' +
      gaveta(0, 'uso', '1ª senha', 'Entrou hoje, às 7h02.', '<b class="s-est">Em uso</b>') +
      gaveta(1, '', '2ª senha', 'Guardada. Entra se a 1ª for recusada.', '<b class="s-est">Guardada</b>') +
      gaveta(2, 'vazia', '3ª senha', 'Vazia.', '<span class="s-bt">Guardar senha</span>') + '</div>' +
      '<div class="b-dir"><div class="b-cab s-prim"><span>Como o ONO usa as senhas</span><span>Regra do ONO</span></div>' +
      regra(1, 'Tenta a 1ª senha.') + regra(2, 'Se o tribunal recusar, tenta a próxima. Cada uma, uma vez só.') +
      regra(3, 'A senha que entrar passa a ser a 1ª.') + regra(4, 'Aviso de bloqueio ou de poucas tentativas: o ONO para na hora e avisa você.') +
      '<div class="b-cab"><span>Onde ficam</span><span>Neste computador</span></div>' +
      '<div class="s-cartao"><span><b>Gerenciador de Credenciais do Windows</b><small>Nunca em arquivo, nunca na tela, nunca em registro.</small></span></div>' +
      '<div class="s-cartao"><span><b>Código do autenticador</b><small>Cada código é usado uma vez só.</small></span><em>Ligado</em></div>' +
      '<div class="s-ok">✓ Nenhuma senha recusada. Nada travado.</div></div>';
    R.g = el.querySelectorAll('.s-chave'); R.gira = el.querySelector('.s-chave.uso .gira'); R.r = el.querySelectorAll('.s-regra, .s-cartao, .s-ok');
  }

  function pinta(e, a, desde) {
    var i, v;
    for (i = 0; i < 3; i++) {
      v = U.sai(U.rampa(desde, 450 + i * 200, 1150 + i * 200));
      R.g[i].style.transform = 'translateX(' + ((1 - v) * -40).toFixed(1) + 'px)'; R.g[i].style.opacity = v.toFixed(3);
    }
    for (i = 0; i < R.r.length; i++) {
      v = U.sai(U.rampa(desde, 700 + i * 130, 1300 + i * 130));
      R.r[i].style.transform = 'translateY(' + ((1 - v) * 16).toFixed(1) + 'px)'; R.r[i].style.opacity = v.toFixed(3);
    }
    R.gira.setAttribute('transform', 'rotate(' + (O.filme(e) * O.GRAU).toFixed(1) + ' 36 36)');
  }

  O.tela.senhas = { monta: monta, pinta: pinta };
})(window, document);
