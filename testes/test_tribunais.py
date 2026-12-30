"""Tribunal em manutenção ou fora do ar: reconhecer, esperar e retomar. Tudo simulado neste computador."""
import http.server, json, threading, time
import pytest
from test_ono import C, CPF, K, N1, N2, T, cnj, esperar, p, limpo, resp   # noqa: F401
import ver_tribunais as V


@pytest.mark.parametrize("status,pagina,certo", [
    (200, "<title>PJe</title><body><pje-root></pje-root>", "ok"),
    (200, "<body>Aviso: o PJe ficará em manutenção no sábado.<input type='password'>", "ok"),      # aviso de manutenção futura na tela de entrada
    (200, "<h1>Sistema em manutenção</h1><p>Previsão de retorno: 23/12, às 8h.</p>", "manutencao"),
    (503, "<p>O PJe está temporariamente indisponível.</p>", "fora"),
    (503, "<h1>Service Unavailable</h1>", "fora"), (502, "", "fora"), (404, "", "fora"),
    (403, "<h1>Forbidden</h1>", "recusa"), (429, "", "recusa")])
def test_ler_a_pagina(status, pagina, certo):
    assert V.ler(status, "https://x/", pagina)[0] == certo


def test_o_que_o_site_diz_aparece():
    assert "Previsão de retorno" in V.ler(200, "https://x/", "<h1>Sistema em manutenção</h1><p>Previsão de retorno: 23/12.</p>")[1]


@pytest.fixture
def site():
    est = {}

    class S(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a): pass

        def do_GET(self):
            c, t = est.get(self.path, (200, "<input type=password>")); self.send_response(c); self.send_header("Content-Type", "text/html; charset=utf-8"); self.end_headers(); self.wfile.write(t.encode())
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), S); threading.Thread(target=s.serve_forever, daemon=True).start()
    yield est, f"http://127.0.0.1:{s.server_address[1]}"
    s.shutdown()


def test_consulta_simples_e_navegador_de_verdade(site):
    import importlib.util
    est, u = site; est.update({"/m": (503, "Sistema em manutenção"), "/x": (404, ""), "/r": (403, "não")})
    m = importlib.util.spec_from_file_location("t2", K.PROGRAMA / "tribunais.py", submodule_search_locations=None); m = importlib.util.module_from_spec(m); m.__package__ = "ono"; m.__loader__.exec_module(m)
    assert m.olhar([u + "/ok"])[0] == "ok" and m.olhar([u + "/m"])[0] == "manutencao" and m.olhar([u + "/x", u + "/ok"])[0] == "ok"
    assert m.olhar(["http://127.0.0.1:9/"]) == ("fora", "o site não respondeu", False)
    r = m.pelo_navegador({"a": [u + "/ok"], "b": [u + "/m"], "c": ["http://127.0.0.1:9/"], "d": [u + "/r"]})
    assert {k: v[0] for k, v in r.items()} == {"a": "ok", "b": "manutencao", "c": "fora", "d": "recusa"}


@pytest.fixture
def rede(p, monkeypatch):
    """Cada endereço responde o que o teste mandar; o relógio da conferência começa zerado."""
    d = {}
    def olhar(es): return next((v for k, v in d.items() if k in es[0]), ("ok", "", True))
    monkeypatch.setattr(T, "olhar", olhar); monkeypatch.setattr(T, "pelo_navegador", lambda q: {}); monkeypatch.setattr(T.time, "sleep", lambda s, d=time.sleep: d(min(s, .05)))
    p.tribunais.hora.clear(); p.tribunais.estado.clear(); yield d
    d.clear(); p.tribunais.hora.clear(); p.tribunais.estado.clear(); p.tribunais.sem_internet = False


FORA6 = ("manutencao", "Sistema em manutenção até 8h", True)


def ate(f, s=60):
    fim = time.time() + s
    while time.time() < fim:
        if f(): return True
        time.sleep(.05)
    return False


def test_pedido_espera_e_e_retomado(p, rede):
    rede["trt6"] = FORA6; i = p.fila.criar(N1, "q", "skill")["id"]
    assert ate(lambda: p.fila.pedidos[i].get("espera")); e = p.fila.pedidos[i]
    assert e["etapa"] == "baixar" and "TRT-6 em manutenção" in e["espera"]["texto"] and not p.fila.ocupada()
    assert not (K.DADOS_MOTOR.parent.parent / "chamadas-motor").exists() and p.motores.em_uso == {}
    p.tribunais._seguro(["TRT6"]); time.sleep(.3); assert p.fila.pedidos[i]["espera"]           # continua parado: ninguém procura
    rede.clear(); p.tribunais._seguro(["TRT6"]); assert esperar(p, i, ("pronto", "falhou"))["etapa"] == "pronto"


def test_tentar_mesmo_assim_e_cancelar(p, rede):
    rede["trt6"] = FORA6; i, k = (p.fila.criar(N1, "q", "skill", f"mesmo-{n}")["id"] for n in "ab")
    assert ate(lambda: p.fila.pedidos[i].get("espera") and p.fila.pedidos[k].get("espera"))
    p.acao("cancelar", {"id": k}); assert p.fila.pedidos[k]["etapa"] == "cancelado" and not p.fila.pedidos[k]["espera"]
    p.acao("assim-mesmo", {"id": i}); assert esperar(p, i, ("pronto", "falhou"))["etapa"] == "pronto"


