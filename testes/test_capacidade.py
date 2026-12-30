"""Muitas ordens de uma vez: nada some, a Liz passa na frente do lote, o tribunal não é procurado além do limite e o Claude sem uso não derruba a fila."""
import datetime as dt, json, time
import pytest
from test_ono import C, CPF, FIM, K, N1, N2, cnj, esperar, limpo, p, pedidos, pje, resp   # noqa: F401
from test_paralelo import fila_de_mentira
from ono import avisos as V, claude, uso as U
from ono.motor_exec import Motores

LOTE = [cnj(i) for i in range(100, 112)]


@pytest.fixture
def f(monkeypatch, tmp_path):
    C.salvar({"cpf": CPF}); C.guardar_senha("senha-de-teste"); (K.BASE / "consultas_feitas.json").unlink(missing_ok=True)
    x = fila_de_mentira(monkeypatch, tmp_path, lambda n, *a: {"processo": n, "situacao": "ok", "consultado_em": "2026-12-23T10:00:00", "movimentos": [{"titulo": "x"}]})
    x.pedidos = {}; yield x
    x.parando = True; fim = time.time() + 20      # nenhum trabalhador pode sobrar: sem a pesquisa de mentira, ele iria ao tribunal
    while time.time() < fim and any(x.agora.values()): time.sleep(.05)


def acabar(f, s=40):
    fim = time.time() + s
    while time.time() < fim and any(e["etapa"] not in FIM for e in f.pedidos.values()): time.sleep(.05)


def por(f, i, origem, n, **k):
    f.pasta(i).mkdir(exist_ok=True); f.pedidos[i] = {"id": i, "criado": k.pop("criado", "1"), "origem": origem, "busca": n, "pergunta": "x", "processos": [n], "tipo": "movimentacoes", "dias": 1, "etapa": "baixar", "tentativas": 0, "buscas_restantes": 0, **k}


def test_lote_nao_perde_processo(f):
    r = f.criar(" ".join(LOTE), "q", "tab", "lote-a", so_baixar=True); assert r["total"] == 12
    assert [e["processos"] for e in f.pedidos.values()] == [[n] for n in LOTE] and not f.lista()
    f.ligar(); acabar(f)
    with f.trava: d = K.ler_json(f.pasta("lote-a") / "lote.json")   # o último já terminou na memória; a trava espera ele ser gravado
    assert (d["total"], d["prontos"], d["terminado"]) == (12, 12, True) and [x["processo"] for x in d["pedidos"]] == LOTE, d
    q = K.ler_json(f.pasta("lote-a-001") / "resposta.json"); assert q["so_baixado"] and q["estado"] == "respondido"
    with pytest.raises(ValueError): f.criar(" ".join(LOTE), "q", "tab", "lote-a")
    with pytest.raises(ValueError): f.criar(" ".join(cnj(i) for i in range(101)), "q", "tab")
    assert len(f.criar(f"{N1} {N2}", "q", "skill")["processos"]) == 2   # até cinco continua um pedido só


def test_ordem_em_arquivo(p):
    def ordem(i, **k): K.gravar_json(K.ENTRADA / f"{i}.json", {"formato": "ono-ordem/1", "id": i, "tipo": "movimentacoes", **k})
    ordem("liz-noite", origem="liz", processos=[N1], quando="noite"); ordem("torta", origem="tab", processos=[N1], quando="amanhã")
    ordem("so-baixar", origem="tab", processos=[N1], so_baixar=True)
    fim = time.time() + 20
    while time.time() < fim and "so-baixar" not in p.fila.pedidos: time.sleep(.1)
    assert esperar(p, "so-baixar", FIM)["etapa"] == "pronto" and not (K.BASE / "chamadas.jsonl").exists()
    assert (K.FALHAS / "liz-noite.motivo.json").exists() and (K.FALHAS / "torta.motivo.json").exists() and "lotes" in p.estado()


def test_quem_passa_na_frente(f):
    por(f, "l", "tab", N1, lote="z", criado="0"); por(f, "s", "skill", N2, criado="1"); por(f, "z", "liz", cnj(7), criado="2"); por(f, "t", "pessoa", cnj(8), criado="3")
    saiu = []
    while e := f._proximo(("baixar",)): saiu.append(e["id"]); e["etapa"] = "x"
    assert saiu == ["t", "z", "s", "l"]


