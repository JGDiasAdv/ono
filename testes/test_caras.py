"""Identidade nova (Claro e Escuro): três caras conforme a aba, sem perder função e sem mexer nos cinco temas de sempre."""
import json, math, threading
import pytest
from playwright.sync_api import sync_playwright
from test_ono import C, CPF, painel
from estado_falso import encher

CARA = {"consultar": "a", "precisa": "a", "historico": "a", "config": "a", "aovivo": "b", "acessos": "b", "senhas": "b", "rotinas": "c", "tribunais": "c"}
VELHOS = ["", "editorial-claro", "editorial-escuro", "jg-claro", "jg-escuro"]


@pytest.fixture(scope="module")
def nav():
    C.salvar({"cpf": CPF}); C.guardar_senha("senha-de-teste")
    s = painel.Painel().servidor(0); threading.Thread(target=s.serve_forever, daemon=True).start()
    with sync_playwright() as pw:
        b = pw.chromium.launch(channel="chrome"); yield b, f"http://127.0.0.1:{s.server_address[1]}/"; b.close()
    s.shutdown()


def abrir(nav, etapa="pronto", tamanho=(1040, 820), calmo=True):
    b, url = nav; cx = b.new_context(viewport={"width": tamanho[0], "height": tamanho[1]}, **({"reduced_motion": "reduce"} if calmo else {})); g = cx.new_page(); g.erros = []; g.etapa = etapa
    g.on("pageerror", lambda e: g.erros.append(str(e)))
    g.on("console", lambda m: g.erros.append(m.text) if "Content Security" in m.text else None)
    def rota(r): x = r.fetch(); r.fulfill(response=x, body=json.dumps(encher(x.json(), g.etapa)))  # noqa: E704
    g.route("**/api/estado", rota); g.goto(url); g.wait_for_selector("#abas .on"); g.evaluate("revelar(true)"); g.evaluate("document.fonts.ready"); return g


def test_abre_na_identidade_nova_e_guarda_a_escolha(nav):
    g = abrir(nav); assert g.evaluate("[document.documentElement.dataset.luz, document.documentElement.dataset.tema || '', $('#tema-t').textContent]") == ["claro", "", "Claro"]
    nomes = []
    for _ in range(7): nomes.append(g.inner_text("#tema-t")); g.click("#tema")
    assert nomes == ["Claro", "Escuro", "Ai Meu Deus", "Acerola", "Goiaba", "Morango", "Abacaxi"]
    g.click("#tema"); g.reload(); g.wait_for_selector("#abas .on"); assert g.evaluate("document.documentElement.dataset.luz") == "escuro" and not g.erros
    g.context.close()


def test_cada_aba_com_a_sua_cara(nav):
    g = abrir(nav)
    for a, c in CARA.items():
        g.click(f"#abas [data-aba={a}]"); assert g.evaluate("document.documentElement.dataset.cara") == c, a
        assert g.is_visible(".topo #oculos") == (c == "a") and g.is_visible("#simbolo .sb") == (c == "b") and g.is_visible("#simbolo .sc") == (c == "c"), a
    assert not g.erros; g.context.close()


@pytest.mark.parametrize("etapa", ["localizar", "escolher", "baixar", "responder", "pronto"])
def test_estrela_no_centro_e_olhos_parados(nav, etapa):
    g = abrir(nav, etapa, calmo=False); g.evaluate("ir('consultar')"); g.wait_for_timeout(700)
    m = """() => { const c = e => { const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }, o = [...document.querySelectorAll('.topo .d-linear .cheio')].map(c), e = [...document.querySelectorAll('.topo .d-linear .estrela')];
      return {fora: e.map(c).map((p, i) => Math.hypot(p[0] - o[i][0], p[1] - o[i][1])), onde: e.map(c), luz: e.map(x => getComputedStyle(x).opacity)}; }"""
    a = g.evaluate(m); g.wait_for_timeout(500); b = g.evaluate(m)
    assert len(a["fora"]) == 2 and max(a["fora"]) < .1 and a["onde"] == b["onde"], a
    assert b["luz"] == (["1", "1"] if etapa == "pronto" else ["0.45", "0.45"]); assert not g.erros; g.context.close()


