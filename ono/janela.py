"""A janela própria do ONO, como a da Liz: o programa desenha a tela sozinho, sem abrir o Edge nem o Chrome.

O pywebview põe as telas de interface\\ numa janela comum do Windows, com o componente WebView2, que já vem no Windows 10 e 11.
Ele exige a linha principal do programa: painel.principal() a entrega aqui e deixa a fila e o servidor em outras linhas.
Fechar a janela só a esconde, porque o ONO continua trabalhando. Quem encerra é sair()."""
from __future__ import annotations

import os
import subprocess
import threading
from pathlib import Path

from . import caminhos as K

TAMANHO, MINIMO = (1040, 820), (620, 560)
VAZIA = "about:blank"
ESPERA_ABRIR = 45      # segundos até desistir da janela própria
ICONES = {t: f"icone-{t}.ico" for t in ("jg-escuro", "jg-claro", "editorial-escuro", "editorial-claro")}   # os outros temas usam icone.ico
GUARDADO = "janela.json"


def disponivel() -> bool:
    """O Windows deste computador tem o que a janela precisa? Sem o WebView2, o pywebview usaria o Internet Explorer: melhor não."""
    try:
        import webview   # noqa: F401
        if os.name == "nt":
            from webview.platforms import winforms
            return bool(winforms.is_chromium)
        return True
    except Exception as e:   # noqa: BLE001 - falta de biblioteca ou de .NET
        K.anotar(f"janela: não dá para abrir a própria ({type(e).__name__}: {e})")
        return False


def _ini() -> dict:
    d = K.ler_json(K.BASE / GUARDADO)
    return d if isinstance(d, dict) else {}


def tamanho() -> tuple[int, int]:
    d = _ini()
    try:
        return max(MINIMO[0], min(6000, int(d["largura"]))), max(MINIMO[1], min(4000, int(d["altura"])))
    except (KeyError, TypeError, ValueError):
        return TAMANHO