def test_vagas_do_pje():
    m = Motores(); g = lambda i, tr: pedidos.grupos_de([cnj(i, tr=tr)]); eproc = pedidos.grupos_de([cnj(1, j=8, tr=21)])
    assert len(m.lista) == 6 and not m.reservar(4, g(1, 6)) and m.reservar(1, g(1, 6)) and m.reservar(2, g(2, 6))
    assert not m.reservar(3, g(3, 6)) and m.reservar(3, g(3, 2)) and m.reservar(4, eproc)      # dois no mesmo TRT, três no PJe, e o eproc à parte
    m = Motores(); assert not m.reservar(1, eproc) and m.reservar(5, eproc)                     # o PJe fica com os navegadores que já têm a entrada feita
    m = Motores(); assert m.reservar(1, g(1, 6), lote=True) and m.reservar(2, g(2, 2), lote=True)
    assert not m.reservar(3, g(3, 3), lote=True) and m.reservar(3, g(3, 3))                     # de dia, a última vaga não é do lote
    m = Motores(); [m.reservar(n, g(n, n), lote=True, de_dia=False) for n in (1, 2)]; assert m.reservar(3, g(3, 3), lote=True, de_dia=False)
    m = Motores(); m.pedir_calma(g(1, 6)); assert not m.reservar(1, g(1, 6), lote=True) and m.reservar(1, g(1, 6)) and not m.reservar(2, g(2, 6)) and m.reservar(2, g(2, 2))


def test_tribunal_que_pede_calma(f, monkeypatch):
    def limitou(n, *a): raise pedidos.Falha("Não consegui. O tribunal limitou os acessos (429)", "")
    f.pesquisar = limitou; por(f, "a", "skill", N1); f.ligar(); acabar(f)
    assert f.pedidos["a"]["etapa"] == "falhou" and "trt:6" in f.motores.calma and "pdpj" not in f.motores.calma


def test_sem_uso_do_claude_a_fila_espera(f, monkeypatch):
    chamadas, sem = [], [True]; monkeypatch.setattr(pedidos, "PAUSA_CLAUDE", (3, 6)); f.claude_pausa = 3
    monkeypatch.setattr(f, "_responder", lambda i: pedidos.Fila._responder(f, i))
    def chamar(pasta, inf):
        chamadas.append(pasta.name)
        if sem[0]: raise claude.LimiteClaude("O Claude chegou ao limite de uso da sua conta.")
        return {"id": pasta.name, "acao": "responder", "estado": "respondido", "resposta": "ok"}
    monkeypatch.setattr(claude, "chamar", chamar)
    for i in range(12): por(f, f"q{i}", "tab", cnj(500 + i), etapa="responder")
    f.ligar(); time.sleep(1); assert len(chamadas) <= pedidos.LEITURAS and {e["etapa"] for e in f.pedidos.values()} == {"responder"}
    assert sum("limite de uso" in e.get("andamento", "") for e in f.pedidos.values()) >= 1
    por(f, "liz", "liz", N1, etapa="responder"); time.sleep(2.2); assert f.pedidos["liz"]["etapa"] == "falhou"      # a Liz fica sabendo na hora
    sem[0] = False; acabar(f); assert all(e["etapa"] == "pronto" for i, e in f.pedidos.items() if i != "liz"), f.pedidos
    for t, e in (("Claude usage limit reached", 1), ("You've hit your limit · resets 3pm", 1), ("5-hour limit reached ∙ resets 3pm", 1), ("prompt is too long: context limit", 0)): assert bool(claude.RX_LIMITE.search(t)) == bool(e), t