@pytest.mark.parametrize("etapa,passo,folhas", [("localizar", 1, 0), ("escolher", 1, 0), ("baixar", 2, 3), ("responder", 3, 6), ("pronto", 4, 6)])
def test_a_pasta_acompanha_o_pedido(nav, etapa, passo, folhas):
    g = abrir(nav, etapa); g.evaluate("ir('consultar'); 0")
    if etapa == "pronto": g.click(".lf[data-id=p1]")
    assert g.locator(".m-passos .feito,.m-passos .agora").count() == passo and g.locator(".folha.chegou").count() == folhas
    assert "Tem audiência marcada?" in g.inner_text(".nota-p") and g.is_visible(".presa") and g.evaluate("getComputedStyle($('.presa')).opacity") == ("1" if etapa == "pronto" else "0")
    if etapa == "pronto": assert "12/02/2027" in g.inner_text(".achado") and "212" in g.inner_text(".fls") and g.is_visible("text=Copiar mensagem")
    if etapa == "escolher": assert g.locator("#l-recentes >> text=Só este").count() == 3
    assert not g.erros; g.context.close()


def test_falha_e_espera_nunca_parecem_resposta(nav):
    g = abrir(nav); g.evaluate("ir('consultar'); 0")
    g.click(".lf[data-id=p4]"); assert g.inner_text(".m-tit") == "Esperando o tribunal" and g.evaluate("$('.presa').dataset.t") == "espera" and g.locator(".folha.chegou").count() == 0 and g.is_visible("text=Tentar mesmo assim")
    g.click(".falha-n .lk"); assert g.inner_text(".m-tit") == "Não terminou" and g.evaluate("$('.presa').dataset.t") == "ruim" and "recusou a consulta" in g.inner_text(".presa p")
    assert g.is_visible("#l-recentes >> text=Enviar PDF do processo") and not g.evaluate("document.documentElement.classList.contains('achou')"); g.context.close()


def test_quem_le_a_resposta_nao_perde_a_mesa(nav):
    g = abrir(nav); g.evaluate("ir('consultar'); 0"); g.click(".lf[data-id=p2]"); g.etapa = "baixar"; g.evaluate("atualizar()"); g.wait_for_timeout(200)
    assert "ANA" in g.inner_text(".etq .parte"); g.evaluate("Caras.novoPedido()"); assert "CARLA" in g.inner_text(".etq .parte"); g.context.close()


@pytest.mark.parametrize("etapa", ["pronto", "escolher"])
def test_nenhuma_funcao_se_perde(nav, etapa):
    """Todo botão que existe num tema de sempre existe também na identidade nova, na mesma aba."""
    g = abrir(nav, etapa); ver = "a => { ir(a); return [...document.querySelectorAll(`section[data-tela=${a}] :is(button,input,select,textarea,label.pl)`)].filter(e => e.offsetWidth || e.getClientRects().length).map(e => e.id || e.textContent.trim()).filter(Boolean); }"
    for a in CARA:
        g.evaluate("aplicarTema('')"); antes = set(g.evaluate(ver, a)); g.evaluate("aplicarTema('claro'); Caras.trocouTema()"); depois = set(g.evaluate(ver, a))
        falta = {x for x in antes - depois if x not in ("Ver resposta",) and not x.startswith(("PJe, todos", "TJRS"))}
        if a == "consultar" and etapa == "pronto": falta -= {"Cancelar", "Enviar PDF do processo", "Tentar mesmo assim", "Tentar de novo", "Dispensar"}   # aparecem ao pôr o pedido na mesa (teste acima)
        if a == "consultar" and etapa == "escolher": falta -= {"Cancelar", "Enviar PDF do processo", "Tentar mesmo assim", "Tentar de novo"}
        if a == "historico":   # a pasta abre no lugar, e lá dentro está o cartão inteiro
            g.evaluate("E.pedidos.forEach(p => abertos.add(p.id)); desenhar(true)"); falta -= set(g.evaluate("[...document.querySelectorAll('#l-historico :is(button,label.pl)')].map(e => e.textContent.trim())")); g.evaluate("abertos.clear()")
        assert not falta, (a, falta)
    g.context.close()


