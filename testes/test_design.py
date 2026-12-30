"""REGRA DE DESIGN DO ONO: bonito é conta (vídeo aprovado como regra em 22/12/2026). Se uma destas contas falhar, a versão não sai.
1. Raio da cápsula = altura ÷ 2, nunca 999px.
2. Peça redonda na ponta fica no centro da curva: a mesma folga em cima, embaixo e do lado.
3. Do lado do texto, o espaço pedido (13) ganha de volta o que a curva come: raio x (1 - pi/4).
4. A folga da ponta depende da peça que está nela, não do botão: com contador, sem contador, na frente ou atrás.
5. Vale para a tela inteira: as margens das peças batem sem erro de 1 px."""
import math, threading
import pytest
from playwright.sync_api import sync_playwright
from test_ono import C, CPF, K, painel  # mesma pasta de dados simulada

ABAS = ["consultar", "rotinas", "aovivo", "precisa", "tribunais", "historico", "acessos", "senhas", "config"]
MEDIR = """() => {
  const ve = e => e.offsetWidth > 0, q = (e, s) => parseFloat(getComputedStyle(e)[s]), nome = e => `${e.tagName}#${e.id} "${(e.textContent || e.placeholder || '').trim().slice(0, 24)}"`;
  const caps = [...document.querySelectorAll('button.pl,label.pl,select.pl,.chips span,input:not([type=checkbox]):not([type=file]),.pl>b')].filter(ve);
  const borda = e => q(e, 'borderLeftWidth'), dir = e => { const u = [...e.children].filter(ve).pop(); return u && u.tagName === 'B' && u === e.lastElementChild ? u : null; };
  return {
    capsulas: caps.map(e => ({nome: nome(e), h: e.getBoundingClientRect().height, raio: q(e, 'borderTopLeftRadius'), tipo: e.matches('.chips span') ? 'etiqueta' : e.matches('b') ? 'redonda' : e.matches('select') ? 'lista' : 'texto',
      icone: !!e.querySelector(':scope>.i:first-child'), esq: q(e, 'paddingLeft') + borda(e), dir: q(e, 'paddingRight') + borda(e), redonda: !!dir(e)})),
    redondas: caps.filter(dir).map(e => { const a = e.getBoundingClientRect(), b = dir(e).getBoundingClientRect(); return {nome: nome(e), cima: b.top - a.top, baixo: a.bottom - b.bottom, lado: a.right - b.right}; }),
    recuo: ['#oculos'].map(s => document.querySelector(s).getBoundingClientRect().left),
    recuoD: ['#tema'].map(s => document.querySelector(s).getBoundingClientRect().right),
    esquerda: ['#abas button', 'section:not([hidden]) .cd', '#filtro'].map(s => [...document.querySelectorAll(s)].find(e => e.getBoundingClientRect().width)).filter(Boolean).map(e => e.getBoundingClientRect().left),
    direita: ['section:not([hidden]) .cd', '#filtro'].map(s => [...document.querySelectorAll(s)].find(e => e.getBoundingClientRect().width)).filter(Boolean).map(e => e.getBoundingClientRect().right),
    meio: ['#oculos', 'h1', '#situacao', '#versao', '#tema'].map(s => { const r = document.querySelector(s).getBoundingClientRect(); return r.top + r.height / 2; })};
}"""


