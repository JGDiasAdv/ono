# -*- coding: utf-8 -*-
"""
Baixa o PROCESSO COMPLETO do PJe (todos os documentos, em ordem cronológica crescente,
com marcadores e sumário no fim) para a pasta "Processos completos" do kit (ou a que estiver
em pasta_processos no config.ini), em <numero>.pdf.

Reaproveita o login do robo_pauta.py (CPF do config.ini + senha no Gerenciador de
Credenciais do Windows). Funciona para qualquer TRT (o TRT sai do número do processo).
Só baixa o que o PJe libera para o usuário logado: processos em segredo de justiça ou
em que o advogado não está habilitado não aparecem.

Uso:
  py baixar_processo.py 0000000-00.2026.5.02.0000 0000000-00.2026.5.15.0000
  py baixar_processo.py --fila      (lê "Processos completos\\_fila.txt", um número por linha)
  py baixar_processo.py <numero> --forcar   (baixa de novo mesmo se já baixou hoje)
"""
import base64, datetime as dt, json, os, re, subprocess, sys, time, traceback
import robo_pauta as rp
import senhas

def _saida():
    try:
        return rp.pasta_saida(rp.ler_config(), "pasta_processos", "Processos completos")
    except SystemExit:
        p = os.path.join(rp.PASTA, "Processos completos"); os.makedirs(p, exist_ok=True); return p
SAIDA = _saida()
FILA = os.path.join(SAIDA, "_fila.txt")
STATUS = os.path.join(SAIDA, "_status.json")   # um só para todos os navegadores: gravar_status junta, não troca
_status_lido = {}
TRAVA = os.path.join(SAIDA, f"_rodando{rp.SUFIXO}.lock")
os.makedirs(SAIDA, exist_ok=True)
RX = re.compile(r"(\d{7}-\d{2}\.\d{4}\.5\.(\d{2})\.\d{4})")

def log(m): rp.log("[PROCESSO] " + m)

def garantir_pypdf():
    try:
        import pypdf  # noqa
    except ImportError:
        log("instalando pypdf...")
        subprocess.run([sys.executable, "-m", "pip", "install", "pypdf"], check=False)

JS_GET = """async (u) => { try { const r = await fetch(u, {credentials:'include', signal: AbortSignal.timeout(90000)});
  const t = await r.text(); let j=null; try { j = JSON.parse(t) } catch(e) {}
  return {status: r.status, json: j, text: j ? null : t.slice(0,300)} } catch(e) { return {status:0, text:String(e)} } }"""
JS_BIN = """async (u) => { const r = await fetch(u, {credentials:'include'}); if (!r.ok) return {status:r.status};
  const b = new Uint8Array(await r.arrayBuffer()); let s=''; for (let i=0;i<b.length;i+=8192) s+=String.fromCharCode.apply(null,b.subarray(i,i+8192));
  return {status:r.status, ct:r.headers.get('content-type'), b64:btoa(s)} }"""


PASSAGEIRO = (0, 429, 500, 502, 503, 504)   # sem resposta, excesso de pedidos ou servidor engasgado: costuma passar sozinho

def ler_api(page, rota):
    """Consulta o PJe e insiste, com calma, quando o erro é passageiro. Senha e permissão (401, 403) não são repetidas."""
    r = {"status": 0, "json": None, "text": ""}
    for espera in (0, 1500, 5000, 15000):
        if espera:
            page.wait_for_timeout(espera)
        try:
            r = page.evaluate(JS_GET, rota)
        except Exception as e:   # a página trocou no meio da pergunta
            if page.is_closed():
                raise
            r = {"status": 0, "json": None, "text": e.__class__.__name__}
        if r.get("status") not in PASSAGEIRO:
            break
    return r


def pid_vivo(txt):
    """True se o processo que criou a trava ainda está rodando (Windows)."""
    try:
        pid = int(txt)
    except Exception:
        return False
    if os.name != "nt":
        return False
    import ctypes
    k = ctypes.windll.kernel32
    h = k.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return False
    code = ctypes.c_ulong()
    ok = k.GetExitCodeProcess(h, ctypes.byref(code))
    k.CloseHandle(h)
    return bool(ok) and code.value == 259  # STILL_ACTIVE