@pytest.mark.parametrize("largura", [840, 1040, 1366])
@pytest.mark.parametrize("luz", ["claro", "escuro"])
def test_medidas(nav, luz, largura):
    g = abrir(nav, tamanho=(largura, 768)); erros = []
    for a in CARA:
        g.evaluate("([l, a]) => { aplicarTema(l); ir(a); }", [luz, a])
        m = g.evaluate("""() => { const v = e => e.offsetWidth > 0, R = e => e.getBoundingClientRect(), t = $('#tela');
          return {sobra: t.scrollWidth - t.clientWidth, topo: R($('#abas .on')).top, meio: ['h1', '#situacao', '#tema', document.documentElement.dataset.cara === 'a' ? '#oculos' : '#simbolo'].map(s => R($(s)).top + R($(s)).height / 2),
            caps: [...document.querySelectorAll('section:not([hidden]) :is(button.pl,label.pl,select.pl,.chips span,input:not([type=checkbox]):not([type=file])),.topo .pl')].filter(v).map(e => [e.id || e.textContent.trim().slice(0, 20), R(e).height, parseFloat(getComputedStyle(e).borderTopLeftRadius)]),
            vaza: [...document.querySelectorAll('section:not([hidden]) .cd')].filter(e => v(e) && e.scrollWidth > e.clientWidth + 1).map(e => e.id || e.className)}; }""")
        if m["sobra"] > 0: erros.append(f"{a}: rola de lado {m['sobra']}")
        if abs(m["topo"] - 80) > .6: erros.append(f"{a}: abas em {m['topo']}")   # o topo não pula quando a cara muda
        if max(m["meio"]) - min(m["meio"]) > .6: erros.append(f"{a}: topo torto {m['meio']}")
        erros += [f"{a}: raio {r} em altura {h}: {n}" for n, h, r in m["caps"] if n not in ("busca",) and abs(r - h / 2) > .06] + [f"{a}: vaza {x}" for x in m["vaza"]]
    assert not erros and not g.erros, "\n".join(erros + g.erros); g.context.close()


def test_leitura_com_contraste(nav):
    """Texto de apoio e de estado com pelo menos 4,5 de contraste sobre o cartão e sobre o fundo, nas três caras e nas duas luzes."""
    g = abrir(nav); ruins = []
    def lum(c):
        c = c.strip().lstrip("#"); c = "".join(x * 2 for x in c) if len(c) == 3 else c
        v = [int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)]; v = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in v]; return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]
    for luz in ("claro", "escuro"):
        for aba in ("consultar", "senhas", "tribunais"):
            q = g.evaluate("([l, a]) => { aplicarTema(l); ir(a); const s = getComputedStyle(document.documentElement); return Object.fromEntries(['--texto','--cinza','--verde','--ocre','--verm','--cartao','--fundo'].map(k => [k, s.getPropertyValue(k)])); }", [luz, aba])
            for t, f in [(t, "--cartao") for t in ("--texto", "--cinza", "--verde", "--ocre", "--verm")] + [("--texto", "--fundo"), ("--cinza", "--fundo")]:
                a, b = sorted((lum(q[t]), lum(q[f])), reverse=True); k = (a + .05) / (b + .05)
                if k < 4.5: ruins.append(f"{luz} {aba} {t} sobre {f}: {k:.2f}")
    assert not ruins, "\n".join(ruins); g.context.close()