@pytest.fixture(scope="module")
def tela():   # painel só para olhar: a fila dele não é ligada, para não disputar os pedidos dos outros testes
    C.salvar({"cpf": CPF}); C.guardar_senha("senha-de-teste"); C.guardar_acesso("TJRS", "RS012345", "outra")   # a lista de acessos também é medida
    import senhas as S
    C.guardar_extra(2, "senha-2"); c = C.cpf(); S.recusou("TJSP", c, "senha-de-teste"); S.recusou("TJSP", c, "senha-2"); S.aceitou("TJRJ", c, "senha-2")   # e a aba Senhas, com um login parado e outro bom
    s = painel.Painel().servidor(0); threading.Thread(target=s.serve_forever, daemon=True).start()
    with sync_playwright() as pw:
        b = pw.chromium.launch(channel="chrome"); g = b.new_context(reduced_motion="reduce", viewport={"width": 1040, "height": 820}).new_page()
        g.goto(f"http://127.0.0.1:{s.server_address[1]}/"); g.wait_for_selector("#abas .on"); g.evaluate("document.fonts.ready")
        # contador à mostra e os trechos recolhidos abertos, para medir tudo
        g.evaluate("setInterval = 0; document.querySelectorAll('details').forEach(d => d.open = true); atualizar = async () => {}; $('#n-precisa').hidden = false; $('#n-precisa').textContent = '3'; capsula(false)")
        yield g
        b.close()
    s.shutdown()


@pytest.mark.parametrize("tema", ["", "editorial-claro", "editorial-escuro", "jg-claro", "jg-escuro"])
@pytest.mark.parametrize("aba", ABAS)
def test_bonito_e_conta(tela, aba, tema):
    tela.evaluate("t => { aplicarTema(t); mostrarTema(); }", tema)
    assert tela.evaluate("['.d-linear', '.d-mao'].map(s => getComputedStyle(document.querySelector(s)).display !== 'none')") == [not tema, bool(tema)]   # linear só no padrão
    tela.evaluate("a => { ir(a); $('#n-precisa').hidden = false; $('#n-precisa').textContent = '3'; }", aba)
    m = tela.evaluate(MEDIR); erros = []
    igual = lambda a, b, folga=.06: abs(a - b) <= folga
    for c in m["capsulas"]:
        if not igual(c["raio"], c["h"] / 2): erros.append(f"1. raio {c['raio']} em altura {c['h']}: {c['nome']}")
        pedido = {"texto": 13, "etiqueta": 8, "lista": 13}.get(c["tipo"])   # 13 + a curva = os 16,2 da cápsula da Liz
        if pedido is None: continue
        certo = pedido + c["raio"] * (1 - math.pi / 4)
        if c["icone"]: esq = (c["h"] - 18) / 2   # ícone redondo na ponta: mesma folga em cima, embaixo e do lado
        else: esq = certo
        if not igual(c["esq"], esq): erros.append(f"3. esquerda {c['esq']:.2f}, certo {esq:.2f}: {c['nome']}")
        if c["tipo"] != "lista" and not c["redonda"] and not igual(c["dir"], certo): erros.append(f"3/4. direita {c['dir']:.2f}, certo {certo:.2f}: {c['nome']}")
    for r in m["redondas"]:
        if not (igual(r["cima"], r["baixo"]) and igual(r["cima"], r["lado"])): erros.append(f"2. fora do centro da curva: {r}")
    for lado in ("recuo", "recuoD", "esquerda", "direita", "meio"):
        if m[lado] and max(m[lado]) - min(m[lado]) > .06: erros.append(f"5. {lado} não bate: {m[lado]}")
    if abs(m['recuo'][0] - m['esquerda'][0] - 8) > .06: erros.append('5. o topo entra 8, como na Liz')
    assert m["capsulas"] and m["redondas"] and not erros, "\n".join(erros)


