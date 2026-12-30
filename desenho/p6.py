B = '/tmp/ono/interface_107/'


def sub(f, pares):
    s = open(f, encoding='utf-8').read()
    for a, b in pares:
        assert s.count(a) == 1, (f, s.count(a), a)
        s = s.replace(a, b)
    open(f, 'w', encoding='utf-8').write(s)


sub(B + 'ono.css', [
    ('.av .cab{align-items:baseline;min-height:32px;line-height:32px}.av .cab .pl{margin-left:auto}',
     '''/* o mesmo enquadramento da Ao vivo da Liz: cena de 267, desenho de até 300 x 225, fio de 72 e janelinha de 260 x 184; o título fica por cima, no canto */
.av{position:relative;display:grid;align-content:center;min-height:267px;padding:calc(3*var(--e)) calc(3*var(--e)) calc(2*var(--e))}
.av .cab{position:absolute;z-index:2;left:calc(3*var(--e));right:calc(3*var(--e));top:calc(2*var(--e));align-items:baseline;flex-wrap:nowrap;line-height:32px}.av .cab .pl{margin-left:auto}#av-sobre{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}'''),
    ('.av-cena{position:relative;display:grid;grid-template-columns:minmax(0,1fr) 72px minmax(0,1.7fr);align-items:center;margin-top:var(--e)}',
     '.av-cena{display:grid;grid-template-columns:minmax(0,1.1fr) 72px minmax(0,1fr);align-items:center}'),
    ('transparent);aspect-ratio:1.5}', 'transparent);width:100%;max-width:300px;aspect-ratio:300/225;justify-self:center}'),
    ('.av-jan{border-radius', '.av-jan{width:100%;max-width:260px;height:184px;justify-self:center;box-shadow:0 12px 32px rgba(0,0,0,.25);border-radius'),
    ('gap:6px;height:28px;padding:0 12px;border-bottom', 'gap:6px;height:24px;padding:0 10px;border-bottom'),
    ('font-size:11px;color:var(--cinza)}.av-bar i', 'font-size:10px;color:var(--cinza)}.av-bar i'),
    ('.quadro{position:relative;aspect-ratio:1280/860;', '.quadro{position:relative;height:158px;'),
    ('width:100%;height:100%;opacity:0;transition', 'width:100%;height:100%;object-fit:cover;object-position:0 0;opacity:0;transition'),
    ('.av.grande .av-jan{width:min(100%,calc((100vh - 280px)*1280/860));justify-self:center}',
     '.av.grande{padding-top:calc(7*var(--e))}.av.grande .av-jan{max-width:none;height:auto;width:min(100%,calc((100vh - 280px)*1280/860))}.av.grande .quadro{height:auto;aspect-ratio:1280/860}.av .nota{margin:0 0 var(--e)}'),
    ('.av-barra{height:4px;border-radius:2px;margin-top:calc(1.5*var(--e));', '.av-barra{position:absolute;left:calc(3*var(--e));right:calc(3*var(--e));bottom:var(--e);height:4px;border-radius:2px;'),
    ('{flex-direction:row;align-items:center;gap:32px}', '{flex-direction:row;align-items:center;gap:20px;padding:0}'),
    ('.arq{width:84px;height:108px;', '.arq{width:72px;height:96px;'),
    ('14px 26px/52px 60px no-repeat}', '12px 20px/44px 60px no-repeat}'),
    ('.md{display:grid;gap:12px;width:108px}', '.md{display:grid;gap:12px;width:80px}'),
    ('[data-c=pensar] svg{width:150px;height:150px;', '[data-c=pensar] svg{width:120px;height:120px;'),
    ('.terminal{height:234px;', '.terminal{height:206px;padding:calc(1.5*var(--e)) calc(2*var(--e));'),
    ('.ln{display:grid;grid-template-columns:64px 12px minmax(0,1fr)', '.ln{display:grid;grid-template-columns:72px 16px minmax(0,1fr)'),
    ('.av :is(.av-ono,.sinapse){display:none}}', '.av{padding-top:calc(7*var(--e))}.av :is(.av-ono,.sinapse){display:none}}'),
])
s = open(B + 'ono.css', encoding='utf-8').read()
s = s.replace('.lin{display:block;flex:none;height:8px;border-radius:4px;', '.lin{display:block;flex:none;height:6px;border-radius:3px;').replace('*var(--faixa) - 4px)', '*var(--faixa) - 3px)')
open(B + 'ono.css', 'w', encoding='utf-8').write(s)
sub(B + 'ono.js', [
    ("  if (!a.tela) grande = false;\n", ''),   # a escolha de ampliar vale também para o próximo pedido
    ("sua || grande) ampliar(sua || grande);", "(sua || grande && a.tela)) ampliar(sua || grande && a.tela);") if False else
    ("if ($('#av').classList.contains('grande') !== (sua || grande)) ampliar(sua || grande);",
     "const abre = a.tela && (sua || grande); if ($('#av').classList.contains('grande') !== abre) ampliar(abre);"),
])
T = '/tmp/ono_v1/testes/test_design.py'
sub(T, [("const f = $('.varre'); f.style.animation = 'none';", "const f = $('.varre'); f.style.animation = 'none'; f.style.transition = 'none';"),
        ("ps.forEach(e => { e.style.animation = 'none'; });", "ps.forEach(e => { e.style.animation = 'none'; e.style.transition = 'none'; });"),
        ("""def test_ao_vivo_sem_nada_torto(tela):""", """def test_ao_vivo_no_enquadramento_da_liz(tela):
    \"\"\"Medidas tiradas da tela Ao vivo da Liz na mesma janela (840 x 762). Tudo cabe sem rolar.\"\"\"
    tela.set_viewport_size({"width": 840, "height": 762})
    m = tela.evaluate(\"\"\"() => { aplicarTema(''); ir('aovivo'); const t = s => { const r = document.querySelector(s).getBoundingClientRect(); return [r.width, r.height]; };
      return {cena: t('#av'), janela: t('#av-jan'), fio: t('.sinapse'), desenho: t('#av-ono'), terminal: t('#av-term')[1], sobra: document.documentElement.scrollHeight - innerHeight}; }\"\"\")
    tela.set_viewport_size({"width": 1040, "height": 820})
    assert abs(m["cena"][1] - 267) < 1 and m["janela"] == [260, 184] and m["fio"] == [72, 40] and m["desenho"] == [300, 225] and m["terminal"] == 206 and m["sobra"] <= 0, m


def test_ao_vivo_sem_nada_torto(tela):""")])