def ler_status():
    global _status_lido
    try:
        with open(STATUS, encoding="utf-8") as f: st = json.load(f)
    except Exception: st = {}
    _status_lido = json.loads(json.dumps(st))
    return st

def gravar_status(st):
    """Grava só o que este navegador mudou, por cima do que os outros gravaram nesse meio tempo."""
    global _status_lido
    meus = json.loads(json.dumps(st, default=str)); mudou = {k: v for k, v in meus.items() if _status_lido.get(k) != v}
    trava = STATUS + ".lock"
    for _ in range(100):
        try: os.close(os.open(trava, os.O_CREAT | os.O_EXCL)); break
        except OSError:
            try:
                if time.time() - os.path.getmtime(trava) > 10: os.remove(trava)   # ficou de um processo que caiu
            except OSError: pass
            time.sleep(.05)
    try:
        try:
            with open(STATUS, encoding="utf-8") as f: atual = json.load(f)
        except Exception: atual = {}
        tmp = STATUS + rp.NAV + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f: json.dump({**atual, **mudou}, f, ensure_ascii=False, indent=1)
        for vez in range(30):
            try: os.replace(tmp, STATUS); break
            except PermissionError:   # o programa está lendo neste instante (Windows)
                if vez == 29: raise
                time.sleep(.1)
        _status_lido = {**_status_lido, **mudou}
    finally:
        try: os.remove(trava)
        except OSError: pass

def baixar_bin(ctx, page, url):
    """Tenta pelo contexto do navegador (rápido, sem base64); se falhar, usa fetch na página."""
    try:
        r = ctx.request.get(url, timeout=180000)
        if r.ok:
            return r.body(), (r.headers.get("content-type") or "")
    except Exception:
        pass
    for espera in (0, 2000, 8000):
        if espera:
            page.wait_for_timeout(espera)
        try:
            b = page.evaluate(JS_BIN, url)
        except Exception as e:
            if page.is_closed():
                raise
            b = {"status": 0, "erro": e.__class__.__name__}
        if b.get("status") not in PASSAGEIRO:
            break
    if b.get("b64"):
        return base64.b64decode(b["b64"]), (b.get("ct") or "")
    return None, f"HTTP {b.get('status')}"

def baixar_varios(ctx, page, urls):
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


def achatar(itens):
    """Timeline -> lista plana de documentos (inclui anexos)."""
    out = []
    for x in itens or []:
        if not isinstance(x, dict): continue
        if x.get("documento") is False and not x.get("idUnicoDocumento"):
            continue  # movimento sem documento
        if x.get("id") is not None and (x.get("documento") or x.get("idUnicoDocumento") or x.get("tipo")):
            out.append(x)
        for k in ("anexos", "documentosVinculados", "filhos"):
            if isinstance(x.get(k), list):
                for a in x[k]:
                    if isinstance(a, dict): a.setdefault("_anexo_de", x.get("id"))
                out += achatar(x[k])
    return out


def json_para_pdf(pdfpage, corpo, numero, did):
    """Acórdãos vêm do PJe em JSON (ementa, relatório, voto, dispositivo...). Junta os trechos e imprime."""
    dbg = os.path.join(SAIDA, "_debug"); os.makedirs(dbg, exist_ok=True)
    open(os.path.join(dbg, f"{numero}_{did}.json"), "wb").write(corpo)
    try:
        j = json.loads(corpo.decode("utf-8", "replace"))
    except Exception:
        return None
    pdfs, htmls = [], []
    if isinstance(j, dict) and isinstance(j.get("conteudoBase64"), str):
        bruto = base64.b64decode(j["conteudoBase64"])
        if bruto[:4] == b"%PDF":
            return bruto
        try: h = bruto.decode("utf-8")
        except UnicodeDecodeError: h = bruto.decode("latin-1")
        if "<html" not in h.lower():
            h = "<html><head><meta charset='utf-8'></head><body>" + h + "</body></html>"
        return html_para_pdf(pdfpage, h)
    def anda(x, chave=""):
        if isinstance(x, dict):
            for k, v in x.items(): anda(v, k)
        elif isinstance(x, list):
            for v in x: anda(v, chave)
        elif isinstance(x, str):
            t = x.strip()
            if t.startswith("JVBER"):
                pdfs.append(base64.b64decode(t))
            elif len(t) > 40 and ("<p" in t or "<div" in t or "<span" in t or "<br" in t or "<html" in t.lower()):
                htmls.append((chave, t))
            elif len(t) > 400 and chave.lower() in ("conteudo", "texto", "html", "ementa", "relatorio", "voto", "fundamentacao", "dispositivo", "conclusao"):
                htmls.append((chave, "<p>" + t.replace("\n", "<br>") + "</p>"))
    anda(j)
    if pdfs:
        return pdfs[0]
    if not htmls:
        return None
    corpo_html = "".join(f"<div style='margin-bottom:14px'>{h}</div>" for _, h in htmls)
    return html_para_pdf(pdfpage, "<html><head><meta charset='utf-8'><style>body{font-family:Arial;font-size:12px;text-align:justify}</style></head><body>" + corpo_html + "</body></html>")

