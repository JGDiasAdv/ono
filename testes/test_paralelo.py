"""Vários navegadores e várias leituras ao mesmo tempo, sem um atrapalhar o outro."""
import json, os, subprocess, sys, threading, time
import pytest
from test_ono import APOIO, C, CPF, FIM, K, N1, N2, cnj, esperar, limpo, p, pedidos, pje, resp   # noqa: F401
from ono.motor_exec import Cancelado, Motores, conflito
os.environ["ONO_MOTOR"] = str(K.MOTOR); sys.path.insert(0, str(K.CODIGO_MOTOR))
N3, N4 = cnj(789), cnj(1011)
SP, RS = cnj(1, j=8, tr=26), cnj(1, j=8, tr=21)


def test_quem_pode_andar_junto():
    g = pedidos.grupos_de
    assert not conflito(g([N1]), g([N2]), True) and conflito(g([N1]), g([N2]), False)   # o PJe junto, enquanto ele aceitar
    assert conflito(g([N1]), g([N1]), True) and conflito(g([SP]), g([cnj(2, j=8, tr=26)]), True)   # mesmo processo; mesmo eproc
    assert not conflito(g([SP]), g([RS]), False) and not conflito(g([SP]), g([N1]), False)
    assert conflito({"eproc:*"}, g([SP]), True) and conflito(g([cnj(1, j=8, tr=17)]), g([cnj(2, j=8, tr=17)]), True)
    m = Motores(); assert [m.reservar(n, g([x])) for n, x in ((1, N1), (2, N1), (2, N2), (4, SP))] == [True, False, True, True] and m.companhia == {1, 2}
    m.soltar(4); m.esperando.append({"rotina", "pdpj"}); assert not m.reservar(3, g([cnj(9, tr=2)])) and m.reservar(3, {"rotina", "pdpj"}, True)   # a rotina passa na frente


def test_tres_pedidos_ao_mesmo_tempo_cada_um_com_a_sua_resposta(p):
    juntos, lendo = [0], [0]; ns = [N1, N2, cnj(789, tr=2), cnj(1011, tr=2)]; ids = [p.fila.criar(n, "status", "skill", tipo="movimentacoes")["id"] for n in ns]
    fim = time.time() + 150
    while time.time() < fim and any(p.fila.pedidos[i]["etapa"] not in FIM for i in ids):
        juntos[0] = max(juntos[0], sum(m.proc is not None for m in p.motores.lista)); lendo[0] = max(lendo[0], sum(bool(v) for k, v in p.fila.agora.items() if k.startswith("claude")))
        e = p.motores.estado(p.fila.agora); assert len(e["navegadores"]) == 6 and len(set(e["pedidos"])) == len(e["pedidos"]); time.sleep(.05)
    assert juntos[0] == 3 and lendo[0] >= 1, (juntos, lendo)
    for i, n in zip(ids, ns):
        assert p.fila.pedidos[i]["etapa"] == "pronto", p.fila.pedidos[i]
        assert [c["processo"] for c in K.ler_json(K.PEDIDOS / i / "resultado.json")["consultas"]] == [n]
    assert not p.motores.em_uso and {(K.DADOS_MOTOR / f"perfil_tribunal{s}").is_dir() for s in ("", "-2", "-3")} == {True}


def fila_de_mentira(monkeypatch, tmp_path, pesquisar):
    f = pedidos.Fila(Motores()); f.pedidos = {}; monkeypatch.setattr(f, "pasta", lambda i: tmp_path / i); monkeypatch.setattr(f, "pesquisar", pesquisar); monkeypatch.setattr(f, "ler_ordens", lambda: None)
    monkeypatch.setattr(f, "_responder", lambda i: f._seguir(i, etapa="pronto")); monkeypatch.setattr(f, "_limpar", lambda: None); monkeypatch.setattr(pedidos, "NOVA_TENTATIVA", .1)
    for i, n in enumerate((N1, N2, N3)):
        (tmp_path / f"q{i}").mkdir(); f.pedidos[f"q{i}"] = {"id": f"q{i}", "criado": str(i), "origem": "liz", "busca": n, "pergunta": "x", "processos": [n], "tipo": "movimentacoes", "dias": 1, "etapa": "baixar", "tentativas": 0, "buscas_restantes": 0}
    return f


def test_se_o_pje_nao_aceitar_juntos_refaz_um_por_vez(monkeypatch, tmp_path):
    C.salvar({"cpf": CPF}); C.guardar_senha("senha-de-teste"); dentro, pico, chamadas, t = [0], [], [], threading.Lock()

    def pesquisar(n, *a):   # um PJe que só deixa entrar um de cada vez
        with t: dentro[0] += 1; chamadas.append(n)
        time.sleep(.6)
        with t: cheio = dentro[0] > 1; pico.append(dentro[0])
        time.sleep(.3)
        with t: dentro[0] -= 1
        if cheio: raise pedidos.Falha("não consegui fazer login neste TRT", "repetir")
        return {"processo": n, "situacao": "ok", "consultado_em": "x"}
    f = fila_de_mentira(monkeypatch, tmp_path, pesquisar); f.ligar(); fim = time.time() + 30
    while time.time() < fim and any(e["etapa"] != "pronto" for e in f.pedidos.values()): time.sleep(.05)
    f.parando = True
    assert {e["etapa"] for e in f.pedidos.values()} == {"pronto"}, f.pedidos
    assert not f.motores.pje_junto and all(chamadas.count(n) <= 2 for n in (N1, N2, N3)), chamadas


