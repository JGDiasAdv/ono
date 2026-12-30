"""1.3.0, velocidade: esperas que terminam quando a página fica pronta, grau trocado sem cookie velho, documentos de 4 em 4."""
R = '/tmp/ono_v1/'
def sub(f, pares):
    s = open(R + f, encoding='utf-8', newline='').read()
    for a, b in pares:
        assert s.count(a) == 1, (f, s.count(a), a[:110])
        s = s.replace(a, b)
    open(R + f, 'w', encoding='utf-8', newline='').write(s)


sub('ono/motor/robo_pauta.py', [
    ('''# ----------------------------------------------------------------- login
class ForaDoAr(Exception):
    pass
''', '''# ----------------------------------------------------------------- login
class ForaDoAr(Exception):
    pass


def assentar(page, pronto, ate_ms, minimo_ms=300):
    """Espera a página ficar pronta para o próximo passo, no máximo ate_ms. Substitui a espera fixa: site rápido não paga por site lento."""
    fim = time.time() + ate_ms / 1000
    page.wait_for_timeout(minimo_ms)
    while time.time() < fim:
        try:
            if pronto():
                return True
        except Exception:   # a página está trocando
            if page.is_closed():
                raise
        page.wait_for_timeout(200)
    return False


def clicar_e_esperar(page, botao, ate_ms=4000):
    """Clica e espera o site responder com outra página."""
    antes = page.url
    botao.click()
    if assentar(page, lambda: page.url != antes, ate_ms):
        try:
            page.wait_for_load_state("domcontentloaded", timeout=10000)
        except Exception:
            pass


def esquecer_grau(page, host):
    """O PJe guarda um grau por vez nos cookies do tribunal: sem apagar, a consulta seguinte lê o grau anterior.
    O login do PDPJ (SSO) fica, então a senha não vai de novo."""
    dominio = re.escape(host.removeprefix("pje."))
    page.context.clear_cookies(domain=re.compile(rf"(^|\\.){dominio}$"))
'''),
    ('''        page.locator("#kc-login:visible, button:has-text('VALIDAR'):visible, input[type=submit]:visible").first.click()
        self._2fa_enviado = time.time()
        log("  código do autenticador preenchido automaticamente")
        page.wait_for_timeout(4000)
''', '''        self._2fa_enviado = time.time()
        clicar_e_esperar(page, page.locator("#kc-login:visible, button:has-text('VALIDAR'):visible, input[type=submit]:visible").first)
        log("  código do autenticador preenchido automaticamente")
'''),
    ('''        botao.click()
        page.wait_for_timeout(4000)

    def garantir''', '''        clicar_e_esperar(page, botao)

    def garantir'''),
    ('''        while time.time() < limite:
            page.wait_for_timeout(2000)
            if self.logado(page, host):
                self._senha_enviada''', '''        def pronta():
            u = page.url
            if urlparse(u).netloc == SSO_HOST:
                return page.locator("input:visible").count() > 0
            if "login.seam" in u:
                return time.time() - ultimo_clique > 8 and page.locator("#btnSsoPdpj").count() > 0
            return self.logado(page, host) or "/primeirograu/" in u
        while time.time() < limite:
            assentar(page, pronta, 2000)
            if self.logado(page, host):
                self._senha_enviada'''),
])
sub('ono/motor/baixar_processo.py', [
    ('''def achatar(itens):''', '''def baixar_varios(ctx, page, urls):
    """Baixa um lote de documentos ao mesmo tempo, pela mesma sessão. O que não vier assim é pedido de novo, um por um."""
    import asyncio
    feitos = [None] * len(urls)
    pedir = getattr(ctx.request, "_impl_obj", None)   # parte interna do Playwright, de versão fixa: testes/test_navegador.py confere
    if pedir is not None and len(urls) > 1:
        async def um(u):
            try:
                r = await pedir.get(u, None, None, None, None, None, 180000, None, None, None, None)
                try:
                    return (await r.body(), r.headers.get("content-type") or "") if r.ok else None
                finally:
                    await r.dispose()   # não deixa os autos inteiros na memória do navegador
            except Exception:
                return None
        async def todos():
            return await asyncio.gather(*(um(u) for u in urls))
        try:
            feitos = ctx._sync(todos())
        except Exception as e:
            log(f"  aviso: lote de documentos: {e.__class__.__name__}")
    if len(urls) > 1 and not any(feitos) and pedir is not None:
        page.wait_for_timeout(2000)   # o tribunal recusou o lote: respira antes de pedir um por um
    return [f or baixar_bin(ctx, page, u) for f, u in zip(feitos, urls)]


LOTE = 4   # um navegador comum pede até 6 arquivos por vez ao mesmo site


def achatar(itens):'''),
    ('''    pdfpage.set_content(html, wait_until="load", timeout=60000)
''', '''    try:
        pdfpage.set_content(html, wait_until="load", timeout=15000)
    except Exception as e:   # figura de fora que não abre: imprime o texto, que já está na página
        if "Timeout" not in e.__class__.__name__:
            raise
'''),
    ('''    botao.click()
    login._2fa_enviado = time.time()
    log("  código do autenticador preenchido automaticamente")
    page.wait_for_timeout(4000)
''', '''    login._2fa_enviado = time.time()
    rp.clicar_e_esperar(page, botao)
    log("  código do autenticador preenchido automaticamente")
'''),
    ('''    login.tribunal = "TST" if grau == "tst" else "TRT" + re.sub(r"\\D", "", host)
''', '''    login.tribunal = "TST" if grau == "tst" else "TRT" + re.sub(r"\\D", "", host)
    rp.esquecer_grau(page, host)   # daqui em diante, "logado" só pode ser neste grau
'''),
    ('''    while time.time() < limite:
        page.wait_for_timeout(2000)
        url = page.url
''', '''    def pronta():
        u = page.url
        if rp.urlparse(u).netloc == rp.SSO_HOST:
            return page.locator("input:visible").count() > 0
        if "login.seam" in u:
            return time.time() - ultimo > 8 and page.locator("#btnSsoPdpj").count() > 0
        return f"/{grau}/" in u or "/pjekz" in u
    while time.time() < limite:
        rp.assentar(page, pronta, 2000)
        url = page.url
'''),
    ('''                login.preencher_sso(page); continue
''', '''                login.preencher_sso(page)
                if login.senha_recusada or not rp.senha_do_pje(login.cpf, login.tribunal, login.senha):
                    return False   # sem senha que sirva, esperar não adianta
                continue
'''),
    ('''                page.wait_for_timeout(5000)
                if login.logado(page, host):
                    return True
''', '''                if rp.assentar(page, lambda: login.logado(page, host), 8000):
                    login._senha_enviada = 0   # entrou: o próximo formulário de senha é de outro sistema, não recusa
                    return True
'''),
    ('''GRAU_INDICE = {''', '''
def entrar_primeiro(page, login, trt):
    """1º grau direto, com um login só. O caminho longo, com a pessoa ajudando na tela, fica para quando este não abre."""
    base = f"https://pje.trt{trt}.jus.br"
    if entrar_grau(page, login, base, "primeirograu"):
        return True
    if login.senha_recusada:   # insistir pioraria o bloqueio
        return False
    return login.garantir(page, trt) and entrar_grau(page, login, base, "primeirograu")


def dados_basicos(page, numero):
    """O PJe responde 202 enquanto prepara o processo: pergunta de novo, cada vez mais devagar."""
    rota = f"/pje-consulta-api/api/processos/dadosbasicos/{numero}"
    db = page.evaluate(JS_GET, rota)
    for espera in (700, 1300, 2000, 3000, 5000, 6000):
        if db.get("status") != 202:
            break
        page.wait_for_timeout(espera)
        db = page.evaluate(JS_GET, rota)
    return db


GRAU_INDICE = {'''),
    ('''    if not login.garantir(page, trt):
        raise RuntimeError("não consegui fazer login no PJe deste TRT")
''', '''    tempos, relogio = [], time.time()
    def marcar(oque):
        nonlocal relogio
        tempos.append(f"{oque} {time.time() - relogio:.0f}s"); relogio = time.time()
    if not entrar_primeiro(page, login, trt):
        raise RuntimeError("não consegui fazer login no PJe deste TRT")
'''),
    ('''        ok_grau = entrar_grau(page, login, ibase, grau)
        if not ok_grau and grau != "tst":''', '''        if grau == "tst" and "segundograu" not in graus_falhos and not any(d["_grau"] == "segundograu" for d in docs):
            log(f"{numero}: não passou pelo 2º grau, então não há o que procurar no TST"); continue
        ok_grau = grau == "primeirograu" or entrar_grau(page, login, ibase, grau)   # no 1º grau já entrou, logo acima
        if not ok_grau and grau != "tst":'''),
    ('''            page.wait_for_timeout(5000)
            ok_grau = entrar_grau(page, login, ibase, grau)
        if not ok_grau:''', '''            page.wait_for_timeout(5000)
            ok_grau = entrar_grau(page, login, ibase, grau)
        marcar(f"entrar {GRAU_INDICE.get(grau, 1)}")
        if not ok_grau:'''),
    ('''        db = page.evaluate(JS_GET, f"/pje-consulta-api/api/processos/dadosbasicos/{numero}")
        for _t in range(6):
            if db.get("status") != 202: break
            page.wait_for_timeout(3000)
            db = page.evaluate(JS_GET, f"/pje-consulta-api/api/processos/dadosbasicos/{numero}")
''', '''        db = dados_basicos(page, numero)
'''),
    ('''        do_grau = [x for x in docs if x.get("_grau") == grau and not x.get("_antes")]
        for i, d in enumerate(do_grau, 1):
            d["_antes"] = antes.achar(grau, d["id"])
            if d["_antes"]:
                reaproveitados += 1; continue
            if i % 20 == 0: log(f"{numero}: {grau}: baixando documento {i} de {len(do_grau)}")
            corpo, ct = baixar_bin(ctx, page, f"{ibase}/pje-comum-api/api/processos/id/{d['_idp']}/documentos/id/{d['id']}/conteudo")
            d["_corpo"], d["_ct"] = corpo, ct
''', '''        marcar("ler")
        do_grau = [x for x in docs if x.get("_grau") == grau and not x.get("_antes")]
        for d in do_grau:
            d["_antes"] = antes.achar(grau, d["id"])
        faltam = [d for d in do_grau if not d["_antes"]]
        reaproveitados += len(do_grau) - len(faltam)
        for i in range(0, len(faltam), LOTE):
            lote = faltam[i:i + LOTE]
            if len(faltam) > LOTE: log(f"{numero}: {grau}: baixando documento {i + len(lote)} de {len(faltam)}")
            for d, (corpo, ct) in zip(lote, baixar_varios(ctx, page, [f"{ibase}/pje-comum-api/api/processos/id/{d['_idp']}/documentos/id/{d['id']}/conteudo" for d in lote])):
                d["_corpo"], d["_ct"] = corpo, ct
        marcar(f"baixar {len(faltam)} doc.")
'''),
    ('''    if not graus_ok:   # nada lido agora''', '''    rp.esquecer_grau(page, base.split("//")[1])   # a pauta espera encontrar o 1º grau, não o último lido aqui
    if not graus_ok:   # nada lido agora'''),
    ('''    movimentos["linhas"].sort(key=lambda l: l["data"])
''', '''    marcar("montar o PDF")
    log("tempos: " + ", ".join(tempos))
    movimentos["linhas"].sort(key=lambda l: l["data"])
'''),
])
sub('ono/motor/consultar_movimentacoes.py', [
    ('''    db = page.evaluate(bp.JS_GET, f"/pje-consulta-api/api/processos/dadosbasicos/{numero}")
    for _ in range(6):
        if db.get("status") != 202:
            break
        page.wait_for_timeout(3000)
        db = page.evaluate(bp.JS_GET, f"/pje-consulta-api/api/processos/dadosbasicos/{numero}")
''', '''    db = bp.dados_basicos(page, numero)
'''),
    ('''    if not login.garantir(page, trt):
''', '''    if not bp.entrar_primeiro(page, login, trt):
'''),
    ('''        if not bp.entrar_grau(page, login, base, grau):
''', '''        if grau != "primeirograu" and not bp.entrar_grau(page, login, base, grau):   # no 1º já entrou, logo acima
'''),
    ('''    linhas.sort(key=lambda l: l["data"])
    return {"linhas": linhas, "avisos": avisos}''', '''    rp.esquecer_grau(page, base.split("//")[1])   # a pauta espera encontrar o 1º grau
    linhas.sort(key=lambda l: l["data"])
    return {"linhas": linhas, "avisos": avisos}'''),
])
sub('ono/motor/consulta_audiencias.py', [
    ('''    if not login.garantir(page, trt):
        return {"erro": "sem login"}
    if not bp.entrar_grau(page, login, base, "primeirograu"):
''', '''    if not bp.entrar_primeiro(page, login, trt):
'''),
    ('''    base = f"https://pje.trt{trt}.jus.br"
''', ''),
])
sub('ono/motor_exec.py', [
    ('''            ultimas: list[str] = []
''', '''            ultimas: list[str] = []
            inicio = time.time()
'''),
    ('''                ultimas = (ultimas + [t])[-60:]
''', '''                if "tempos: " in t:   # quanto levou cada etapa, sem número nem nome: fica no registro para achar lentidão
                    K.anotar("  " + t[t.index("tempos: "):][:600])
                    continue
                ultimas = (ultimas + [t])[-60:]
'''),
    ('''            codigo = p.wait()
''', '''            codigo = p.wait()
            K.anotar(f"motor: {script} terminou em {time.time() - inicio:.0f}s (código {codigo})")
'''),
])
# tribunal de mentira: recusa de senha de verdade, em vez de pular a função do login
sub('testes/apoio/motor_falso.py', [
    ('''    grau = "tst" if''', '''    if os.path.exists(BLOQUEAR):
        if "sso.cloud.pje" in u: return route.fulfill(content_type="text/html", body="<html><body>Nome de usuário ou senha inválida<form><input name=username><input type=password><button type=submit>Entrar</button></form></body></html>")
        if "/api/" in u: return route.fulfill(status=401, body="{}")
        return route.fulfill(status=302, headers={"location": "https://sso.cloud.pje.jus.br/auth"})
    grau = "tst" if'''),
    ('''abrir = rp.abrir_contexto
''', '''BLOQUEAR = os.path.join(os.environ["ONO_DADOS"], "bloquear")
abrir = rp.abrir_contexto
'''),
    ('''if os.path.exists(os.path.join(os.environ["ONO_DADOS"], "bloquear")):
    rp.Login.garantir = lambda self, page, n: (open(os.path.join(rp.DADOS, "PDPJ_SENHA_BLOQUEADA.txt"), "w").write("senha recusada"), False)[1]
''', ''),
])
open(R + 'testes/test_velocidade.py', 'w', encoding='utf-8').write('''"""O motor pede os documentos em lotes, pela mesma sessão, sem trocar a ordem nem perder o que falhou. Site de mentira, neste computador."""
import http.server, sys, threading, time
from playwright.sync_api import sync_playwright
from test_ono import C, CPF, K   # mesma pasta de dados simulada


def test_lote_na_ordem_e_com_nova_tentativa(tmp_path):
    vistos, juntos, pico, trava = {}, [0], [0], threading.Lock()

    class Site(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_GET(self):
            with trava:
                vistos[self.path] = vistos.get(self.path, 0) + 1; juntos[0] += 1; pico[0] = max(pico[0], juntos[0])
            time.sleep(.3 if self.path.startswith("/doc") else 0)
            ruim = self.path == "/doc3" and vistos[self.path] == 1 or "sessao=1" not in (self.headers.get("Cookie") or "") and self.path != "/"
            with trava: juntos[0] -= 1
            self.send_response(503 if ruim else 200); self.send_header("Content-Type", "application/pdf" if self.path != "/" else "text/html")
            if self.path == "/": self.send_header("Set-Cookie", "sessao=1")
            self.end_headers(); self.wfile.write(self.path.encode())

    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Site); threading.Thread(target=s.serve_forever, daemon=True).start()
    C.salvar({"cpf": CPF, "pasta_processos": str(tmp_path / "proc")})
    import os; os.environ["ONO_MOTOR"] = str(K.MOTOR)
    sys.path.insert(0, str(K.CODIGO_MOTOR))
    import baixar_processo as bp, navegador
    b = f"http://127.0.0.1:{s.server_port}"
    with sync_playwright() as pw:
        ctx, page = navegador.abrir(pw, tmp_path / "perfil"); page.goto(b + "/")
        t = time.time(); r = bp.baixar_varios(ctx, page, [f"{b}/doc{i}" for i in range(1, 5)]); t = time.time() - t
        ctx.close()
    s.shutdown()
    assert [c for c, _ in r] == [f"/doc{i}".encode() for i in range(1, 5)] and all("pdf" in ct for _, ct in r), r
    assert pico[0] == bp.LOTE and vistos["/doc3"] == 2 and vistos["/doc1"] == 1 and t < 1.1, (pico, vistos, t)
''')