def html_para_pdf(pdfpage, html):
    try:
        pdfpage.set_content(html, wait_until="load", timeout=15000)
    except Exception as e:   # figura de fora que não abre: imprime o texto, que já está na página
        if "Timeout" not in e.__class__.__name__:
            raise
    return pdfpage.pdf(format="A4", print_background=True,
                       margin={"top": "15mm", "bottom": "15mm", "left": "15mm", "right": "15mm"})



def tentar_2fa(page, login):
    """Preenche o código do autenticador sozinho, se a chave foi configurada ("3 - CONFIGURAR AUTENTICADOR").
    Se o PDPJ recusar uma vez, não tenta de novo (evita bloqueio) e cai no preenchimento manual."""
    if getattr(login, "_2fa_recusado", False):
        return False
    import robo_totp
    uri = robo_totp.uri_guardada(login.cpf)
    if not uri:
        return False
    corpo = (page.locator("body").inner_text(timeout=3000) or "").lower()
    if not ("aplicativo de autentica" in corpo or "código apresentado" in corpo):
        return False  # não é a tela do código
    login.senha_aceita()   # só pede o código a quem acertou a senha
    if getattr(login, "_2fa_enviado", 0) and time.time() - login._2fa_enviado < 40 and ("inválid" in corpo or "invalid" in corpo or "incorret" in corpo):
        login._2fa_recusado = True
        log("  ! O PDPJ recusou o código automático. Digite manualmente e confira o autenticador na aba Acessos do ONO.")
        return False
    if getattr(login, "_2fa_enviado", 0) and time.time() - login._2fa_enviado < 35:
        return True  # aguardando a resposta do envio anterior
    # evita mandar código nos últimos segundos da janela de 30 s
    if not rp.VEZ.pegar(page, login):
        return True
    if 30 - (time.time() % 30) < 4:
        page.wait_for_timeout(5000)
    campo = page.locator("input#otp:visible, input[name=otp]:visible, input[autocomplete='one-time-code']:visible, input[type=text]:visible, input[type=number]:visible").first
    if campo.count() == 0:
        return False
    campo.fill(robo_totp.codigo_novo(uri, page.wait_for_timeout))
    botao = page.locator("#kc-login:visible, button:has-text('VALIDAR'):visible, input[type=submit]:visible").first
    login._2fa_enviado = time.time()
    rp.clicar_e_esperar(page, botao)
    log("  código do autenticador preenchido automaticamente")
    return True