def test_mesmo_processo_nao_volta_ao_tribunal(f):
    idas = []; f.pesquisar = lambda n, *a: idas.append(n) or {"processo": n, "situacao": "ok", "consultado_em": "2026-12-23T10:00:00", "movimentos": [{"titulo": "x"}]}
    for i in "abc": por(f, i, "skill", N1)
    f.ligar(); acabar(f); assert idas == [N1]
    cs = [K.ler_json(f.pasta(i) / "resultado.json")["consultas"][0] for i in "abc"]; assert sorted(bool(c.get("avisos")) for c in cs) == [False, True, True] and all(c["consultado_em"] == "2026-12-23T10:00:00" for c in cs)
    por(f, "d", "skill", N1, dias=900); acabar(f); por(f, "e", "skill", N1, tipo="autos"); acabar(f); assert len(idas) == 3    # período maior ou autos: precisa ir
    f.pedidos["d"]["etapa"] = "falhou"; f.repetir("d"); acabar(f); assert len(idas) == 4                                     # a pessoa mandou tentar de novo


def test_consulta_incompleta_nao_e_aproveitada(f):
    idas = []; f.pesquisar = lambda n, *a: idas.append(n) or {"processo": n, "situacao": "parcial", "consultado_em": "x", "graus_nao_lidos": ["2º grau"]}
    for i in "ab": por(f, i, "skill", N1)
    f.ligar(); acabar(f); assert len(idas) == 2


def test_limite_do_tribunal(f, monkeypatch):
    C.salvar({"limite_tribunal": 50})
    try:
        f.uso.somar("TRT6", 40); por(f, "l", "tab", N1, lote="z"); assert "limite" in f._segura(f.pedidos["l"], C.ler()) and not f.ocupada()
        f.uso.somar("TRT6", 9); f.eu.origem = "liz"; f._contar(N1); assert f.uso.mes("TRT6") == 50
        with pytest.raises(pedidos.Falha, match="50 consultas"): f._contar(N1)
        f._contar(cnj(1, tr=2)); f.eu.origem = "pessoa"; f._contar(N1); assert f.uso.mes("TRT6") == 51 and U.Uso().mes("TRT2") == 1    # outro tribunal segue; quem está na tela decide
        assert {x["nome"]: x["total"] for x in f.ver_uso()["lista"]} == {"TRT-6": 51, "TRT-2": 1}
        f.uso.dias["TRT6"] = {(dt.date.today() - dt.timedelta(days=30)).isoformat(): 99}; assert f.uso.mes("TRT6") == 0
    finally: C.salvar({"limite_tribunal": 1500})
    for ruim in ("0", "9999", "x", "-3"):
        with pytest.raises(ValueError): C.salvar({"limite_tribunal": ruim})


def test_lote_da_noite(f, monkeypatch):
    h = lambda t: dt.datetime.fromisoformat("2026-12-23T" + t)
    assert [U.noite_de(h(t), 20, 7) for t in ("19:59", "20:00", "06:59", "07:00")] == ["", "2026-12-23", "2026-12-22", ""] and U.noite_de(h("03:00"), 1, 5) == "2026-12-23"
    noite = [""]; monkeypatch.setattr(pedidos, "noite_de", lambda *a: noite[0]); C.salvar({"lote_por_noite": 3})
    try:
        f.criar(" ".join(LOTE), "q", "tab", "nt", so_baixar=True, quando="noite"); f.ligar(); time.sleep(1.5)
        assert {e["etapa"] for e in f.pedidos.values()} == {"baixar"} and all("Começa à noite" in e["andamento"] for e in f.pedidos.values()) and f.ocupada()
        conta = lambda: sum(e["etapa"] == "pronto" for e in f.pedidos.values())
        noite[0] = "2026-12-23"; time.sleep(4); assert conta() == 3 and "próxima noite" in f.pedidos["nt-012"]["andamento"]
        noite[0] = "2026-12-24"; time.sleep(4); assert conta() == 6
    finally: C.salvar({"lote_por_noite": 40})
    f.lote_todo("nt", False); assert K.ler_json(f.pasta("nt") / "lote.json")["cancelados"] == 6


SITES = {"TRT6": {"nome": "TRT-6"}, "PDPJ": {"nome": "Login"}}
AG = dt.datetime(2026, 12, 23, 17)


def aviso(**k): return {"tribunal": "TRT6", "inicio": "2026-12-24T01:00", "fim": "2026-12-24T05:00", "endereco": "https://www.trt6.jus.br/aviso", "trecho": "PJe  parado", **k}