def test_busca_encerrada_no_tjpe_nao_repete_sozinha(monkeypatch, tmp_path):
    """O TJPE disse que não achou, ou o prazo da busca acabou: o pedido falha com o motivo e só a pessoa manda procurar de novo."""
    C.salvar({"cpf": CPF}); C.guardar_senha("senha-de-teste"); vezes, tj = [], "0001234-56.2024.8.17.2001"
    f = fila_de_mentira(monkeypatch, tmp_path, None); del f.pedidos["q1"], f.pedidos["q2"]; f.pedidos["q0"].update(processos=[tj], tipo="autos")
    for m in f.motores.lista: monkeypatch.setattr(m, "rodar", lambda s, *a, **k: vezes.append(s) or (4, f"[20:00:00] RESULTADO {tj}: ERRO na pesquisa: O tribunal informou que o processo não foi localizado."))
    monkeypatch.setattr(f, "pesquisar", lambda n, tipo, dias, pasta, falar: f._autos(n, "tjpe", tmp_path, pasta, falar)); f.ligar(); fim = time.time() + 20
    while time.time() < fim and f.pedidos["q0"]["etapa"] != "falhou": time.sleep(.05)
    time.sleep(.5); f.parando = True; e = f.pedidos["q0"]
    assert e["etapa"] == "falhou" and e["motivo"].startswith("O tribunal informou") and vezes == ["baixar_tjpe.py"], (e, vezes)


def test_senha_errada_e_enviada_por_um_navegador_so(tmp_path):
    """Três processos chegam juntos à tela de senha. O primeiro manda, o PDPJ recusa, e os outros dois nem tentam."""
    C.salvar({"cpf": CPF}); K.BLOQUEIO.unlink(missing_ok=True); (K.DADOS_MOTOR / "ultimo_login.json").unlink(missing_ok=True); envios = tmp_path / "envios"
    cod = f'''
import sys, time, os; sys.path.insert(0, {str(K.CODIGO_MOTOR)!r})
import robo_pauta as rp
class L:
    def __init__(s, n): s.n = n
    def count(s): return s.n
    first = property(lambda s: s)
    def fill(s, t): pass
    def inner_text(s, **k): return P.corpo
    def click(s, **k):
        open({str(envios)!r}, "a").write("1"); time.sleep(1); P.corpo = "usuário ou senha inválida"; P.url += "x"
class Pag:
    corpo, url = "entrar", "u"
    def locator(s, q): return L(int("inválid" in s.corpo) if q.startswith("text=") else 1)
    def wait_for_timeout(s, ms): time.sleep(ms / 1000)
    def wait_for_load_state(s, *a, **k): pass
    def is_closed(s): return False
P = Pag(); login = rp.Login("52998224725", "errada", True); login.preencher_2fa = lambda p: False
@rp.com_vez
def entrar():
    login.preencher_sso(P); login.preencher_sso(P); return False
entrar(); print("recusada", login.senha_recusada)
'''
    ps = [subprocess.Popen([sys.executable, "-c", cod], env={**os.environ, "ONO_NAV": str(n)}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for n in (1, 2, 3)]
    falas = [q.communicate(timeout=60)[0] for q in ps]
    try: assert envios.read_text() == "1" and all("recusada True" in f for f in falas), falas
    finally: K.BLOQUEIO.unlink(missing_ok=True); (K.DADOS_MOTOR / "ultimo_login.json").unlink(missing_ok=True)


def test_codigo_do_autenticador_nunca_se_repete(monkeypatch):
    import robo_totp as r
    agora = [3000.0]; monkeypatch.setattr(r.time, "time", lambda: agora[0]); (K.DADOS_MOTOR / "codigos_usados.json").unlink(missing_ok=True)
    esperar = lambda ms: agora.__setitem__(0, agora[0] + ms / 1000)
    u = "otpauth://totp/x?secret=JBSWY3DPEHPK3PXP"; a, b = r.codigo_novo(u, esperar), r.codigo_novo(u, esperar)
    assert a != b and 3030 <= agora[0] < 3031 and "JBSW" not in (K.DADOS_MOTOR / "codigos_usados.json").read_text(); (K.DADOS_MOTOR / "codigos_usados.json").unlink()


def test_situacao_dos_downloads_nao_se_perde(tmp_path):
    C.salvar({"cpf": CPF, "pasta_processos": str(tmp_path / "proc")})
    cod = f"import sys; sys.path.insert(0, {str(K.CODIGO_MOTOR)!r}); import baixar_processo as b\nst = b.ler_status()\nfor i in range(15): st[sys.argv[1] + str(i)] = {{'situacao': 'OK'}}; b.gravar_status(st)"
    ps = [subprocess.Popen([sys.executable, "-c", cod, x], env={**os.environ, "ONO_NAV": x}) for x in "123"]; assert [q.wait(60) for q in ps] == [0, 0, 0]
    assert len(json.loads((tmp_path / "proc" / "_status.json").read_text())) == 45; C.salvar({"pasta_processos": str(K.PROCESSOS)})