TORTO = """() => { aplicarTema(''); ir('aovivo');
  const R = e => e.getBoundingClientRect(), meio = e => R(e).top + R(e).height / 2, meioX = e => R(e).left + R(e).width / 2, erros = [], q = R($('#trib-q'));
  const perto = (a, b, o) => { if (Math.abs(a - b) > .6) erros.push(`${o}: ${a.toFixed(2)} e ${b.toFixed(2)}`); };
  const mostra = c => $$('.av-c').forEach(x => x.classList.toggle('on', x.dataset.c === c));
  mostra('calma'); const f = $('.varre'); f.style.animation = 'none'; f.style.transition = 'none';
  $$('[data-c=calma] .lin').forEach((l, i) => { f.style.transform = `translateY(${i * 100}%)`; perto(meio(f), meio(l), 'faixa na linha ' + (i + 1)); });
  const baixo = q.bottom - R(f).bottom; f.style.transform = 'none'; perto(R(f).top - q.top, baixo, 'folga de cima e de baixo'); perto(meioX(f), q.left + q.width / 2, 'faixa no centro'); f.style.cssText = '';
  for (const c of ['entrar', 'ler', 'docs', 'converter', 'planilha', 'pensar']) {
    mostra(c); const ps = [...$(`[data-c=${c}]`).children].filter(e => !e.matches('.scan')); ps.forEach(e => { e.style.animation = 'none'; e.style.transition = 'none'; });
    perto(Math.min(...ps.map(e => R(e).top)) - q.top, q.bottom - Math.max(...ps.map(e => R(e).bottom)), c + ' na altura');
    if (c !== 'ler') perto(Math.min(...ps.map(e => R(e).left)) - q.left, q.right - Math.max(...ps.map(e => R(e).right)), c + ' na largura');
    if (!['entrar', 'ler'].includes(c)) ps.forEach(e => perto(meio(e), q.top + q.height / 2, c + ' no meio'));
    ps.forEach(e => { e.style.animation = ''; });
  }
  perto(meio($('#av-ono .oculos')), meio($('#av-jan')), 'óculos e janela'); perto(meio($('.sinapse')), meio($('#av-jan')), 'fio e janela');
  $('#av-sobre').textContent = 'Nada em andamento';
  const base = e => { const s = document.createElement('span'); s.style.cssText = 'display:inline-block;width:1px;height:0'; e.append(s); return R(s).bottom; };
  perto(meio($('.av strong')), meio($('#av-sobre')), 'título na mesma linha');
  return erros; }"""


def test_ao_vivo_no_enquadramento_da_liz(tela):
    """Medidas tiradas da tela Ao vivo da Liz na mesma janela (840 x 762). Tudo cabe sem rolar: o terminal cedeu 64 para os três navegadores."""
    tela.set_viewport_size({"width": 840, "height": 762})
    tela.wait_for_timeout(100)   # a altura da tela acompanha a janela no quadro seguinte
    m = tela.evaluate("""() => { aplicarTema(''); ir('aovivo'); const t = s => { const r = document.querySelector(s).getBoundingClientRect(); return [r.width, r.height]; };
      return {cena: t('#av'), janela: t('#av-jan'), fio: t('.sinapse'), desenho: t('#av-ono'), terminal: t('#av-term')[1], sobra: document.querySelector('#tela').scrollHeight - document.querySelector('#tela').clientHeight}; }""")
    tela.set_viewport_size({"width": 1040, "height": 820})
    assert abs(m["cena"][1] - 267) < 1 and m["janela"] == [260, 184] and m["fio"] == [72, 40] and m["desenho"] == [300, 225] and m["terminal"] == 142 and m["sobra"] <= 0, m


def test_ao_vivo_sem_nada_torto(tela):
    """Cada peça da janelinha fica no centro da casa dela, em todas as cenas, e o título assenta na mesma linha."""
    m = tela.evaluate(TORTO)
    assert not m, "\n".join(m)


