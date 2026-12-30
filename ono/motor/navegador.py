# -*- coding: utf-8 -*-
"""
O navegador do ONO.

- Em tudo, o Chromium que vem com o ONO, na pasta dele. O Edge e o Chrome do computador são só reserva, para quando ele não foi baixado.
- Nos tribunais ele abre com janela e perfil próprio, porque vários TRTs recusam navegador sem janela com erro 403 (22/12/2026). A janela fica
  fora da área visível e fora da barra de tarefas (Recolher), e a página aparece dentro do ONO (Espelho). A identificação é a do próprio
  navegador, que continua dizendo que é automatizado: nada é trocado nem disfarçado.
- No Astrea e para transformar documento em PDF, o Chromium do ONO, sem janela, também como no robô.
- No máximo duas páginas abertas: a principal e a última que o site abriu por conta própria.
"""
import asyncio, json, os, re, threading, time
from multiprocessing.connection import Client

TAMANHO = {"width": 1280, "height": 860}


LONGE = ["--window-position=-32000,-32000"]


def com_janela():
    """No Windows sempre há tela. Fora dele (testes), só quando existe uma."""
    return os.name == "nt" or bool(os.environ.get("DISPLAY"))


PROPRIO = ("chromium", "msedge", "chrome")   # primeiro o do ONO; os outros, só se ele não estiver instalado ou não abrir


class Recolher(threading.Thread):
    """Tira da barra de tarefas as janelas que este processo abriu nos tribunais e devolve para longe as que o site abrir na tela.
    Só olha para os navegadores filhos deste processo: o Edge e o Chrome da pessoa nunca são tocados."""

    def __init__(self):
        super().__init__(daemon=True)
        self.vistas, self.nossos, self.fim = set(), {}, threading.Event()

    def run(self):
        while not self.fim.wait(.15):
            try:
                self.uma_vez()
            except Exception as e:   # sem isto a pesquisa anda do mesmo jeito, só com um botão a mais na barra
                _anotar("janela", "barra de tarefas", e)
                return

    @staticmethod
    def pais():
        """{processo: quem o abriu}"""
        import ctypes
        from ctypes import wintypes as w

        class Entrada(ctypes.Structure):
            _fields_ = [("tam", w.DWORD), ("uso", w.DWORD), ("pid", w.DWORD), ("heap", ctypes.c_void_p), ("mod", w.DWORD), ("fios", w.DWORD), ("pai", w.DWORD),
                        ("base", w.LONG), ("marcas", w.DWORD), ("exe", w.WCHAR * 260)]
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.CreateToolhelp32Snapshot.restype = w.HANDLE
        k.Process32FirstW.argtypes = k.Process32NextW.argtypes = [w.HANDLE, ctypes.POINTER(Entrada)]
        k.CloseHandle.argtypes = [w.HANDLE]
        foto, e, r = k.CreateToolhelp32Snapshot(2, 0), Entrada(), {}
        e.tam = ctypes.sizeof(Entrada)
        tem = k.Process32FirstW(foto, ctypes.byref(e))
        while tem:
            r[e.pid] = e.pai
            tem = k.Process32NextW(foto, ctypes.byref(e))
        k.CloseHandle(foto)
        return r

    def nosso(self, pid):
        if pid not in self.nossos:
            pais, p, passos = self.pais(), pid, 0
            while p and p != os.getpid() and passos < 12:
                p, passos = pais.get(p, 0), passos + 1
            self.nossos[pid] = p == os.getpid()
        return self.nossos[pid]

    def uma_vez(self):
        import ctypes
        from ctypes import wintypes as w
        u, achadas = ctypes.WinDLL("user32"), []
        u.GetWindowLongPtrW.restype, u.GetWindowLongPtrW.argtypes = ctypes.c_ssize_t, [w.HWND, ctypes.c_int]
        u.SetWindowLongPtrW.argtypes = [w.HWND, ctypes.c_int, ctypes.c_ssize_t]
        u.ShowWindow.argtypes = [w.HWND, ctypes.c_int]
        u.SetWindowPos.argtypes = [w.HWND, w.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, w.UINT]
        PROC = ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)

        def cada(h, _):
            if h not in self.vistas and u.IsWindowVisible(w.HWND(h)):
                nome, pid = ctypes.create_unicode_buffer(64), w.DWORD()
                u.GetClassNameW(w.HWND(h), nome, 64)
                u.GetWindowThreadProcessId(w.HWND(h), ctypes.byref(pid))
                if nome.value == "Chrome_WidgetWin_1" and self.nosso(pid.value):
                    achadas.append(h)
                self.vistas.add(h)
            return True
        u.EnumWindows(PROC(cada), 0)
        for h in achadas:
            r = w.RECT()
            u.GetWindowRect(w.HWND(h), ctypes.byref(r))
            if r.left > -10000:
                u.SetWindowPos(h, None, -32000, -32000, 0, 0, 0x0001 | 0x0004 | 0x0010)   # sem mudar tamanho, ordem nem foco
            estilo = u.GetWindowLongPtrW(h, -20)
            u.ShowWindow(h, 0)                                        # a barra só esquece o botão quando a janela some e volta
            u.SetWindowLongPtrW(h, -20, (estilo | 0x80) & ~0x40000)   # janela de ferramenta: sem botão na barra e fora do Alt+Tab
            u.ShowWindow(h, 8)                                        # volta sem pegar o foco


