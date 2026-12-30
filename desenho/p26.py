exec(open('/tmp/ono/n/p20.py').read().split("R, B =")[0])
sub('/tmp/ono/interface_107/ono.js', [
 ("E.pedidos.filter(p => !vivos.includes(p)).slice(0, 5)", "E.pedidos.filter(p => !vivos.includes(p) && p.origem !== 'liz').slice(0, 5)"),
 ("JSON.stringify([p.busca, p.pergunta, p.processos, p.candidatos])", "JSON.stringify([p.busca, p.pergunta, p.processos, p.candidatos, p.origem === 'liz' && 'Pedido da Liz'])"),
])
