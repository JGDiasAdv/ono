"""O ONO não para em segundo plano e, ao abrir, continua o que estava parado (28/12/2026). Nada acessa tribunal."""
import datetime as dt, sys, threading, time, urllib.request
import pytest
from test_ono import APOIO, C, CPF, K, N1, N2, cnj, esperar, limpo, p, resp   # noqa: F401
from test_tribunais import FORA6, ate, rede   # noqa: F401
from test_falhas_2312 import _abrir, _porta
from ono import painel, pedidos as P
from ono.motor_exec import Motor, Motores
from ono.rotinas import Rotinas

SP = cnj(77, j=8, tr=26)


@pytest.fixture
def novo(monkeypatch, tmp_path):   # um programa só para o teste, com a fila vazia e sem ninguém trabalhando
    monkeypatch.setattr(K, "PEDIDOS", tmp_path / "pedidos"); (tmp_path / "pedidos").mkdir()
    for n in ("ENTRADA", "FEITAS", "FALHAS"): (tmp_path / n).mkdir(); monkeypatch.setattr(K, n, tmp_path / n)
    C.salvar({"cpf": CPF}); C.guardar_senha("senha-de-teste"); x = painel.Painel(); x.rotinas.lista = []; x.rotinas.arq = tmp_path / "rotinas.json"
    x.tribunais.tudo = lambda: None
    yield x
    x.fila.parando = x.rotinas.parando = True


def falhou(f, i, n, acao, motivo, **k):
    f.pasta(i).mkdir(exist_ok=True)
    f._gravar({"id": i, "criado": i, "origem": "liz", "busca": n, "pergunta": "x", "processos": [n], "tipo": "movimentacoes", "dias": 1, "etapa": "falhou", "tentativas": 1, "buscas_restantes": 0, "acao": acao, "motivo": motivo, "parou_em": "baixar"})
    f.pedidos[i].update(k)


# ---------------------------------------------------------------- 1. segundo plano
def test_janela_fechada_nao_para_o_programa(novo):
    novo.batida = 0; assert novo.continua(False)
    C.salvar({"segundo_plano": False})
    try:
        assert not novo.continua(False) and novo.continua(True)
        novo.fila.acordou = time.time(); assert novo.continua(False)      # voltou da suspensão: a janela ainda vai falar
    finally: C.salvar({"segundo_plano": True})


def test_encerrar_termina_o_que_roda_e_guarda_a_fila(novo):
    e = novo.fila.criar(N1, "q", "liz"); novo.fila.agora["navegador"] = "x"
    novo.acao("encerrar", {}); assert novo.continua(True)                 # há consulta em andamento
    novo.fila.agora["navegador"] = ""; assert not novo.continua(True) and K.ler_json(novo.fila.pasta(e["id"]) / "estado.json")["etapa"] == "baixar"


def test_programa_de_verdade_segue_sem_janela(tmp_path):
    porta = _porta(); x = _abrir(tmp_path, porta)
    try:
        def vivo():
            try: return urllib.request.urlopen(f"http://127.0.0.1:{porta}/api/vivo", timeout=1).status == 200
            except OSError: return False
        assert ate(vivo, 40) and x.poll() is None
    finally: x.kill()


def test_erro_fora_do_lugar_nao_aposenta_o_trabalhador(novo, monkeypatch):
    vezes = []
    def proximo(*a):
        vezes.append(1)
        if len(vezes) == 1: raise PermissionError("antivírus")
        novo.fila.parando = True
    monkeypatch.setattr(novo.fila, "_proximo", proximo); monkeypatch.setattr(P.time, "sleep", lambda s: None)
    m = novo.motores.lista[0]; novo.motores.em_uso[1] = {"x"}; novo.fila.agora[m.nome] = "preso"
    novo.fila._trabalhar(m.nome, ("baixar",), m); assert len(vezes) == 2 and not novo.motores.em_uso and not novo.fila.agora[m.nome]