ESPERA_PERFIL = 4      # segundos até tentar de novo a mesma pasta, que pode estar sendo solta agora
RX_NAO_INSTALADO = re.compile(r"is not found at|Executable doesn't exist|is not supported on", re.I)


class NaoAbriu(RuntimeError):
    pass


def _anotar(canal, onde, erro):
    """O motivo verdadeiro vai para o registro: o nome do erro sozinho não diz nada."""
    linhas = [l.strip(" -") for l in str(erro).splitlines()]
    uteis = [l for l in linhas if l and not l.startswith(("<launching>", "Call log", "Browser logs", "[pid", "====", "╔", "║", "╚"))] + [l for l in linhas if re.search(r"exitCode|existing browser|ERROR", l)]
    texto = " | ".join(dict.fromkeys(uteis))[:500]
    try:
        import robo_pauta as rp
        rp.log(f"[NAVEGADOR] {canal} não abriu ({onde}): {texto}")
    except Exception:   # sem registro, a pesquisa segue do mesmo jeito
        pass


def _nao_abriu(erros):
    if erros and all(RX_NAO_INSTALADO.search(str(e)) for e in erros):
        return NaoAbriu("não achei nenhum navegador neste computador. Instale o ONO de novo")
    return NaoAbriu("o navegador do ONO não abriu. Encerre o ONO em Configurações, abra de novo e repita o pedido")


def _lancar(tentar, canais=("chromium", "chrome", "msedge")):
    erros = []
    for canal in canais:
        try:
            return tentar(canal)
        except Exception as e:
            erros.append(e)
            if not RX_NAO_INSTALADO.search(str(e)):
                _anotar(canal, "sem perfil", e)
    raise _nao_abriu(erros)


def abrir(pw, perfil, **extra):
    """Abre o navegador sem janela, com perfil próprio, que guarda a sessão entre uma consulta e outra."""
    return _abrir(pw, perfil, True, ("chromium", "chrome", "msedge"), [], extra)


def abrir_tribunal(pw, perfil, **extra):
    """O navegador das pesquisas: o do ONO, com janela, longe da vista."""
    janela = com_janela()
    recolher = _recolher()
    ctx, page = _abrir(pw, perfil, not janela, PROPRIO, LONGE if janela else [], extra)
    if recolher:
        ctx.on("close", lambda *_: recolher.fim.set())
    return ctx, page


def _recolher():
    if os.name != "nt":
        return None
    r = Recolher()
    r.start()
    return r


def _abrir_perfil(tentar, perfil, canais):
    """Uma pasta de perfil só serve a um navegador por vez: com outro usando, o que abre agora fecha na hora (TargetClosedError).
    Então: tenta, espera um pouco, tenta de novo e, se a pasta continuar presa, usa a pasta reserva, que só custa um login a mais.
    Outro navegador nunca abre a pasta principal de um que está instalado: as versões não combinam."""
    erros, plano = [], [(perfil, 0), (perfil, ESPERA_PERFIL), (perfil + "-reserva", 0)]
    for canal in canais:
        for pasta, espera in plano:
            time.sleep(espera)
            try:
                return tentar(canal, pasta)
            except Exception as e:
                erros.append(e)
                if RX_NAO_INSTALADO.search(str(e)):
                    break
                _anotar(canal, os.path.basename(pasta), e)
        else:
            plano = [(perfil + "-reserva", 0)]
    raise _nao_abriu(erros)


def _abrir(pw, perfil, sem_janela, canais, args, extra):
    kw = dict(headless=sem_janela, viewport=TAMANHO, locale="pt-BR", args=["--mute-audio", *args], **extra)
    ctx = _abrir_perfil(lambda canal, pasta: pw.chromium.launch_persistent_context(str(pasta), channel=canal, **kw), str(perfil), canais)
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    Espelho(ctx, page)
    return ctx, page


def abrir_impressor(pw):
    """Navegador separado, sem sessão, que só transforma documento em PDF."""
    return _lancar(lambda canal: pw.chromium.launch(channel=canal, headless=True))


def abrir_para_conferir(pw):
    """Sem sessão, só para olhar a página de entrada: o mesmo navegador das pesquisas, porque é ele que o tribunal vai receber."""
    janela, recolher = com_janela(), _recolher()
    nav = _lancar(lambda canal: pw.chromium.launch(channel=canal, headless=not janela, args=["--mute-audio", *(LONGE if janela else [])]), PROPRIO)
    if recolher:
        nav.on("disconnected", lambda *_: recolher.fim.set())
    return nav