LEITURA = """tema => { aplicarTema(tema); const erros = [], p = {id: 'x', etapa: 'pronto', busca: 'Ana', pergunta: 'Status?', criado: '2026-12-22T12:40:00', processos: ['0000001-52.2024.5.06.0001'], ressalva_busca: '',
    candidatos: [['0000009-29.2024.5.06.0001', 'Arquivado'], ['0000001-52.2024.5.06.0001', ''], ['0000003-33.2024.4.05.0001', '']].map(([processo, situacao]) => ({processo, situacao, cliente: 'Ana', parte_contraria: 'Empresa', encontrado_em: []})),
    resposta: {resposta: 'Está com o juiz.', fontes: [], pdfs: [], secoes: [{titulo: 'Decisões', itens: [{rotulo: 'Sentença', texto: 'Não saiu.', fonte: 'Ata'}]}],
      linhas: [{processo: '0000001-52.2024.5.06.0001', empresa: 'Empresa', audiencia: 'conv', pericia: ['med'], momento: 'antes', recuperacao: 'nao',
        historico: [['2025-08-12', 'prot'], ['2025-10-07', 'audm'], ['2026-02-10', 'perm'], ['2026-09-15', 'instm'], ['2026-11-24', 'concl']].map(([data, situacao]) => ({data, situacao}))}]}};
  ir('consultar'); const el = cartaoPedido(p, false); document.querySelector('.tela').append(el);
  const r = n => n.getBoundingClientRect(), quer = (ok, t) => ok || erros.push(t), perto = (a, b) => Math.abs(a - b) < .6;
  const li = [...el.querySelectorAll('.lt li')]; quer(li.length === 10, 'etapas ' + li.length);
  li.forEach((x, i) => { const c = r(x), o = r(x.querySelector('i')), risco = getComputedStyle(x, '::before'); quer(perto(o.width, 14) && perto(o.height, 14) && parseFloat(getComputedStyle(x.querySelector('i')).borderRadius) === 7, 'ponto ' + i);
    quer(perto(o.left + 7, c.left + c.width / 2), 'ponto fora do meio ' + i); quer(perto(o.top, r(li[0].querySelector('i')).top), 'ponto fora da linha ' + i);
    if (i) quer(perto(parseFloat(risco.top) + 1, o.top - c.top + 7) && perto(parseFloat(risco.left), -c.width / 2) && perto(parseFloat(risco.width), c.width), 'traço não liga os centros ' + i);
    quer(x.scrollWidth <= Math.ceil(c.width), 'texto vaza ' + x.textContent); });
  quer(el.querySelectorAll('.lt .atual').length === 1, 'etapa atual');
  const s = [...el.querySelectorAll('.selo')]; quer(s.map(x => x.textContent).join() === 'Em andamento,A conferir,Arquivado', 'selos: ' + s.map(x => x.textContent));
  s.forEach(x => { const e = getComputedStyle(x), b = getComputedStyle(x, '::before'), h = r(x).height; quer(parseFloat(e.borderRadius) === h / 2, 'raio do selo'); quer(perto(parseFloat(e.paddingLeft) + 1, (h - parseFloat(b.height)) / 2 + 0), 'ponto do selo'); });
  quer(el.scrollWidth <= el.clientWidth, 'cartão vaza'); el.remove(); return erros; }"""


@pytest.mark.parametrize("tema", ["", "editorial-claro", "editorial-escuro", "jg-claro", "jg-escuro"])
def test_leitura_do_processo(tela, tema):
    """Linha do tempo, selos e detalhes medidos. Status vazio é "A conferir", nunca "Em andamento", e arquivado fica por último."""
    m = tela.evaluate(LEITURA, tema)
    assert not m, "\n".join(m)


def test_layout_da_liz(tela):
    """Medidas da tela da Liz na mesma janela de 840 x 762 (fonte/desenho/liz_viva.py), sem o que a pessoa tirou: contadores, fundo de linhas e barra lateral."""
    tela.set_viewport_size({"width": 840, "height": 762}); tela.evaluate("aplicarTema(''); ir('consultar')"); tela.wait_for_timeout(100)
    r = lambda s: tela.evaluate("s => { const r = document.querySelector(s).getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom].map(x => +x.toFixed(1)); }", s)
    topo, oc, tema, aba, cd = r(".topo"), r("#oculos"), r("#tema"), r("#abas .on"), r("section:not([hidden]) .cd")
    assert topo[1] == 16 and topo[3] - topo[1] == 48 and oc[0] - topo[0] == 8 and topo[2] - tema[2] == 8, (topo, oc, tema)
    assert abs(aba[1] - 80) < .6 and aba[3] - aba[1] == 30 and abs(cd[1] - 126) < .6, (aba, cd)
    assert tela.evaluate("document.querySelector('.contadores,.fundo,[class^=lc],.bon')") is None
    assert tela.evaluate("!!document.querySelector('#situacao')")
    tela.set_viewport_size({"width": 1040, "height": 820})