def test_ordem_torta_nao_cala_as_outras(novo):
    K.gravar_json(K.ENTRADA / "a-torta.json", {"formato": "ono-ordem/1", "id": "a-torta", "processos": 5})
    K.gravar_json(K.ENTRADA / "b-boa.json", {"formato": "ono-ordem/1", "id": "b-boa", "origem": "liz", "processos": [N1], "tipo": "movimentacoes"})
    novo.fila.ler_ordens(); assert "b-boa" in novo.fila.pedidos and K.ler_json(K.FALHAS / "a-torta.motivo.json")["motivo"] and not list(K.ENTRADA.iterdir())


def test_caiu_entre_criar_o_pedido_e_guardar_a_ordem(novo):
    o = {"formato": "ono-ordem/1", "id": "liz-1", "origem": "liz", "processos": [N1], "tipo": "movimentacoes"}
    novo.fila.criar(N1, "q", "liz", "liz-1"); K.gravar_json(K.ENTRADA / "liz-1.json", o); novo.fila.ler_ordens()
    assert (K.FEITAS / "liz-1.json").exists() and not list(K.FALHAS.iterdir())
    K.gravar_json(K.ENTRADA / "liz-1.json", o); novo.fila.ler_ordens(); assert (K.FALHAS / "liz-1.motivo.json").exists()   # a mesma ordem mandada de novo continua recusada


# ---------------------------------------------------------------- 2. suspensão do computador
def test_suspensao_no_meio_da_consulta_ganha_outra_chance_uma_vez(novo):
    f = novo.fila; e = f.criar(N1, "q", "liz"); comecou = time.time() - 600; f.visto = time.time() - 500; erro = P.Falha("passou do tempo máximo", "repetir")
    assert f._parou_na_suspensao(e["id"], comecou, erro)
    f._seguir(e["id"], etapa="baixar", acordou=f.acordou); assert not f._parou_na_suspensao(e["id"], comecou, erro)
    e = f.criar(N2, "q", "liz"); assert f._parou_na_suspensao(e["id"], comecou, erro) and not f._parou_na_suspensao(e["id"], time.time() + 1, erro)
    for x in (P.Falha("senha recusada", "repetir"), P.Falha("x", "acessos"), P.Falha("x", "nao-achei")): assert not f._parou_na_suspensao(e["id"], comecou, x)


# ---------------------------------------------------------------- 3. ao abrir
def test_abrir_acorda_a_fila_e_diz_quantos(novo):
    vistos = []; novo.tribunais.tudo = lambda: vistos.append(1); f = novo.fila; f.claude_volta = time.time() + 999
    assert novo.acao("abriu", {}) == {"retomados": 0} and not vistos
    e = f.criar(N1, "q", "liz"); f.mudar(e["id"], espera={"sites": ["TRT6"], "desde": P.agora(), "texto": "x"})
    assert novo.acao("abriu", {}) == {"retomados": 1} and vistos and not f.claude_volta and "1 pedido que estava" in novo.motores.vivo.ver()["recentes"][-1]["texto"]


def test_programa_fechado_no_meio_termina_ao_abrir(novo):
    a, b = novo.fila.criar(N2, "q", "tab"), novo.fila.criar(N1, "q", "liz")
    for e in (a, b): novo.fila.mudar(e["id"], tentativas=1, andamento="Baixando")      # estava no meio quando caiu
    x = painel.Painel(); assert x.fila._proximo(("baixar",))["id"] == b["id"]            # outro programa, lendo o disco: a Liz primeiro
    for m in x.motores.lista: m.comando = lambda s, a: [sys.executable, "-u", str(APOIO / "motor_falso.py"), str(K.CODIGO_MOTOR), s, *a]
    x.fila.ligar()
    try: assert all(esperar(x, e["id"], ("pronto", "falhou"))["etapa"] == "pronto" for e in (a, b))
    finally: x.fila.parando = True


