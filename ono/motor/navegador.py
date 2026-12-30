# -*- coding: utf-8 -*-
"""
O navegador do ONO.

- Nos tribunais, o mesmo do Robô PJe: o Edge do computador (ou o que estiver em config.ini), com janela e perfil próprio. Vários TRTs recusam
  navegador sem janela com erro 403 (22/12/2026). A janela fica fora da área visível, para não atrapalhar quem trabalha; a página aparece
  dentro do ONO (Espelho). A identificação é a do próprio navegador: nada é trocado nem disfarçado.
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


def dos_tribunais(preferido=""):
    """A mesma escolha do Robô PJe: o navegador do config.ini, senão o Edge. O Chromium do ONO é o último recurso."""
    return list(dict.fromkeys([c for c in (preferido,) if c in ("msedge", "chrome")] + ["msedge", "chrome", "chromium"]))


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


def abrir_tribunal(pw, perfil, preferido="", **extra):
    """O navegador das pesquisas, aberto como o Robô PJe abre."""
    janela = com_janela()
    return _abrir(pw, perfil, not janela, dos_tribunais(preferido), LONGE if janela else [], extra)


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


def abrir_para_conferir(pw, preferido=""):
    """Sem sessão, só para olhar a página de entrada: o mesmo navegador das pesquisas, porque é ele que o tribunal vai receber."""
    janela = com_janela()
    return _lancar(lambda canal: pw.chromium.launch(channel=canal, headless=not janela, args=["--mute-audio", *(LONGE if janela else [])]), dos_tribunais(preferido))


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
