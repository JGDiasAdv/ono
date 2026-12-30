B = '/tmp/ono/interface_107/ono.css'
s = open(B, encoding='utf-8').read()
i = s.index('[data-c=calma]{')
j = s.index('.scan{', i)
s = s[:i] + '''/* sem trabalho: quatro linhas de mesma altura; a faixa tem a altura exata de uma linha e anda de linha em linha, por isso fica sempre no meio dela */
[data-c=calma]{--faixa:21.5%;gap:0;padding:0}[data-c=calma] .lin{position:absolute;left:12%;top:calc(7% + (var(--l) + .5)*var(--faixa) - 4px)}
[data-c=calma] .lin:nth-child(2){--l:0;width:68%}[data-c=calma] .lin:nth-child(3){--l:1;width:48%}[data-c=calma] .lin:nth-child(4){--l:2;width:68%}[data-c=calma] .lin:nth-child(5){--l:3;width:58%}
.varre{position:absolute;left:7%;right:7%;top:7%;height:var(--faixa);border-radius:12px;background:color-mix(in srgb,var(--ok) 12%,transparent);box-shadow:inset 0 0 0 1px color-mix(in srgb,var(--ok) 40%,transparent);animation:av-varre 8s cubic-bezier(.65,0,.35,1) infinite}
@keyframes av-varre{0%,8%,100%{transform:none}25%,33%{transform:translateY(100%)}50%,58%{transform:translateY(200%)}75%,83%{transform:translateY(300%)}}
''' + s[j:]
for a, b in [('.av .cab{align-items:center;min-height:32px}', '.av .cab{align-items:baseline;min-height:32px;line-height:32px}'),
             ('.av strong{display:inline-flex;align-items:center;gap:var(--e)}', '.av strong{display:inline-flex;align-items:baseline;gap:var(--e)}.av .av-ponto{align-self:center}')]:
    assert s.count(a) == 1, a
    s = s.replace(a, b)
open(B, 'w', encoding='utf-8').write(s)

T = '/tmp/ono_v1/testes/test_design.py'
t = open(T, encoding='utf-8').read()
if 'sem_nada_torto' not in t:
    t += '''

TORTO = """() => { aplicarTema(''); ir('aovivo');
  const R = e => e.getBoundingClientRect(), meio = e => R(e).top + R(e).height / 2, meioX = e => R(e).left + R(e).width / 2, erros = [], q = R($('#trib-q'));
  const perto = (a, b, o) => { if (Math.abs(a - b) > .6) erros.push(`${o}: ${a.toFixed(2)} e ${b.toFixed(2)}`); };
  const mostra = c => $$('.av-c').forEach(x => x.classList.toggle('on', x.dataset.c === c));
  mostra('calma'); const f = $('.varre'); f.style.animation = 'none';
  $$('[data-c=calma] .lin').forEach((l, i) => { f.style.transform = `translateY(${i * 100}%)`; perto(meio(f), meio(l), 'faixa na linha ' + (i + 1)); });
  const baixo = q.bottom - R(f).bottom; f.style.transform = 'none'; perto(R(f).top - q.top, baixo, 'folga de cima e de baixo'); perto(meioX(f), q.left + q.width / 2, 'faixa no centro'); f.style.cssText = '';
  for (const c of ['entrar', 'ler', 'docs', 'converter', 'planilha', 'pensar']) {
    mostra(c); const ps = [...$(`[data-c=${c}]`).children].filter(e => !e.matches('.scan')); ps.forEach(e => { e.style.animation = 'none'; });
    perto(Math.min(...ps.map(e => R(e).top)) - q.top, q.bottom - Math.max(...ps.map(e => R(e).bottom)), c + ' na altura');
    if (c !== 'ler') perto(Math.min(...ps.map(e => R(e).left)) - q.left, q.right - Math.max(...ps.map(e => R(e).right)), c + ' na largura');
    if (!['entrar', 'ler'].includes(c)) ps.forEach(e => perto(meio(e), q.top + q.height / 2, c + ' no meio'));
    ps.forEach(e => { e.style.animation = ''; });
  }
  perto(meio($('#av-ono .oculos')), meio($('#av-jan')), 'óculos e janela'); perto(meio($('.sinapse')), meio($('#av-jan')), 'fio e janela');
  $('#av-sobre').textContent = 'Nada em andamento';
  const base = e => { const s = document.createElement('span'); s.style.cssText = 'display:inline-block;width:1px;height:0'; e.append(s); return R(s).bottom; };
  perto(base($('.av strong')), base($('#av-sobre')), 'título na mesma linha');
  return erros; }"""


def test_ao_vivo_sem_nada_torto(tela):
    """Cada peça da janelinha fica no centro da casa dela, em todas as cenas, e o título assenta na mesma linha."""
    m = tela.evaluate(TORTO)
    assert not m, "\\n".join(m)
'''
    open(T, 'w', encoding='utf-8').write(t)
for f in ('ono/__init__.py', 'LEIA-ME.txt'):
    b = open('/tmp/ono_v1/' + f, 'rb').read()
    open('/tmp/ono_v1/' + f, 'wb').write(b.replace(b'1.0.14', b'1.0.15'))
