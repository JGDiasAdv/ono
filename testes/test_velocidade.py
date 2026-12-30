"""O motor pede os documentos em lotes, pela mesma sessão, sem trocar a ordem nem perder o que falhou. Site de mentira, neste computador."""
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


def test_erro_passageiro_do_tribunal_nao_derruba_a_consulta():
    import baixar_processo as bp

    class Pagina:
        def __init__(self, *r): self.r, self.esperas = list(r), []
        def evaluate(self, js, rota):
            x = self.r.pop(0)
            if isinstance(x, Exception): raise x
            return {"status": x, "json": [{"id": 1}] if x == 200 else None}
        def wait_for_timeout(self, ms): self.esperas.append(ms)
        def is_closed(self): return False
    p = Pagina(503, RuntimeError("contexto trocado"), 429, 200); assert bp.ler_api(p, "/x")["status"] == 200 and p.esperas == [1500, 5000, 15000]
    p = Pagina(403, 200); assert bp.ler_api(p, "/x")["status"] == 403 and not p.esperas   # permissão não se repete
    p = Pagina(500, 500, 500, 500); assert bp.ler_api(p, "/x")["status"] == 500


def test_nova_tentativa_so_quando_nao_e_login(monkeypatch):
    from test_ono import pedidos, N1
    import pytest
    monkeypatch.setattr(pedidos, "NOVA_TENTATIVA", .1)
    from ono.motor_exec import Motores; f = pedidos.Fila(Motores()); f.pedidos = {"a": {"etapa": "baixar"}}; vezes = []; motivo = ["Não consegui consultar. HTTP 503"]
    def pesquisar(*a):
        vezes.append(1)
        if len(vezes) == 1: raise pedidos.Falha(motivo[0], "repetir")
        return {"situacao": "ok"}
    f.pesquisar = pesquisar; e = {"tipo": "autos", "dias": 1}
    assert f._insistir("a", N1, e, None, lambda t: None)["situacao"] == "ok" and len(vezes) == 2
    for motivo[0] in ("RuntimeError: não consegui fazer login no PJe deste TRT", "não entrei no 2º grau"):
        vezes.clear()
        with pytest.raises(pedidos.Falha): f._insistir("a", N1, e, None, lambda t: None)
        assert len(vezes) == 1