def test_so_aviso_oficial_e_completo():
    bom = lambda **k: len(V.conferir({"avisos": [aviso(**k)]}, SITES, AG)[0])
    assert bom() == 1
    for k in ({"endereco": "https://jus.br.exemplo.com/x"}, {"endereco": "http://www.trt6.jus.br/x"}, {"endereco": "https://a@www.trt6.jus.br/x"}, {"endereco": "https://falsojus.br/x"}, {"tribunal": "TRT99"}, {"fim": ""}, {"inicio": "2025-12-24T01:00", "fim": "2025-12-24T05:00"},
              {"fim": "2026-12-24T00:30"}, {"fim": "2027-01-24T05:00"}): assert bom(**k) == 0, k
    assert V.conferir({"avisos": ["x", None], "nao_li": ["TRT6", "ZZ"]}, SITES, AG) == ([], ["TRT6"])


def test_pagina_do_aviso():
    d = dt.date(2026, 12, 24)
    for t in ("Manutenção programada no dia 24/12", "o PJe estará indisponível em 24 de dezembro", "<p>manuten&ccedil;&atilde;o: 24.12.2026</p>", "parada nos dias 24 e 25 de dezembro"): assert V.na_pagina(t, d), t
    for t in ("Manutenção em 24/11", "Recesso em 24/12", "manutenção em 124/12", "manutenção em 24/12/2025", "manutenção em 4 de dezembro"): assert not V.na_pagina(t, d), t


def test_pesquisa_dos_avisos(f, monkeypatch):
    (K.BASE / "avisos.json").unlink(missing_ok=True); a = V.Avisos(SITES, lambda: ["TRT6"]); hoje = dt.datetime.now(); i, z = hoje + dt.timedelta(minutes=20), hoje + dt.timedelta(hours=4); perguntas = []
    s = lambda x: x.isoformat(timespec="minutes")
    monkeypatch.setattr(claude, "pesquisar_na_internet", lambda t: perguntas.append(t) or {"acao": "avisos", "avisos": [aviso(inicio=s(i), fim=s(z))], "nao_li": ["PDPJ"]})
    monkeypatch.setattr(V, "olhar", lambda x: False); a.pesquisar(); assert len(a.ver()["lista"]) == 1 and a.agora(["TRT6"]) is None and a.ver()["nao_li"] == ["Login"]   # sem conferir, não segura nada
    monkeypatch.setattr(V, "olhar", lambda x: True); a.pesquisar(); assert a.agora(["TRT6"]) and not a.agora(["TRT2"]) and V.Avisos(SITES).agora(["TRT6"])
    por(f, "l", "tab", N1, lote="z"); por(f, "s", "liz", N1); f.avisos = a
    assert "avisou manutenção" in f._segura(f.pedidos["l"], C.ler()) and not f._segura(f.pedidos["s"], C.ler())        # só o lote desvia; para a Liz vale o teste na hora
    assert "- TRT6: TRT-6" in perguntas[0] and N1 not in perguntas[0]
    a.em = "2026-12-23T16:00:00"; assert a.na_hora(AG); a.em = "2026-12-23T17:01:00"; assert not a.na_hora(AG.replace(hour=23)) and not a.na_hora(AG + dt.timedelta(hours=20)) and a.na_hora(AG + dt.timedelta(hours=24, minutes=1))
    def falha(t): raise claude.FalhaClaude("sem login")
    monkeypatch.setattr(claude, "pesquisar_na_internet", falha); a.pesquisar(); assert a.ver()["erro"] == "sem login" and len(a.lista) == 1


def test_o_claude_da_internet_nao_enxerga_arquivo(monkeypatch):
    visto = {}
    class R: returncode, stderr, stdout = 0, "", json.dumps({"result": '```json\n{"acao": "avisos", "avisos": []}\n```'})
    monkeypatch.setattr(claude.subprocess, "run", lambda a, **k: visto.update(a=a, **k) or R)
    assert claude.pesquisar_na_internet("x")["avisos"] == []; a = visto["a"]
    assert a[a.index("--tools") + 1] == a[a.index("--allowedTools") + 1] == "WebSearch,WebFetch" and "--strict-mcp-config" in a and "pedidos" not in visto["cwd"]
