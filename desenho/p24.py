"""1.4.2: na abertura sobem I, A e N juntos; os dois O saem de trás do N quando ele pousa (pedido da pessoa, 22/12/2026)."""
exec(open('/tmp/ono/n/p20.py').read().split("R, B =")[0])
sub('/tmp/ono/n/montar.py', [
    ('<span id="h-nome"> ONO</span>', '<span id="h-nome"> <span id="h-o1">O</span><span id="h-n">N</span><span id="h-o2">O</span></span>'),
    ('#h-ia,#h-nome{display:inline-block;white-space:pre}', '#h-ia,#h-nome{display:inline-block;white-space:pre}#h-nome span{display:inline-block}#h-n{position:relative;z-index:1;transform-origin:0 0}'),
    ("const o = $('#oculos'), de = getComputedStyle(o).transform, ia = $('#h-ia'), a = $('#ia-voa').getBoundingClientRect(), b = ia.getBoundingClientRect();",
     "const o = $('#oculos'), de = getComputedStyle(o).transform, voos = [['#ia-voa', '#h-ia'], ['.t5', '#h-n']].map(([s, d]) => [$(s), $(d), $(s).getBoundingClientRect(), $(d).getBoundingClientRect()]);"),
    ('''  $('#ia-voa').style.visibility = 'hidden';
  ia.animate([{transform: `translate(${a.left - b.left}px,${a.top - b.top}px) scale(${a.width / b.width})`}, {transform: 'none'}], viagem);
''', '''  voos.forEach(([sai, chega, a, b]) => {   // I.A e N sobem da assinatura no mesmo passo
    sai.style.visibility = 'hidden';
    chega.animate([{transform: `translate(${a.left - b.left}px,${a.top - b.top}px) scale(${a.width / b.width})`}, {transform: 'none'}], viagem);
  });
  // quando o N pousa, os dois O saem de trás dele, um para cada lado, com a mesma medida: a largura de uma letra
  [['#h-o1', 100], ['#h-o2', -100]].forEach(([s, x]) => $(s).animate([{opacity: 0, transform: `translateX(${x}%)`}, {opacity: 1, transform: 'none'}], {duration: 520, delay: viagem.duration - 80, easing: CURVA.entra, fill: 'backwards'}));
'''),
    ("surge([$('#h-dp'), $('#h-nome'), $('#situacao')", "surge([$('#h-dp'), $('#situacao')"),
])
s = open('/tmp/ono/n/abre.py').read()
s = s.replace("(250, 500, 700, 1100, 3000)", "(300, 600, 820, 900, 1400)"); open('/tmp/ono/n/abre.py', 'w').write(s)