class Espelho:
    """Manda para o ONO a imagem da página e traz de volta o clique e o teclado da pessoa.

    Roda no mesmo laço de eventos do Playwright: a página nunca é mexida por duas linhas de execução ao mesmo tempo,
    e nenhuma porta de controle do navegador fica aberta no computador.
    Usa a parte interna do Playwright, cuja versão é fixa no requirements.txt: ao trocar a versão, rodar testes/test_navegador.py."""

    def __init__(self, ctx, page):
        self.ctx, self.laco = ctx._impl_obj, ctx._loop
        self.principal = self.atual = page._impl_obj
        self.cdp, self.vendo, self.canal = None, False, None
        self.fila, self.troca = asyncio.Queue(), asyncio.Lock()
        endereco, chave = os.environ.get("ONO_TELA", ""), os.environ.get("ONO_TELA_CHAVE", "")
        if endereco and chave:
            try:
                self.canal = Client(("127.0.0.1", int(endereco)), authkey=bytes.fromhex(chave))
            except (OSError, ValueError, EOFError):
                self.canal = None
        self.fechado = threading.Event()
        self.ctx.on("page", self._nova)
        self.ctx.on("close", lambda *_: self.fechado.set())
        self._vigiar(self.principal)
        if self.canal:
            self.laco.create_task(self._atender())
            threading.Thread(target=self._ouvir, daemon=True).start()

    # ------------------------------------------------------------ páginas
    def _vigiar(self, pagina):
        pagina.on("close", lambda *_: self.laco.create_task(self._fechou(pagina)))

    def _nova(self, pagina):
        self._vigiar(pagina)
        self.laco.create_task(self._arrumar(pagina, [p for p in self.ctx.pages if p not in (self.principal, pagina)]))
        self.laco.create_task(self._mostrar(pagina))

    async def _arrumar(self, pagina, outras):
        """Fecha as abas esquecidas, menos a que abriu esta: no 2º grau do TJPE o PDF sai em outra aba, e os autos precisam continuar abertos."""
        mae = await self._quieto(pagina.opener()) if outras else None
        for p in outras:
            if p is not mae:
                await self._quieto(p.close(None, None))

    async def _fechou(self, pagina):
        vivas = [p for p in self.ctx.pages if p is not pagina and not p.is_closed()]
        if pagina is self.principal and vivas:
            self.principal = vivas[0]
        if pagina is self.atual and vivas:
            await self._mostrar(vivas[-1])

    @staticmethod
    async def _quieto(tarefa):
        try:
            return await tarefa
        except Exception:   # a página pode fechar no meio
            return None

    # ------------------------------------------------------------ imagem
    async def _mostrar(self, pagina):
        async with self.troca:
            self.atual = pagina
            if self.cdp:
                await self._quieto(self.cdp.detach())
                self.cdp = None
            if not self.vendo or pagina.is_closed():
                return
            try:
                cdp = await self.ctx.new_cdp_session(pagina)
                cdp.on("Page.screencastFrame", lambda q: self.laco.create_task(self._quadro(cdp, q)))
                await cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 70, "maxWidth": TAMANHO["width"], "maxHeight": TAMANHO["height"]}, None)
                self.cdp = cdp
            except Exception:
                self.cdp = None

    async def _quadro(self, cdp, q):
        import base64
        from urllib.parse import urlparse
        if self.vendo and cdp is self.cdp:
            site = (urlparse(self.atual.url).hostname or "").encode("ascii", "ignore")[:200]
            try:
                self.canal.send_bytes(site + b"\n" + base64.b64decode(q["data"]))
            except (OSError, ValueError):
                self.vendo = False
        await self._quieto(cdp.send("Page.screencastFrameAck", {"sessionId": q["sessionId"]}, None))

    # ------------------------------------------------------------ clique e teclado
    def _ouvir(self):
        try:
            while not self.fechado.is_set():
                if self.canal.poll(0.3):
                    self.laco.call_soon_threadsafe(self.fila.put_nowait, json.loads(self.canal.recv_bytes(100_000)))
        except (OSError, EOFError, ValueError, RuntimeError):
            pass
        self.vendo = False
        self.canal.close()   # libera a vez para o próximo navegador desta mesma execução

    async def _atender(self):
        while True:
            d = await self.fila.get()
            try:
                await self._fazer(d)
            except Exception:   # página trocando: a pessoa clica de novo
                pass

    async def _fazer(self, d):
        p, tipo = self.atual, d.get("tipo")
        if tipo == "ver":
            if bool(d.get("sim")) != self.vendo:
                self.vendo = bool(d.get("sim"))
                await self._mostrar(p)
            return
        x, y = (float(d.get(k) or 0) * TAMANHO[t] for k, t in (("x", "width"), ("y", "height")))
        if tipo == "clique":
            await p.mouse.click(x, y, None, "left", 1)
        elif tipo == "rolar":
            await p.mouse.move(x, y, None)
            await p.mouse.wheel(0, float(d.get("dy") or 0))
        elif tipo == "texto":
            await p.keyboard.type(str(d.get("texto") or "")[:2000], None)
        elif tipo == "tecla":
            await p.keyboard.press(str(d.get("tecla") or ""), None)