@pytest.mark.parametrize("tema", VELHOS)
def test_temas_de_sempre_nao_mudaram(nav, tema):
    g = abrir(nav)
    for a in CARA:
        m = g.evaluate("async ([t, a]) => { ir('consultar'); aplicarTema(t); mostrarTema(); Caras.trocouTema(); ir(a); await new Promise(ok => setTimeout(ok, 40)); await Promise.allSettled($('.ct').getAnimations().map(x => x.finished)); const d = document.documentElement.dataset; return [d.luz || '', d.cara || '', [...document.querySelectorAll('.so-novo,.dz,.lf,.arq-p,.mapa')].filter(e => e.offsetWidth || e.getClientRects().length).map(e => e.id || String(e.className)), getComputedStyle($('.ct')).maxWidth, getComputedStyle($('#h-dp')).display]; }", [tema, a])
        assert m[:3] == ["", "", []] and m[3] == "880px" and m[4] != "none", (tema, a, m)
    assert not g.erros; g.context.close()


def test_passagem_suave_entre_caras(nav):
    g = abrir(nav, calmo=False); g.evaluate("ir('consultar'); window.vezes = 0; const f = document.startViewTransition.bind(document); document.startViewTransition = c => { vezes++; return f(c); }; 0")
    g.click("#abas [data-aba=historico]"); assert g.evaluate("[vezes, aba]") == [0, "historico"]   # mesma cara: a tela desliza, como sempre
    g.click("#abas [data-aba=aovivo]"); g.wait_for_selector("[data-tela=aovivo]:not([hidden])"); assert g.evaluate("vezes") == 1
    g.click("#abas [data-aba=rotinas]"); g.click("#abas [data-aba=config]"); g.wait_for_selector("[data-tela=config]:not([hidden])"); g.wait_for_timeout(500)   # clicar depressa não trava nem troca a ordem
    assert g.evaluate("document.documentElement.dataset.cara") == "a" and not g.erros; g.context.close()


def test_senha_nunca_na_tela(nav):
    g = abrir(nav)
    for a in CARA: g.evaluate("a => ir(a)", a); assert "senha-de-teste" not in g.content()
    g.context.close()


def test_abertura_termina_no_lugar(nav):
    b, url = nav; g = b.new_context(viewport={"width": 1040, "height": 820}).new_page(); erros = []; g.on("pageerror", lambda e: erros.append(str(e))); g.goto(url); g.wait_for_timeout(1500); g.mouse.click(500, 700); g.wait_for_timeout(1800)
    assert g.evaluate("!document.body.classList.contains('abrindo') && !$('#cena')") and g.is_visible("h1") and not erros; g.context.close()


def test_marcar_varios_processos_e_consultar(nav):
    """Marca, desmarca, marca todos sem os arquivados, e a lista que vai ao programa é a que está na tela."""
    g = abrir(nav, "escolher"); idas = []; g.route("**/api/escolher", lambda r: (idas.append(r.request.post_data_json), r.fulfill(json={})))
    g.evaluate("ir('consultar'); 0"); cx = g.locator("#l-recentes .esc input"); b = g.locator("#l-recentes .pl.on"); assert cx.count() == 3 and b.is_disabled() and b.inner_text() == "Marque os processos"
    cx.nth(0).check(); assert b.inner_text() == "Consultar 1 processo"; g.click("text=marcar os 2 não arquivados"); assert [cx.nth(i).is_checked() for i in range(3)] == [True, True, False] and b.inner_text() == "Consultar 2 processos"
    g.locator("#l-recentes .esc strong").nth(2).click(); assert b.inner_text() == "Consultar 3 processos"   # tocar no nome também marca
    g.evaluate("feitos.clear(); desenhar(true)"); assert b.inner_text() == "Consultar 3 processos"          # o cartão refeito não perde as marcas
    b.click(); g.wait_for_timeout(200); assert len(idas) == 1 and len(set(idas[0]["processos"])) == 3 and not g.erros; g.context.close()