def test_varios_processos_so_o_parado_fica_para_depois(p, rede):
    outro = cnj(789, tr=2); rede["trt2"] = ("fora", "erro 503", True)
    i = p.fila.criar(f"{N1} {outro}", "q", "skill")["id"]; e = esperar(p, i, ("pronto", "falhou"))
    assert e["etapa"] == "pronto" and e["processos"] == [N1] and "Ficou para depois" in e["ressalva_busca"]
    n = next(x for x in p.fila.pedidos.values() if x.get("espera")); assert n["processos"] == [outro]
    rede.clear(); p.tribunais._seguro(["TRT2"]); assert esperar(p, n["id"], ("pronto", "falhou"))["etapa"] == "pronto"


def test_login_nacional_parado_segura_todo_pje_e_so_ele(p, rede):
    rede["sso."] = ("fora", "erro 503", True)
    assert p.tribunais.conferir(T.do_processo(N1)) == ["PDPJ"] and not p.tribunais.conferir(T.do_processo(cnj(5, j=8, tr=21)))
    p.tribunais.hora.clear(); rede["sso."] = ("fora", "o site respondeu com o erro 404", True); assert not p.tribunais.conferir(["PDPJ"])


def test_sem_internet_nao_culpa_o_tribunal(p, rede):
    rede["://"] = ("fora", "o site não respondeu", False)
    i = p.fila.criar(N1, "q", "skill")["id"]; assert ate(lambda: p.fila.pedidos[i].get("espera")); e = p.fila.pedidos[i]
    assert "sem internet" in e["espera"]["texto"] and e["espera"]["sites"] == [] and "internet voltar" in e["andamento"] and not p.tribunais.estado
    p.tribunais._avisar(); assert p.fila.pedidos[i]["espera"]                                     # ainda sem internet: ninguém procura
    rede.clear(); p.tribunais._seguro(list(p.tribunais.sites)); assert esperar(p, i, ("pronto", "falhou"))["etapa"] == "pronto"


def test_quem_recusa_nao_segura_a_pesquisa(p, rede):
    rede["trt6"] = ("recusa", "erro 403", True); i = p.fila.criar(N1, "q", "skill")["id"]
    assert esperar(p, i, ("pronto", "falhou"))["etapa"] == "pronto"


def test_caiu_no_meio(p, rede, monkeypatch):
    from ono import pedidos as P
    def cai(self, *a): rede["trt6"] = FORA6; raise P.Falha("O PJe do TRT-6 está fora do ar", "repetir")
    monkeypatch.setattr(P.Fila, "pesquisar", cai); i = p.fila.criar(N1, "q", "skill")["id"]
    assert ate(lambda: p.fila.pedidos[i].get("espera")); p.acao("cancelar", {"id": i})


def test_pauta_deixa_o_parado_para_depois(p, rede, monkeypatch):
    feitas = []
    def rodar(self, script, args, prazo, falar): feitas.append(args); return 0, "=== Pronto: 1 audiências."
    from ono.motor_exec import Motor
    monkeypatch.setattr(Motor, "rodar", rodar); C.salvar({"trts": [2, 6, 9]}); rede["trt6"] = FORA6; rede["trt9"] = ("fora", "", True)
    r = p.rotinas.pedir("pauta", {}); assert ate(lambda: r["estado"] == "pronta"), r
    assert feitas[0] == ["--trts", "2", "--fora-do-ar", "6,9"] and "TRT-6 em manutenção" in r["texto"]
    e = p.rotinas.lista[1]; assert e["estado"] == "espera" and e["guardado"]["args"] == ["--trts", "6,9", "--complemento"] and not p.rotinas.ocupada()
    del rede["trt6"]; p.tribunais._seguro(["TRT6"]); assert ate(lambda: len(feitas) == 2 and e["estado"] == "pronta"), e
    assert feitas[1] == ["--trts", "6", "--complemento", "--fora-do-ar", "9"]
    x = next(x for x in p.rotinas.lista if x["estado"] == "espera"); assert x["guardado"]["args"] == ["--trts", "9", "--complemento"]
    p.acao("rotina-cancelar", {"id": x["id"]}); C.salvar({"trts": list(range(1, 25))})


def test_toda_a_lista_tem_endereco():
    s = T.sites(); assert len([k for k in s if k.startswith("TRT")]) == 24 and all(e.startswith("https://") for x in s.values() for e in x["enderecos"])


def test_fechar_o_ono_fecha_a_conferencia(tmp_path, monkeypatch):
    """No PC, em 30/12/2026, o navegador da conferência ficava vivo cerca de um minuto depois de o ONO fechar."""
    (tmp_path / "ver_tribunais.py").write_text("import time; time.sleep(60)"); monkeypatch.setattr(T.K, "CODIGO_MOTOR", tmp_path); r = []
    t = threading.Thread(target=lambda: r.append(T.pelo_navegador({"a": []}))); t.start()
    fim = time.time() + 5
    while not T.OLHANDO and time.time() < fim: time.sleep(.02)
    T.largar(); t.join(5); assert not t.is_alive() and r == [{}] and not T.OLHANDO