@rp.com_vez
def entrar_grau(page, login, base, grau):
    """Entra no PJe do grau pedido (o SSO do PDPJ já está aberto, então não pede senha de novo)."""
    host = base.split("//")[1]
    login.tribunal = "TST" if grau == "tst" else "TRT" + re.sub(r"\D", "", host)
    rp.esquecer_grau(page, host)   # daqui em diante, "logado" só pode ser neste grau
    try:
        resp = page.goto(f"{base}/{grau}/login.seam", wait_until="domcontentloaded", timeout=60000)
        if rp.site_recusou(page, resp) and rp.limpar_site(page, host, login):
            resp = page.goto(f"{base}/{grau}/login.seam", wait_until="domcontentloaded", timeout=60000)
        if rp.site_recusou(page, resp):
            log(f"  {grau}: o site recusou o acesso (403)")
            return False
    except Exception as e:
        log(f"  goto {grau}: {e.__class__.__name__}")
    limite = time.time() + (60 if grau == "tst" else 90) - login.folga; ultimo = 0
    def pronta():
        u = page.url
        if rp.urlparse(u).netloc == rp.SSO_HOST:
            return page.locator("input:visible").count() > 0
        if "login.seam" in u:
            return time.time() - ultimo > 8 and page.locator("#btnSsoPdpj").count() > 0
        return f"/{grau}/" in u or "/pjekz" in u
    while time.time() < limite + login.folga:
        rp.assentar(page, pronta, 2000)
        url = page.url
        try:
            if rp.urlparse(url).netloc == rp.SSO_HOST:
                corpo = (page.locator("body").inner_text(timeout=3000) or "").lower()
                if "aplicativo de autentica" in corpo or "código apresentado" in corpo:
                    if tentar_2fa(page, login):
                        continue
                    primeira = not getattr(login, "_aviso_2fa", 0)
                    if primeira or time.time() - login._aviso_2fa > 60:
                        log(f"  >>> {grau}: o PDPJ pediu o código do autenticador — digite na janela do robô (aguardo até 3 min)")
                        login._aviso_2fa = time.time()
                        if primeira: limite = max(limite, time.time() + 180 - login.folga)   # espera a pessoa uma vez só: não segura a fila
                    continue
                login.preencher_sso(page)
                if login.senha_recusada or time.time() < getattr(login, "_sem_reenvio_ate", 0) or not senhas.candidatas(login.cpf, rp.senha_do_pje(login.cpf, login.tribunal, login.senha)):
                    return False   # sem senha que sirva, esperar não adianta
                continue
            if "login.seam" in url:
                btn = page.locator("#btnSsoPdpj")
                if btn.count() and time.time() - ultimo > 8:
                    btn.first.click(); ultimo = time.time()
                continue
            if f"/{grau}/" in url or "/pjekz" in url:
                page.goto(f"{base}/pjekz/painel/usuario-externo", wait_until="domcontentloaded", timeout=60000)
                if rp.assentar(page, lambda: login.logado(page, host), 8000):
                    login._senha_enviada = 0   # entrou: o próximo formulário de senha é de outro sistema, não recusa
                    return True
        except Exception as e:
            log(f"  aviso {grau}: {e.__class__.__name__}")
    return False


def entrar_primeiro(page, login, trt):
    """1º grau direto, com um login só. O caminho longo, com a pessoa ajudando na tela, fica para quando este não abre."""
    base = f"https://pje.trt{trt}.jus.br"
    if entrar_grau(page, login, base, "primeirograu"):
        return True
    if login.senha_recusada:   # insistir pioraria o bloqueio
        return False
    if getattr(login, "_senha_enviada", 0):   # a senha já foi uma vez e não entrou: daqui em diante só a pessoa digita
        login._sem_reenvio_ate = time.time() + 300
    return login.garantir(page, trt) and entrar_grau(page, login, base, "primeirograu")


def dados_basicos(page, numero):
    """O PJe responde 202 enquanto prepara o processo: pergunta de novo, cada vez mais devagar."""
    rota = f"/pje-consulta-api/api/processos/dadosbasicos/{numero}"
    db = ler_api(page, rota)
    for espera in (700, 1300, 2000, 3000, 5000, 6000):
        if db.get("status") != 202:
            break
        page.wait_for_timeout(espera)
        db = ler_api(page, rota)
    return db


GRAU_INDICE = {"segundograu": 2, "tst": "TST"}


class Anterior:
    """Download anterior do mesmo processo: evita baixar de novo o que já está no PDF."""
    def __init__(self, numero):
        self.docs, self.leitor, self.falhas = {}, None, []
        pdf, ind = os.path.join(SAIDA, f"{numero}.pdf"), os.path.join(SAIDA, f"{numero}_indice.json")
        try:
            from pypdf import PdfReader
            with open(ind, encoding="utf-8") as f:
                j = json.load(f)
            with open(pdf, "rb") as f:   # em memória: o arquivo é trocado no fim
                import io
                self.leitor = PdfReader(io.BytesIO(f.read()))
            total = len(self.leitor.pages)
            self.falhas = j.get("falhas") or []
            for d in j.get("documentos") or []:
                if 1 <= d["fls_inicio"] <= d["fls_fim"] <= total:
                    self.docs[(str(d.get("grau")), str(d["id_pje"]))] = d
        except Exception:
            self.docs, self.leitor = {}, None

    def achar(self, grau, did):
        return self.docs.get((str(GRAU_INDICE.get(grau, 1)), str(did)))

    def do_grau(self, grau):
        g = str(GRAU_INDICE.get(grau, 1))
        return [d for (k, _), d in self.docs.items() if k == g]

    def paginas(self, d):
        return [self.leitor.pages[i] for i in range(d["fls_inicio"] - 1, d["fls_fim"])]


