/* O quadro "As três": monta uma coluna por proposta com as peças que cada uma entrega (símbolo, nome, amostra)
   e mantém os símbolos e as amostras em movimento, no mesmo relógio das telas. */
(function (W, D) {
  'use strict';
  var O = W.ONO, U = O.u, R = {};

  function coluna(k, letra, titulo, marca, ideia, mov, cores, letras, amostra) {
    return '<div class="r-col pal-' + k + '"><div class="r-letra">PROPOSTA ' + letra + '</div><div class="r-tit">' + titulo + '</div>' +
      '<div class="r-marca">' + marca + '</div><p class="r-ideia">' + ideia + '</p><p class="r-mov">' + mov + '</p>' +
      '<div class="r-cores">' + cores.map(function (c) { return '<span><i style="background:var(--' + c[1] + ')"></i>' + c[0] + '</span>'; }).join('') + '</div>' +
      '<p class="r-letras">' + letras + '</p><div class="r-amostra">' + amostra + '</div></div>';
  }

  function monta(el) {
    var a = O.dir.a, b = O.dir.b, c = O.dir.c, q = '', i;
    for (i = 0; i < 6; i++) q += '<span class="b-q' + (i === 5 ? ' ach' : '') + '"><i></i></span>';
    el.innerHTML =
      '<div class="r-ideia-c"><b>ONO · propostas de identidade</b><svg viewBox="0 0 66 24" aria-hidden="true"><path d="M21 12h24"/><circle cx="12" cy="12" r="9"/><circle cx="54" cy="12" r="9"/></svg>' +
      '<span>O nome ONO são dois círculos e uma ligação. Cada proposta lê isso de um jeito: dois furos e o grampo, dois carretéis e a janela, duas paradas e o trilho.</span></div>' +
      coluna('a', 'A', 'Autos', a.simbolo + a.nome,
        'Cada pedido é uma pasta de autos aberta na mesa. As folhas chegam do tribunal, são presas no grampo e numeradas. O ONO folheia tudo, passa o marca-texto no trecho que responde e prende a resposta por cima.',
        'Movimento: as folhas chegam e ganham número, o maço é folheado e o marca-texto corre pela linha.',
        [['Mesa', 'mesa'], ['Pasta', 'pardo'], ['Folha', 'folha'], ['Tinta', 'tinta'], ['Marca-texto', 'marca']],
        'Letras: Lora nas folhas e nas respostas, Inter na tela e JetBrains Mono nos números.',
        '<div class="r-a"><div class="a-f"><h3>Despacho</h3><span class="fl">fls. 06</span><div class="ls"><i style="width:82%"></i><p class="ach"><span>' + O.ACHADO + '</span></p><i style="width:70%"></i></div></div>' +
        '<span class="a-trilho"></span><span class="a-furo e"></span><span class="a-furo d"></span></div>') +
      coluna('b', 'B', 'Leitora', b.simbolo + b.nome,
        'O ONO como máquina de leitura. Os autos são gravados num filme, um quadro por documento. O filme volta, passa pela janela e para no quadro que responde. A resposta sai no visor.',
        'Movimento: os carretéis giram na medida em que o filme anda, quadro a quadro, e o trecho achado é sublinhado.',
        [['Chão', 'chao'], ['Máquina', 'maq-2'], ['Tela', 'tela'], ['Letra', 'tinta'], ['Âmbar', 'ambar']],
        'Letras: JetBrains Mono nos rótulos e no visor, Inter nos nomes e Lora no texto dos autos.',
        '<div class="r-b"><div class="b-in"><div class="b-fita"><span class="b-furos"></span>' + q + '</div><span class="b-car e">' + b.CARRETEL + '</span><span class="b-car d">' + b.CARRETEL + '</span><span class="b-jan"></span></div></div>') +
      coluna('c', 'C', 'Linha', c.simbolo + c.nome,
        'Cada pedido é uma linha de metrô: Localizar, Baixar, Responder, Pronto. A cor é o sistema do tribunal. Tribunal em manutenção é parada interditada. Consulta recusada é fim de linha, em vermelho, nunca “sem novidade”.',
        'Movimento: o carrinho anda de parada em parada, um pouco a cada documento, e a resposta chega como um bilhete.',
        [['Papel', 'papel'], ['Tinta', 'tinta'], ['PJe', 'pje'], ['TJ', 'tj'], ['eproc', 'eproc'], ['e-SAJ', 'esaj'], ['Falha', 'verm']],
        'Letras: Inter em tudo, pesada nos nomes, e JetBrains Mono nos números.',
        '<div class="c-lin r-c l-pje">' + c.MINI + '</div>');
    R.as = el.querySelector('.pal-a .a-simb'); R.aach = el.querySelector('.r-a .ach span');
    R.bs = el.querySelector('.pal-b .b-simb'); R.bn = el.querySelector('.pal-b .b-nome'); R.bq = el.querySelectorAll('.r-b .b-q'); R.bqi = el.querySelectorAll('.r-b .b-q i');
    R.bf = el.querySelector('.r-b .b-furos'); R.bge = el.querySelector('.r-b .b-car.e .gira'); R.bgd = el.querySelector('.r-b .b-car.d .gira');
    R.bre = el.querySelector('.r-b .b-car.e .rolo'); R.brd = el.querySelector('.r-b .b-car.d .rolo');
    R.cs = el.querySelector('.pal-c .c-simb'); R.cm = el.querySelector('.r-c svg');
  }

  function pinta(e) {
    var b = O.dir.b, k = b.filme(e), i, rec;
    O.dir.a.mexe(R.as, e);
    R.aach.style.backgroundSize = (U.inout(U.rampa(e.le, .78, 1)) * (1 - e.fim) * 100).toFixed(1) + '% 100%';
    b.mexe(R.bs, e); b.mexeNome(R.bn, e);
    for (i = 0; i < 6; i++) {
      rec = U.rampa(e.t, 1640 + i * 500, 1920 + i * 500);
      R.bq[i].style.transform = 'translateX(' + ((k - i) * b.PASSO).toFixed(1) + 'px)';
      R.bqi[i].style.clipPath = 'inset(0 ' + ((1 - U.sai(rec)) * 100).toFixed(1) + '% 0 0)'; R.bqi[i].style.opacity = (1 - e.fim).toFixed(3);
    }
    R.bf.style.transform = 'translateX(' + ((k * b.PASSO) % 19).toFixed(1) + 'px)';
    b.gira(R.bge, k * b.GRAU, 48); b.gira(R.bgd, k * b.GRAU, 48);
    R.bre.setAttribute('r', (38 - k * 4).toFixed(1)); R.brd.setAttribute('r', (18 + k * 4).toFixed(1));
    O.dir.c.mexe(R.cs, e); O.dir.c.mini(R.cm, e);
  }

  O.dir.r = { monta: monta, pinta: pinta };
})(window, document);