def test_rotina_fechada_no_meio_recomeca(novo, monkeypatch, tmp_path):
    feitas = []; solta = threading.Event()
    def rodar(self, script, args, prazo, falar): falar("indo"); feitas.append(args); solta.wait(20); return 0, "=== Pronto: 1 audiências."
    monkeypatch.setattr(Motor, "rodar", rodar); monkeypatch.setattr(novo.rotinas, "tribunais", None); r = novo.rotinas.pedir("pauta", {})
    assert ate(lambda: feitas); no_disco = K.ler_json(novo.rotinas.arq); assert no_disco[0]["estado"] == "rodando" and no_disco[0]["guardado"]["args"] == feitas[0]
    monkeypatch.setattr(K, "BASE", tmp_path); b = Rotinas(Motores()); b.arq = tmp_path / "outro.json"; assert b.lista[0]["estado"] == "fila" and b.lista[0]["quedas"] == 1   # abriu de novo
    solta.set(); b.ligar(); assert ate(lambda: b.lista[0]["estado"] == "pronta") and feitas[1] == feitas[0] and "guardado" not in b.lista[0]
    assert ate(lambda: r["estado"] == "pronta")
    K.gravar_json(tmp_path / "rotinas.json", [{**no_disco[0], "quedas": 3}, {**no_disco[0], "nome": "login_trt"}]); assert {x["estado"] for x in Rotinas(Motores()).lista} == {"falhou"}


# ---------------------------------------------------------------- 4. senha guardada, pedido de volta
def test_senha_guardada_devolve_so_o_que_parou_por_ela(novo):
    import senhas; f = novo.fila; velho = (dt.datetime.now() - dt.timedelta(days=2)).isoformat(timespec="seconds")
    falhou(f, "a", N1, "acessos", "O PJe recusou ou bloqueou a senha."); falhou(f, "b", N2, "repetir", "O tribunal não respondeu"); falhou(f, "c", N2, "acessos", "senha", mudou=velho)
    falhou(f, "d", SP, "repetir", "senha recusada"); falhou(f, "g", N2, "acessos", "senha", dispensado=True)
    K.BLOQUEIO.write_text("x — a senha foi recusada", encoding="utf-8"); conta = "TJSP"
    senhas._gravar(conta, {"duvida": "m"}); assert f.retomar_da_senha() == 0                            # login suspenso, e o eproc sem dizer por quê
    K.BLOQUEIO.unlink(); assert f.retomar_da_senha() == 1 and f.pedidos["a"]["etapa"] == "baixar" and {f.pedidos[i]["etapa"] for i in "bcdg"} == {"falhou"}
    assert f.retomar_da_senha("TJSP") == 1 and f.pedidos["d"]["etapa"] == "baixar"; senhas._gravar(conta, {})


def test_guardar_na_tela_ja_devolve(novo):
    falhou(novo.fila, "a", N1, "config", "Falta guardar o CPF e a senha do PJe."); novo.acao("acesso", {"tribunal": "PDPJ", "senha": "outra-senha"})
    assert novo.fila.pedidos["a"]["etapa"] == "baixar"; C.guardar_senha("senha-de-teste")


def test_cofre_que_nao_responde_nao_vira_senha_faltando(novo, monkeypatch):
    monkeypatch.setattr(P.time, "sleep", lambda s: None); monkeypatch.setattr(C, "situacao", lambda: {"cpf": "x", "senha": False, "cofre": False, "bloqueio": ""}); e = novo.fila.criar(N1, "q", "liz")
    with pytest.raises(P.Falha, match="cofre de senhas"): novo.fila._baixar(e["id"])


# ---------------------------------------------------------------- 5. o cliente na frente
def test_cliente_passa_na_frente_da_rotina_que_espera():
    m = Motores(); m.esperando.append({"rotina", "pdpj"}); g = lambda n: {f"proc:{n}", "pdpj", f"trt:{n}"}  # noqa: E731
    assert m.reservar(1, g(1)) and m.reservar(2, g(2)) and not m.reservar(3, g(3)) and m.reservar(3, g(3), cliente=True)
    m = Motores(); m.pje_junto = False; m.esperando.append({"rotina", "pdpj"}); assert not m.reservar(1, g(1)) and m.reservar(1, g(1), cliente=True)


def test_fila_diz_quem_e_cliente(novo, monkeypatch):
    visto = {}; monkeypatch.setattr(novo.motores, "reservar", lambda n, g, **k: visto.update({next(x for x in g if x.startswith("proc:")): k["cliente"]}))
    novo.fila.criar(N1, "q", "liz"); novo.fila.criar(N2, "q", "tab"); novo.fila._proximo(("baixar",), "", novo.motores.lista[0])
    assert visto == {f"proc:{N1}": True, f"proc:{N2}": False}