def guardar_movimentos(page, numero, grau, idp, movimentos):
    """Linha do tempo completa (movimentos e documentos). Se falhar, os autos seguem e o aviso fica registrado."""
    import consultar_movimentacoes as cm
    tl = ler_api(page, f"/pje-comum-api/api/processos/id/{idp}/timeline?somenteDocumentosAssinados=true&buscarMovimentos=true&buscarDocumentos=true")
    if tl.get("status") != 200:
        movimentos["avisos"].append(f"{grau}: movimentações HTTP {tl.get('status')}"); return
    for it in cm.itens_timeline(tl.get("json")):
        movimentos["linhas"].append({**it, "grau": GRAU_INDICE.get(grau, 1), "categoria": cm.categoria(it["titulo"])})


def baixar_um(pw, ctx, page, pdfpage, login, numero, st):
    trt = int(RX.search(numero).group(2))
    base = f"https://pje.trt{trt}.jus.br"
    log(f"{numero}: TRT-{trt}, entrando...")
    tempos, relogio = [], time.time()
    def marcar(oque):
        nonlocal relogio
        tempos.append(f"{oque} {time.time() - relogio:.0f}s"); relogio = time.time()
    if not entrar_primeiro(page, login, trt):
        raise RuntimeError("não consegui fazer login no PJe deste TRT")
    docs, vistos, graus_ok, graus_falhos = [], set(), [], []
    antes = Anterior(numero)
    movimentos = {"processo": numero, "gerado_em": dt.datetime.now().isoformat(), "linhas": [], "avisos": []}
    reaproveitados = mantidos = 0
    TST = "https://pje.tst.jus.br"
    def manter(grau, ibase):
        """Não perder o que já tinha sido baixado de um grau que não abriu agora."""
        q = 0
        for v in antes.do_grau(grau):
            u = v.get("id_unico") or f"{grau}:{v['id_pje']}"
            if u in vistos: continue
            vistos.add(u); q += 1
            docs.append({"id": v["id_pje"], "idUnicoDocumento": v.get("id_unico"), "titulo": v["titulo"], "tipo": v.get("tipo"), "data": v.get("data"),
                         "_idp": None, "_grau": grau, "_base": ibase, "_anexo_de": v.get("anexo_de"), "_antes": v})
        return q
    for ibase, grau in ((base, "primeirograu"), (base, "segundograu"), (TST, "tst")):
        if grau == "tst" and "segundograu" not in graus_falhos and not any(d["_grau"] == "segundograu" for d in docs):
            log(f"{numero}: não passou pelo 2º grau, então não há o que procurar no TST"); continue
        ok_grau = grau == "primeirograu" or entrar_grau(page, login, ibase, grau)   # no 1º grau já entrou, logo acima
        if not ok_grau and grau != "tst":
            log(f"{numero}: {grau} demorou — tentando entrar de novo")
            page.wait_for_timeout(5000)
            ok_grau = entrar_grau(page, login, ibase, grau)
        marcar(f"entrar {GRAU_INDICE.get(grau, 1)}")
        if not ok_grau:
            log(f"{numero}: não entrei no {grau}"); graus_falhos.append(grau)
            mantidos += manter(grau, ibase)
            continue
        db = dados_basicos(page, numero)
        if db.get("status") == 202:
            db2 = ler_api(page, f"/pje-comum-api/api/processos?numero={numero}")
            log(f"{numero}: {grau}: fallback pje-comum-api HTTP {db2.get('status')}: {str(db2.get('json') or db2.get('text'))[:300]}")
            j2 = db2.get("json")
            if isinstance(j2, dict) and isinstance(j2.get("resultado"), list): db = {"status": 200, "json": j2["resultado"]}
            elif isinstance(j2, int): db = {"status": 200, "json": [{"id": j2}]}
            elif isinstance(j2, list): db = {"status": 200, "json": [({"id": x} if isinstance(x, int) else x) for x in j2]}
        lst = db.get("json") if isinstance(db.get("json"), list) else ([db["json"]] if isinstance(db.get("json"), dict) else [])
        ids = [x.get("id") for x in lst if x.get("id")]
        log(f"{numero}: {grau}: ids {ids} (HTTP {db.get('status')})")
        if not ids:
            log(f"{numero}: {grau}: resposta dadosbasicos: {str(db.get('json') or db.get('text'))[:400]}")
        novos = 0
        falhou = not ids and (db.get("status") in (0, 202) or (db.get("status") or 0) >= 500)   # erro do tribunal, não "processo inexistente"
        for idp in ids:
            tl = ler_api(page, f"/pje-comum-api/api/processos/id/{idp}/timeline?somenteDocumentosAssinados=true&buscarMovimentos=false&buscarDocumentos=true")
            if tl.get("status") != 200:
                log(f"{numero}: {grau}: timeline do id {idp} -> HTTP {tl.get('status')}")
                falhou = True
                continue
            for d in achatar(tl.get("json")):
                chave_u = d.get("idUnicoDocumento") or f"{grau}:{d['id']}"
                if chave_u in vistos: continue
                vistos.add(chave_u); d["_idp"] = idp; d["_grau"] = grau; d["_base"] = ibase; docs.append(d); novos += 1
            guardar_movimentos(page, numero, grau, idp, movimentos)
            # baixa já, enquanto a sessão está neste grau
        if falhou:
            graus_falhos.append(grau); mantidos += manter(grau, ibase)
        marcar("ler")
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
        log(f"{numero}: {grau}: {novos} documentos")
        if novos: graus_ok.append(grau)
    rp.esquecer_grau(page, base.split("//")[1])   # a pauta espera encontrar o 1º grau, não o último lido aqui
    if not graus_ok:   # nada lido agora: não apresentar o download antigo como se fosse novo
        raise RuntimeError("processo não encontrado ou sem documentos acessíveis no PJe"
                           + (f" (não entrei em: {', '.join(graus_falhos)})" if graus_falhos else ""))
    def chave(d): return (str(d.get("data") or d.get("dataJuntada") or "")[:16].replace("T", " "), int(d["id"]) if str(d["id"]).isdigit() else 0)
    docs.sort(key=chave)
    log(f"{numero}: {len(docs)} documentos no total ({', '.join(graus_ok)}); montando o PDF...")
    destino = os.path.join(SAIDA, f"{numero}.pdf")
    if not mantidos and not antes.falhas and len(docs) == len(antes.docs) and all(d.get("_antes") for d in docs):   # nada novo: o PDF que já existe é este mesmo
        os.utime(destino)   # conferido agora
        log("tempos: " + ", ".join(tempos))
        movimentos["linhas"].sort(key=lambda l: l["data"])
        with open(os.path.join(SAIDA, f"{numero}_movimentos.json"), "w", encoding="utf-8") as f: json.dump(movimentos, f, ensure_ascii=False, indent=1)
        log(f"{numero}: PRONTO — nenhum documento novo, o PDF já baixado continua valendo")
        return {"situacao": "PARCIAL" if graus_falhos else "OK", "sem_acesso": graus_falhos, "folhas": len(antes.leitor.pages), "documentos": len(docs), "falhas": 0, "arquivo": destino,
                "novos": 0, "graus_lidos": graus_ok, "mantidos_do_anterior": 0}

    from pypdf import PdfReader, PdfWriter
    import io
    w = PdfWriter(); indice = []; falhas = []
    for i, d in enumerate(docs, 1):
        did, idp = d["id"], d["_idp"]
        titulo = (d.get("titulo") or d.get("tipo") or "Documento").strip()
        data = str(d.get("data") or d.get("dataJuntada") or "")[:16].replace("T", " ")
        ident = d.get("idUnicoDocumento") or ""
        corpo, ct = d.get("_corpo"), d.get("_ct") or ""
        if corpo is None and not d.get("_antes"):
            falhas.append({"id": did, "titulo": titulo, "erro": ct}); continue
        try:
            if d.get("_antes"):
                pdfbytes = None
            elif "pdf" in ct.lower() or corpo[:4] == b"%PDF":
                pdfbytes = corpo
            elif "html" in ct.lower() or corpo.lstrip()[:1] == b"<":
                pdfbytes = html_para_pdf(pdfpage, corpo.decode("utf-8", "replace"))
            elif "json" in ct.lower() or corpo.lstrip()[:1] in (b"{", b"["):
                pdfbytes = json_para_pdf(pdfpage, corpo, numero, did)
                if not pdfbytes:
                    falhas.append({"id": did, "titulo": titulo, "erro": "acórdão em formato JSON não reconhecido (salvo em _debug para ajuste)"}); continue
            else:
                falhas.append({"id": did, "titulo": titulo, "erro": f"formato {ct} não convertido (baixe à mão)"}); continue
            paginas = antes.paginas(d["_antes"]) if d.get("_antes") else PdfReader(io.BytesIO(pdfbytes)).pages
            ini = len(w.pages) + 1
            for p in paginas: w.add_page(p)
            w.add_outline_item(f"{data[:10]} - { {'segundograu':'2º grau - ','tst':'TST - '}.get(d.get('_grau'),'') }{titulo} - Id {ident or did}", ini - 1)
            indice.append({"ordem": i, "id_pje": did, "id_unico": ident, "titulo": titulo, "tipo": d.get("tipo"), "grau": {"segundograu": 2, "tst": "TST"}.get(d.get("_grau"), 1),
                           "data": data, "anexo_de": d.get("_anexo_de"), "fls_inicio": ini, "fls_fim": len(w.pages)})
        except Exception as e:
            falhas.append({"id": did, "titulo": titulo, "erro": f"{e.__class__.__name__}: {str(e)[:120]}"})
        d.pop("_corpo", None)
        if i % 50 == 0: log(f"{numero}: {i}/{len(docs)}")
    # sumário no fim, como o PDF do PJe
    linhas = "".join(f"<tr><td>{x['data'][:10]}</td><td>{x['id_unico'] or x['id_pje']}</td><td>{x['titulo']}</td><td>{x['fls_inicio']}–{x['fls_fim']}</td></tr>" for x in indice)
    linhas_f = "".join(f"<li>{f['titulo']} (Id {f['id']}): {f['erro']}</li>" for f in falhas)
    html = (f"<html><head><meta charset='utf-8'><style>body{{font-family:Arial;font-size:10px}}table{{border-collapse:collapse;width:100%}}"
            f"td,th{{border:1px solid #bbb;padding:3px}}th{{background:#1F4E79;color:#fff}}</style></head><body>"
            f"<h2>Sumário — {numero}</h2><p>Gerado em {dt.datetime.now():%d/%m/%Y %H:%M} pelo robô do PJe. {len(indice)} documentos, {len(w.pages)} folhas.</p>"
            f"<table><tr><th>Data</th><th>Id</th><th>Documento</th><th>Fls.</th></tr>{linhas}</table>"
            + (f"<h3>Documentos que NÃO entraram (conferir no PJe)</h3><ul>{linhas_f}</ul>" if falhas else "") + "</body></html>")
    r = PdfReader(io.BytesIO(html_para_pdf(pdfpage, html)))
    ini = len(w.pages)
    for p in r.pages: w.add_page(p)
    w.add_outline_item("SUMÁRIO", ini)
    tmp = destino + ".parcial"
    with open(tmp, "wb") as f: w.write(f)
    os.replace(tmp, destino)
    json.dump({"processo": numero, "gerado_em": dt.datetime.now().isoformat(), "documentos": indice, "falhas": falhas},
              open(os.path.join(SAIDA, f"{numero}_indice.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    marcar("montar o PDF")
    log("tempos: " + ", ".join(tempos))
    movimentos["linhas"].sort(key=lambda l: l["data"])
    json.dump(movimentos, open(os.path.join(SAIDA, f"{numero}_movimentos.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if reaproveitados or mantidos:
        log(f"{numero}: {len(docs) - reaproveitados - mantidos} documento(s) novo(s), {reaproveitados} já estavam baixados")
    log(f"{numero}: PRONTO — {len(w.pages)} folhas, {len(indice)} docs, {len(falhas)} falha(s) -> {destino}")
    return {"situacao": "PARCIAL" if graus_falhos else "OK", "sem_acesso": graus_falhos, "folhas": len(w.pages), "documentos": len(indice), "falhas": len(falhas), "arquivo": destino,
            "novos": len(docs) - reaproveitados - mantidos, "graus_lidos": graus_ok, "mantidos_do_anterior": mantidos}

def main():
    args = sys.argv[1:]
    usar_fila = "--fila" in args
    import tribunais_eproc as te
    textos = list(args) + ([open(FILA, encoding="utf-8").read()] if usar_fila and os.path.exists(FILA) else [])
    numeros = list(dict.fromkeys(m.group(1) for a in textos for m in RX.finditer(a)))
    # TJs e TRFs do eproc (TJRS, TJSC, TJSE, TJRJ, TJMG, TJBA, TJSP, TRF2, TRF4, TRF6)
    numeros_eproc = list(dict.fromkeys(n for a in textos for n in te.numeros_cnj(a) if te.eh_eproc(n)))
    if not numeros and not numeros_eproc:
        if not usar_fila: print("Informe o número do processo no formato CNJ. Ex.: 0000000-00.2026.5.02.0000")
        return
    if os.path.exists(TRAVA) and time.time() - os.path.getmtime(TRAVA) < 3 * 3600 and pid_vivo(open(TRAVA).read().strip()):
        log("já existe um download em andamento; saindo."); return
    open(TRAVA, "w").write(str(os.getpid()))
    try:
        garantir_pypdf()
        cfg = rp.ler_config()
        cpf = rp.cpf_do_config(cfg)
        visivel = True
        login = rp.Login(cpf, rp.obter_senha(cpf), True)
        _orig_sso = login.preencher_sso
        login.preencher_sso = lambda pg: tentar_2fa(pg, login) or _orig_sso(pg)
        st = ler_status()
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            ctx, page = rp.abrir_contexto(pw, cfg, visivel, accept_downloads=True)
            impressor = rp.abrir_impressor(pw)
            pdfpage = impressor.new_page()
            hoje = dt.date.today().isoformat()
            for n in numeros:
                if "--forcar" not in args and st.get(n, {}).get("situacao") == "OK" and str(st[n].get("fim", ""))[:10] == hoje \
                        and os.path.exists(os.path.join(SAIDA, f"{n}.pdf")):
                    log(f"{n}: já baixado hoje — pulando (use --forcar para baixar de novo)"); continue
                # se o navegador foi fechado, abre de novo
                try:
                    if page.is_closed(): raise RuntimeError
                    page.evaluate("1")
                except Exception:
                    log("janela do navegador fechada — abrindo de novo")
                    try: ctx.close()
                    except Exception: pass
                    ctx, page = rp.abrir_contexto(pw, cfg, visivel, accept_downloads=True)
                st[n] = {"situacao": "BAIXANDO", "inicio": dt.datetime.now().isoformat()}; gravar_status(st)
                try:
                    st[n] = {**baixar_um(pw, ctx, page, pdfpage, login, n, st), "fim": dt.datetime.now().isoformat()}
                except Exception as e:
                    st[n] = {"situacao": "ERRO", "erro": f"{e.__class__.__name__}: {str(e)[:300]}", "fim": dt.datetime.now().isoformat()}
                    log(f"{n}: ERRO\n{traceback.format_exc()[-1200:]}")
                gravar_status(st)
                print(f"  -> {n}: {st[n].get('situacao')}", flush=True)
            if numeros_eproc:
                import consulta_eproc as ce
                try:
                    if page.is_closed(): raise RuntimeError
                    page.evaluate("1")
                except Exception:
                    try: ctx.close()
                    except Exception: pass
                    ctx, page = rp.abrir_contexto(pw, cfg, visivel, accept_downloads=True)
                ce.baixar_completo_lote(ctx, page, pdfpage, numeros_eproc, cfg, "--forcar" in args,
                                        avisar=lambda m: print(m, flush=True))
                st = ler_status()
            impressor.close()
            try: ctx.close()
            except Exception: pass
        if usar_fila and os.path.exists(FILA):
            # tira da fila o que foi baixado com sucesso; mantém o que deu erro para nova tentativa
            resto = [n for n in numeros + numeros_eproc if st.get(n, {}).get("situacao") != "OK"]
            open(FILA, "w", encoding="utf-8").write("\n".join(resto) + ("\n" if resto else ""))
    finally:
        try: os.remove(TRAVA)
        except Exception: pass

if __name__ == "__main__":
    main()