class Janela:
    def __init__(self, url: str):
        self.url, self.web = url, None
        self.pedida, self.saindo = threading.Event(), threading.Event()
        self.trava = threading.RLock()
        self.visivel = self.cheia = False
        self.reserva: subprocess.Popen | None = None     # a janela de reserva, quando a própria não abre
        self.sem_propria = False
        self.tema, self.icones = "", []

    # ------------------------------------------------------------ o que o programa pede, de qualquer linha
    def aberta(self) -> bool:
        return self.visivel or bool(self.reserva and self.reserva.poll() is None)

    def mostrar(self) -> None:
        with self.trava:
            if self.sem_propria:
                return self._abrir_reserva()
            self.pedida.set()
            if self.web is None:   # rodar() vai criar
                return
            if not self.visivel:
                self.visivel = True
                self.web.load_url(self.url)   # começa de novo, como quando se abre um programa
                self.web.show()
        self._para_a_frente()

    def sair(self) -> None:
        self.saindo.set()
        self.pedida.set()
        if self.web is not None:
            try:
                self.web.destroy()
            except Exception as e:   # noqa: BLE001 - já fechada
                K.anotar(f"janela: ao fechar: {type(e).__name__}")

    def escolher_pasta(self) -> str | None:
        """None: não há janela própria para perguntar."""
        if self.web is None or not self.visivel:
            return None
        import webview
        r = self.web.create_file_dialog(webview.FileDialog.FOLDER)
        return str(Path(r[0] if isinstance(r, (list, tuple)) else r)) if r else ""

    # ------------------------------------------------------------ na linha principal
    def rodar(self) -> None:
        """Espera alguém pedir a janela, abre e só volta quando o programa termina."""
        self.pedida.wait()
        if self.saindo.is_set():
            return
        if disponivel():
            try:
                return self._propria()   # só volta com o programa no fim ou o Windows desligando
            except Exception as e:   # noqa: BLE001
                K.anotar(f"janela: a própria falhou ({type(e).__name__}: {e})")
        if not self.saindo.is_set():
            self._desistir()
        self.saindo.wait()

    def _propria(self) -> None:
        import webview
        webview.settings["ALLOW_DOWNLOADS"] = False
        webview.settings["ALLOW_FILE_URLS"] = False
        l, a = tamanho()
        with self.trava:
            w = webview.create_window("ONO", self.url, width=l, height=a, min_size=MINIMO, maximized=bool(_ini().get("cheia")),
                                      background_color="#060606", text_select=True, zoomable=True)
            w.events.closing += self._fechando
            w.events.shown += self._apareceu
            w.events.maximized += lambda: self._estado(True)
            w.events.restored += lambda: self._estado(False)
            self.web, self.visivel = w, True
        threading.Thread(target=self._vigiar_abertura, args=(w,), daemon=True).start()
        try:
            webview.start(private_mode=False, storage_path=str(K.BASE / "janela-propria"), gui="edgechromium" if os.name == "nt" else None,
                          icon=str(K.INTERFACE / "icone.ico"), localization={"windows.fileFilter.allFiles": "Todos os arquivos"})
        finally:
            with self.trava:
                self.web, self.visivel = None, False

    def _estado(self, cheia: bool) -> None:
        self.cheia = cheia

    def _fechando(self):
        """Clique no X. False segura a janela viva: ela some, e o ONO segue trabalhando."""
        if self.saindo.is_set():
            return None
        try:
            w = self.web
            K.gravar_json(K.BASE / GUARDADO, {**_ini(), "cheia": self.cheia, **({} if self.cheia else {"largura": w.width, "altura": w.height})})
        except Exception as e:   # noqa: BLE001 - perder o tamanho não impede de fechar
            K.anotar(f"janela: o tamanho não foi guardado ({type(e).__name__})")
        threading.Thread(target=self._esconder, daemon=True).start()   # daqui não se mexe na janela: o Windows ainda está no meio do clique
        return False

    def _esconder(self) -> None:
        with self.trava:
            if self.web is None or self.saindo.is_set():
                return
            self.web.hide()
            self.web.load_url(VAZIA)    # escondida, não gasta memória nem pergunta nada ao programa
            self.visivel = False

    def _vigiar_abertura(self, w) -> None:
        if not w.events.loaded.wait(ESPERA_ABRIR) and not self.saindo.is_set():
            K.anotar("janela: abriu, mas a tela não carregou")
            self._desistir()
            try:
                w.hide()
            except Exception:   # noqa: BLE001
                pass

    # ------------------------------------------------------------ só no Windows
    def _apareceu(self) -> None:
        if os.name != "nt":
            return
        try:
            from System import Action
            form = self.web.native
            form.BeginInvoke(Action(lambda: self._ajustar(form)))
        except Exception as e:   # noqa: BLE001 - são acabamentos: a janela funciona sem eles
            K.anotar(f"janela: ajuste: {type(e).__name__}: {e}")
        self.vestir(self.tema, "")

    def _ajustar(self, form) -> None:
        try:
            import System.Windows.Forms as F

            def desligando(_, args):   # o Windows está desligando: esconder a janela aqui seguraria o desligamento
                if args.CloseReason == F.CloseReason.WindowsShutDown:
                    args.Cancel = False
            form.FormClosing += desligando
            ctl = form.webview

            def pronto(*_):
                ctl.CoreWebView2.Settings.AreDefaultContextMenusEnabled = True   # copiar e colar com o botão direito, só onde há texto
                ctl.CoreWebView2.ContextMenuRequested += menu

            def menu(_, args):
                alvo = args.ContextMenuTarget
                if not (alvo.IsEditable or alvo.HasSelection):
                    args.Handled = True
            if ctl.CoreWebView2 is not None:
                pronto()
            else:
                ctl.CoreWebView2InitializationCompleted += lambda s, a: pronto() if a.IsSuccess else None
        except Exception as e:   # noqa: BLE001 - nada pode subir para o .NET
            K.anotar(f"janela: ajuste: {type(e).__name__}: {e}")

    def _hwnd(self) -> int:
        try:
            return int(self.web.native.Handle.ToInt64())
        except Exception:   # noqa: BLE001
            return 0

    def _para_a_frente(self) -> None:
        h = self._hwnd() if os.name == "nt" else 0
        if h:
            u = _user32()
            if u.IsIconic(h):
                u.ShowWindow(h, 9)
            u.SetForegroundWindow(h)

    def vestir(self, tema: str, fundo: str) -> None:
        """O ícone do tema na barra de título e na de tarefas, e a barra de título na cor da tela."""
        self.tema = tema
        h = self._hwnd() if os.name == "nt" and self.web is not None else 0
        if not h:
            return
        u, arq = _user32(), str(K.INTERFACE / ICONES.get(tema, "icone.ico"))
        dpi = u.GetDpiForWindow(h) or 96
        novos = []
        for qual, medida in ((0, 49), (1, 11)):   # pequeno: barra de título. grande: barra de tarefas. Cada um sai do arquivo já no tamanho da tela
            lado = u.GetSystemMetricsForDpi(medida, dpi)
            ico = u.LoadImageW(None, arq, 1, lado, lado, 0x10)
            if ico:
                u.SendMessageW(h, 0x80, qual, ico)
                novos.append(ico)
        if len(novos) == 2:
            for i in self.icones:
                u.DestroyIcon(i)
            self.icones = novos
        cor = _cor(fundo)
        if cor:
            r, g, b = cor
            escuro = r * 299 + g * 587 + b * 114 < 128000
            for atributo, valor in ((20, int(escuro)), (35, r | g << 8 | b << 16), (36, 0xFFFFFF if escuro else 0)):   # 35 e 36 só existem no Windows 11
                _dwm(h, atributo, valor)

    # ------------------------------------------------------------ reserva: a mesma tela no Chromium que vem com o ONO
    def _desistir(self) -> None:
        with self.trava:
            self.sem_propria, self.visivel = True, False
            if self.pedida.is_set():
                self._abrir_reserva()

    def _abrir_reserva(self) -> None:
        if self.reserva and self.reserva.poll() is None:
            return
        exe = chromium()
        if not exe:
            K.anotar("janela: sem janela própria e sem o navegador do ONO")
            avisar("Não consegui abrir a janela do ONO. Abra o instalador do ONO de novo, com a internet ligada.")
            return
        self.reserva = subprocess.Popen([str(exe), f"--app={self.url}", f"--user-data-dir={K.BASE / 'janela-reserva'}", "--window-size=%d,%d" % TAMANHO,
                                         "--no-first-run", "--no-default-browser-check", "--disable-extensions", "--disable-background-mode"],
                                        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def chromium() -> Path | None:
    """O Chromium que o instalador baixou, só do ONO."""
    return next(iter(sorted(K.NAVEGADOR.glob("chromium-*/chrome-*/chrome.exe" if os.name == "nt" else "chromium-*/chrome-*/chrome"), reverse=True)), None)


def avisar(texto: str) -> None:
    if os.name == "nt":
        import ctypes
        ctypes.windll.user32.MessageBoxW(0, texto, "ONO", 0x30)


def _cor(t: str) -> tuple[int, int, int] | None:
    import re
    m = re.fullmatch(r"#([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})", t or "", re.I)
    return tuple(int(x, 16) for x in m.groups()) if m else None


def _user32():
    import ctypes
    from ctypes import wintypes as w
    u = ctypes.WinDLL("user32")
    u.LoadImageW.restype, u.LoadImageW.argtypes = w.HANDLE, [w.HINSTANCE, w.LPCWSTR, w.UINT, ctypes.c_int, ctypes.c_int, w.UINT]
    u.SendMessageW.restype, u.SendMessageW.argtypes = ctypes.c_ssize_t, [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
    u.DestroyIcon.argtypes = [w.HANDLE]
    for f in (u.IsIconic, u.SetForegroundWindow, u.GetDpiForWindow):
        f.argtypes = [w.HWND]
    u.ShowWindow.argtypes = [w.HWND, ctypes.c_int]
    return u


def _dwm(h: int, atributo: int, valor: int) -> None:
    import ctypes
    from ctypes import wintypes as w
    v = ctypes.c_int(valor)
    ctypes.WinDLL("dwmapi").DwmSetWindowAttribute(w.HWND(h), w.DWORD(atributo), ctypes.byref(v), w.DWORD(4))