def test_capsula_acompanha_a_aba(tela):
    """A cápsula clara cobre exatamente a aba escolhida, também quando a largura da aba muda depois."""
    tela.evaluate("aplicarTema(''); ir('acessos'); $('#abas .on').style.width = '120px'"); tela.wait_for_timeout(100)
    m = tela.evaluate("(() => { const b = $('#abas .on').getBoundingClientRect(), i = $('#ind').getBoundingClientRect(), c = $('#ind').style.clipPath.match(/[0-9.]+/g).map(Number); return [i.left + c[3] - b.left, i.right - c[1] - b.right]; })()")
    tela.evaluate("$('#abas .on').style.width = ''"); assert max(map(abs, m)) < .6, m


def test_caixa_de_busca_responde_na_hora(tela):
    """Desmarcar o Astrea ou o Infinitum muda o aviso do cartão, fica guardado e volta ao estado certo se não guardar."""
    fora, url = tela, tela.url; tela = fora.context.browser.new_page()   # página nova: a dos outros testes não se atualiza
    tela.goto(url); tela.wait_for_selector("#abas .on"); tela.evaluate("revelar(true)"); tela.wait_for_function("!document.body.classList.contains('abrindo')")
    tela.evaluate("ir('config')"); est = lambda: tela.inner_text("#e-busca")
    for i, k in (("#u-astrea", "usar_astrea"), ("#u-infinitum", "usar_infinitum")):
        tela.click(i); tela.wait_for_function("k => E.config[k] === false && !$('#e-busca').textContent.includes(k === 'usar_astrea' ? 'Astrea' : 'Infinitum')", arg=k); assert C.ler()[k] is False
    assert "nenhum" in est().lower() and not tela.is_checked("#u-drive")
    tela.click("#u-drive"); tela.wait_for_function("() => E.config.usar_drive === true && $('#e-busca').textContent.includes('Drive')"); tela.click("#u-drive"); tela.wait_for_function("() => E.config.usar_drive === false")
    for i, k in (("#u-astrea", "usar_astrea"), ("#u-infinitum", "usar_infinitum")):
        tela.click(i); tela.wait_for_function("k => E.config[k] === true", arg=k)
    tela.route("**/api/config", lambda r: r.fulfill(status=400, content_type="application/json", body='{"erro": "x"}'))
    tela.locator("#u-astrea").click(); tela.wait_for_timeout(400); assert tela.is_checked("#u-astrea"); tela.close()


def test_letras_do_nome_com_o_mesmo_vao(tela):
    for t in ("", "editorial-claro"):
        a, b = tela.evaluate("t => { aplicarTema(t); const [o, n, p] = ['#h-o1', '#h-n', '#h-o2'].map(s => document.querySelector(s).getBoundingClientRect()); return [n.left - o.right, p.left - n.right]; }", t)
        assert abs(a - b) < .1 and a >= .9, (t, a, b)
    tela.evaluate("aplicarTema('')")


def test_emblema_jg_completo_e_so_uma_vez():
    s = (K.INTERFACE / "index.html").read_text(encoding="utf-8"); g = s[s.index('<svg class="jgpx"'):]; g = g[:g.index("</svg>")]
    assert g.count("<rect") == 94 and s.count('class="jgpx"') == 1 and "jgvet" not in s
