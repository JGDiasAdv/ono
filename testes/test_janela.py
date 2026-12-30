"""A janela própria (1.19.0): o ONO não abre no Edge nem no Chrome. Aqui a janela do Windows é de mentira; a de verdade só se prova no Windows."""
import json, re, sys, threading, time, types, urllib.error, urllib.request
import pytest
from PIL import Image, ImageChops
from test_ono import C, K, painel
from ono import janela as J


class Evento:
    def __init__(self): self.f, self.e = [], threading.Event()
    def __iadd__(self, f): self.f.append(f); return self
    def dar(self): self.e.set(); return [f() for f in self.f]
    def wait(self, s): return self.e.wait(s)


@pytest.fixture
def web(monkeypatch):
    """Um pywebview de mentira: a janela fica aberta até destroy(), como a de verdade."""
    m = types.ModuleType("webview"); m.feito, m.settings, m.FileDialog, m.fim = [], {}, types.SimpleNamespace(FOLDER=20), threading.Event()

    class W:
        width, height, native = 900, 700, None
        def __init__(s): s.events = types.SimpleNamespace(**{k: Evento() for k in ("closing", "shown", "loaded", "maximized", "restored")})
        def load_url(s, u): m.feito.append(u)
        def show(s): m.feito.append("mostra")
        def hide(s): m.feito.append("esconde")
        def destroy(s): m.fim.set()
        def create_file_dialog(s, t): return ("/x/Pasta",)

    def criar(titulo, url, **k): m.w, m.k = W(), {**k, "titulo": titulo, "url": url}; return m.w
    def comecar(**k): m.inicio = k; m.w.events.loaded.dar(); m.fim.wait(20)
    m.create_window, m.start = criar, comecar
    monkeypatch.setitem(sys.modules, "webview", m); (K.BASE / J.GUARDADO).unlink(missing_ok=True); return m


def ate(f, s=10):
    fim = time.time() + s
    while time.time() < fim:
        if f(): return True
        time.sleep(.02)
    return False


def test_fechar_esconde_e_o_atalho_mostra_de_novo(web):
    j = J.Janela("http://127.0.0.1:1/"); t = threading.Thread(target=j.rodar); t.start()
    time.sleep(.1); assert not hasattr(web, "w") and not j.aberta()                    # a Liz abriu sem janela: nada aparece
    j.mostrar(); assert ate(lambda: hasattr(web, "inicio")) and j.aberta()
    assert web.k["titulo"] == "ONO" and (web.k["width"], web.k["height"]) == J.TAMANHO and web.inicio["icon"].endswith("icone.ico") and web.inicio["private_mode"] is False
    assert web.w.events.closing.dar() == [False]                                        # o X não encerra
    assert ate(lambda: not j.aberta()) and web.feito == ["esconde", J.VAZIA]            # escondida, a tela para de perguntar
    assert J.tamanho() == (900, 700)                                                    # lembra o tamanho
    j.mostrar(); assert web.feito[2:] == ["http://127.0.0.1:1/", "mostra"] and j.aberta()
    j.mostrar(); assert len(web.feito) == 4                                             # já à vista: nada recomeça
    assert j.escolher_pasta().endswith("Pasta")
    j.sair(); t.join(5); assert not t.is_alive() and web.w.events.closing.dar() == [None] and not j.aberta()


def test_sem_janela_propria_usa_o_navegador_do_ono_e_nunca_o_da_pessoa(monkeypatch, tmp_path):
    monkeypatch.setattr(J, "disponivel", lambda: False); monkeypatch.setattr(K, "NAVEGADOR", tmp_path); aberto, dito = [], []
    monkeypatch.setattr(J.subprocess, "Popen", lambda c, **k: aberto.append(c) or types.SimpleNamespace(poll=lambda: None)); monkeypatch.setattr(J, "avisar", dito.append)
    j = J.Janela("http://127.0.0.1:1/"); threading.Thread(target=j.rodar, daemon=True).start(); j.mostrar()
    assert ate(lambda: dito) and "instalador do ONO" in dito[0] and not aberto
    exe = tmp_path / "chromium-1/chrome-linux/chrome"; exe.parent.mkdir(parents=True); exe.touch()
    j.mostrar(); assert aberto[0][0] == str(exe) and j.aberta(); j.mostrar(); assert len(aberto) == 1; j.sair()
    for f in ("painel.py", "janela.py"):
        assert not re.search(r"msedge|Google.Chrome", (K.PROGRAMA / f).read_text(encoding="utf-8")), f


def test_so_o_proprio_ono_pede_a_janela():
    """Uma página da internet pode mandar um POST simples para este endereço, mas não com o cabeçalho."""
    p = painel.Painel(); vezes = []; p.tela = types.SimpleNamespace(mostrar=lambda: vezes.append(1), aberta=lambda: True, vestir=lambda t, f: vezes.append((t, f)))
    s = p.servidor(0); threading.Thread(target=s.serve_forever, daemon=True).start(); n = s.server_address[1]
    with pytest.raises(urllib.error.HTTPError) as e: urllib.request.urlopen(f"http://127.0.0.1:{n}/api/mostrar", b"{}")
    assert e.value.code == 409 and not vezes
    assert painel._pedir_janela(n) and vezes == [1]
    assert json.load(urllib.request.urlopen(f"http://127.0.0.1:{n}/api/vivo"))["janela"] is True
    p.acao("vestir", {"tema": "jg-escuro", "fundo": "#121b2b"}); assert vezes[-1] == ("jg-escuro", "#121b2b")
    p.batida = 0; C.salvar({"segundo_plano": False})
    try: assert p.continua(False); p.tela.aberta = lambda: False; assert not p.continua(False)   # janela minimizada não é janela fechada
    finally: C.salvar({"segundo_plano": True}); s.shutdown()


def test_icones_nitidos_em_todos_os_tamanhos():
    for nome in ("icone.ico", *J.ICONES.values()):
        i = Image.open(K.INTERFACE / nome); assert {16, 20, 24, 30, 32, 40, 48, 64, 256} <= {x for x, _ in i.info["sizes"]}, nome
        for s in (16, 20, 24, 32, 40, 48):   # mesma folga dos dois lados e em cima e embaixo: bonito é conta
            d = i.ico.getimage((s, s)).convert("RGBA"); a = Image.new("RGB", (s, s), "#777"); a.paste(d, (0, 0), d); assert all(max(c[1] for c in ImageChops.difference(a, a.transpose(v)).getextrema()) <= 16 for v in (Image.Transpose.FLIP_LEFT_RIGHT, Image.Transpose.FLIP_TOP_BOTTOM)), (nome, s)


def test_so_o_desligamento_do_windows_fecha_de_vez():
    """No PC, em 30/12/2026, um pedido de fechar vindo de outro programa chegava como TaskManagerClosing e encerrava o ONO no meio do trabalho."""
    c = (K.PROGRAMA / "janela.py").read_text(encoding="utf-8"); assert re.findall(r"CloseReason\.(\w+)", c) == ["WindowsShutDown"]


def test_cor_da_barra():
    assert J._cor("#121b2b") == (18, 27, 43) and J._cor("") is None and J._cor("rgb(1,2,3)") is None


def test_o_programa_do_windows_vai_no_pacote():
    exe = (K.PROGRAMA.parent / "ONO.exe").read_bytes(); from ono import __version__
    assert exe[:2] == b"MZ" and "Py_Main".encode() in exe and __version__.encode("utf-16-le") in exe   # montar.sh de novo a cada versão
