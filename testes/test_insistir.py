"""1.20.0: escolher vários processos, pensar no nome antes de procurar e insistir sem arriscar o login."""
import datetime as dt, json, os, subprocess, sys, time
import pytest
from test_ono import C, CPF, DADOS, FIM, K, N1, N2, RAIZ, claude, cnj, esperar, limpo, p, pedidos, pje, resp   # noqa: F401
from test_capacidade import acabar, f   # noqa: F401
from ono import procura

N = [cnj(i, tr=2 if i % 2 else 6) for i in range(900, 913)]
cand = lambda n, c="Maria Silva", s="": {"processo": n, "cliente": c, "situacao": s, "encontrado_em": ["infinitum"]}   # noqa: E731


# ---------------------------------------------------------------- o nome
def test_comando_vira_nome():
    assert procura.so_o_nome("puxa todos os processos do João da Silva") == "João da Silva" and procura.so_o_nome("Baixar o processo da Ana Souza") == "Ana Souza"
    assert procura.so_o_nome("José dos Santos") == "José dos Santos" and procura.so_o_nome("processos") == "processos"


def test_variacoes_cobrem_o_que_a_busca_ao_pe_da_letra_perde():
    v = procura.variacoes("Bruno da Silva Exemplo"); assert v[0] == "bruno da silva exemplo" and "bruno exemplo" in v
    assert any(x in "luiza modelo do prado" and len(x.split()) > 1 for x in procura.variacoes("Luísa Modelo Prado"))
    assert len(procura.variacoes("Luiz Felipe Souza Menezes Queiroz Correia")) <= procura.MAX_VARIACOES and procura.variacoes(N1) == [] == procura.variacoes("da")
    assert all(x.isascii() for x in procura.variacoes("Conceição Araújo"))


def test_grau_nao_confunde_pessoas():
    g = procura.grau
    assert g("Bruno da Silva Exemplo", "BRUNO EXEMPLO DA SILVA x Loja") == 3 and g("Luis Sousa", "Luiz de Souza") == 2 and g("Jeferson Exemplo", "Jefersom Exemplo") == 2
    assert g("Maria Silva", "Mario Souza") == 0 and g("Ana Souza", "Ana Lima") == 0 and g("Carlos Lima", "Marcos Lima") == 0
    assert g("Ana Paula Souza Lima", "Ana Paula Lima") == 1


def test_astrea_so_abre_a_busca_quando_o_nome_exato_nao_existe():
    a = K.DADOS_MOTOR / "astrea_processos.json"
    try:
        K.gravar_json(a, {"processos": [{"numero": N1, "cliente": "Luiz Souza"}, {"numero": N2, "cliente": "Luis Sousa"}]})
        d = pedidos.candidatos_astrea("Luiz Souza"); assert [c["processo"] for c in d["processos"]] == [N1] and not d["parecidos"]
        d = pedidos.candidatos_astrea("Luís Souza"); assert d["parecidos"] and len(d["processos"]) == 2 and "confira" in pedidos.so_astrea("Luís Souza", "x")["ressalva"]
        assert pedidos.candidatos_astrea("Pedro Alves")["processos"] == []
    finally: a.unlink(missing_ok=True)


# ---------------------------------------------------------------- segunda rodada
def _claude(monkeypatch, respostas):
    vistos = []
    def chamar(pasta, con):
        ped = K.ler_json(pasta / "pedido.json"); vistos.append(ped); r = respostas[min(len(vistos), len(respostas)) - 1]
        if isinstance(r, Exception): raise r
        return {"id": ped["id"], "acao": "localizar", **r}
    monkeypatch.setattr(claude, "chamar", chamar); return vistos


def test_procura_mais_uma_vez_e_so_uma(p, monkeypatch):
    nada = {"estado": "nao-encontrado", "candidatos": [], "consultados": ["infinitum"]}
    v = _claude(monkeypatch, [nada, {"estado": "localizado", "candidatos": [cand(N1, "Zulmira Teste")]}])
    i = p.fila.criar("puxa os processos da Zulmira Teste", "status")["id"]; e = esperar(p, i, FIM)
    assert e["etapa"] == "escolher" and [x["insistir"] for x in v] == [False, True] and v[0]["busca"] == "Zulmira Teste" and "zulmira teste" in v[0]["variacoes"], (e, v); p.fila.cancelar(i)
    v = _claude(monkeypatch, [nada]); i = p.fila.criar("Yolanda Inexistente", "status")["id"]; e = esperar(p, i, FIM); assert e["etapa"] == "falhou" and len(v) == 2 and not e.get("volta")


def test_cadastro_que_nao_respondeu_e_procurado_de_novo_sem_perder_o_que_veio(p, monkeypatch):
    C.salvar({"usar_drive": True})
    try:
        v = _claude(monkeypatch, [{"estado": "escolher", "consultados": ["drive"], "candidatos": [{**cand(N1), "encontrado_em": ["drive"]}]}, {"estado": "escolher", "consultados": ["infinitum", "drive"], "candidatos": [cand(N2)]}])
        i = p.fila.criar("Maria Silva", "status")["id"]; e = esperar(p, i, FIM)
        assert v[1]["faltou_consultar"] == ["infinitum"] and {c["processo"] for c in e["candidatos"]} == {N1, N2} and "Não consegui procurar no Infinitum" not in e["ressalva_busca"], e; p.fila.cancelar(i)
        v = _claude(monkeypatch, [{"estado": "escolher", "consultados": ["drive"], "candidatos": [cand(N1)]}, claude.FalhaClaude("x")])
        i = p.fila.criar("Maria Silva", "status")["id"]; e = esperar(p, i, FIM)
        assert e["etapa"] == "escolher" and "Não consegui procurar no Infinitum" in e["ressalva_busca"] and "segunda vez" in e["ressalva_busca"], e; p.fila.cancelar(i)
    finally: C.salvar({"usar_drive": False})


def test_sem_cadastro_mostra_o_que_o_ono_ja_consultou(f):
    escolher(f, 3); f.pedidos["m"].update(etapa="pronto", processos=[N[0]])
    assert [(c["processo"], c["encontrado_em"]) for c in f.ja_consultados("Maria da Silva")] == [(N[0], ["histórico do ONO"])] and f.ja_consultados("Pedro Alves") == []   # só o que foi consultado de verdade


# ---------------------------------------------------------------- escolher vários
def escolher(f, n=13, **k):
    f.pasta("m").mkdir(exist_ok=True)
    f.pedidos["m"] = {"id": "m", "criado": "1", "origem": "pessoa", "busca": "Maria", "pergunta": "x", "processos": [], "tipo": "movimentacoes", "dias": 1, "etapa": "escolher", "tentativas": 0, "buscas_restantes": 0, "candidatos": [cand(x) for x in N[:n]], **k}


def test_marcar_treze_consulta_os_treze(f):
    escolher(f); f.escolher("m", N); grupos = [e["processos"] for e in f.pedidos.values()]
    assert sorted(map(len, grupos)) == [3, 5, 5] and sorted(sum(grupos, [])) == sorted(N) and sorted(e["parte"] for e in f.pedidos.values()) == [[1, 3], [2, 3], [3, 3]]
    assert not any(e.get("lote") for e in f.pedidos.values()) and len(f.lista()) == 3
    f.ligar(); acabar(f); assert {e["etapa"] for e in f.pedidos.values()} == {"pronto"}, f.pedidos


def test_marcar_alguns_e_recusas(f):
    escolher(f); 
    for ruim in ([], [cnj(1)], [N[0], cnj(1)]):
        with pytest.raises(ValueError): f.escolher("m", ruim)
    assert len(f.pedidos) == 1; f.escolher("m", [N[2], N[0], N[2]]); e = f.pedidos["m"]; assert sorted(e["processos"]) == sorted([N[0], N[2]]) and e["parte"] is None and len(f.pedidos) == 1


def test_numeros_digitados_na_tela_aparecem_um_por_um(f):
    f.criar(" ".join(N[:7]), "x"); assert sorted(len(e["processos"]) for e in f.lista()) == [2, 5] and not f.lotes()


def test_outros_do_mesmo_cliente(f):
    escolher(f, 4); f.pedidos["m"]["candidatos"][3]["cliente"] = "Outra Pessoa"; f.pedidos["m"].update(etapa="pronto", processos=[N[0]])
    n = f.pedidos[f.outros("m")]; assert n["etapa"] == "escolher" and [c["processo"] for c in n["candidatos"]] == N[1:3]
    f.pedidos["m"]["processos"] = N[:3]
    with pytest.raises(ValueError): f.outros("m")


# ---------------------------------------------------------------- insistir
def falhar(f, motivo, monkeypatch, bons=()):
    idas = []
    def pesquisar(n, *a):
        idas.append(n)
        if n in bons: return {"processo": n, "situacao": "ok", "consultado_em": "2026-12-30T10:00:00", "movimentos": []}
        raise pedidos.Falha(motivo, "repetir")
    monkeypatch.setattr(f, "pesquisar", pesquisar); monkeypatch.setattr(pedidos, "NOVA_TENTATIVA", .05); monkeypatch.setattr(f, "_no_jusbr", lambda *a, **k: (_ for _ in ()).throw(pedidos.Falha("nada", "repetir"))); return idas


def test_tres_tentativas_e_depois_volta_sozinho_ate_o_fim(f, monkeypatch):
    idas = falhar(f, "O site respondeu HTTP 503", monkeypatch); e = f.criar(f"{N1} {N2}", "x"); i = e["id"]; f.pedidos[i]["processos"] = [N1]; f.ligar()
    for vez in (1, 2, 3, None):
        acabar(f); e = f.pedidos[i]; assert e["etapa"] == "falhou" and (e["volta"] or {}).get("vez") == vez and "jus.br" in e["motivo"], e
        if vez:
            assert f.voltar() == 0; e["volta"]["em"] = dt.datetime.now().isoformat(timespec="seconds"); time.sleep(.01); antes = len(idas)
            fim = time.time() + 20
            while time.time() < fim and (len(idas) == antes or f.pedidos[i]["etapa"] != "falhou"): time.sleep(.05)
    assert len(idas) == 12


@pytest.mark.parametrize("motivo", ["não consegui fazer login no PJe", "senha recusada", "O site do TRT-6 recusou o acesso do ONO (erro 403)", "o site pediu captcha", "HTTP 429"])
def test_nao_insiste_no_que_pode_bloquear(f, monkeypatch, motivo):
    idas = falhar(f, motivo, monkeypatch); jus = []; monkeypatch.setattr(f, "_no_jusbr", lambda *a, **k: jus.append(1)); i = f.criar(f"{N1} {N2}", "x")["id"]; f.pedidos[i]["processos"] = [N1]
    f.ligar(); acabar(f); e = f.pedidos[i]; assert e["etapa"] == "falhou" and not e["volta"] and not jus, e
    if "captcha" not in motivo: assert len(idas) == 1


def test_liz_recebe_a_falha_e_ninguem_volta_por_ela(f, monkeypatch):
    falhar(f, "HTTP 503", monkeypatch); i = f.criar(N1, "x", "liz")["id"]; f.ligar(); acabar(f); assert f.pedidos[i]["etapa"] == "falhou" and not f.pedidos[i]["volta"]


def test_um_que_falha_vira_pedido_que_volta_e_os_outros_respondem(f, monkeypatch):
    falhar(f, "HTTP 503", monkeypatch, bons=[N1]); i = f.criar(f"{N1} {N2}", "x")["id"]; f.ligar(); acabar(f)
    assert f.pedidos[i]["etapa"] == "pronto" and N2 in f.pedidos[i]["ressalva_busca"]; o = next(e for k, e in f.pedidos.items() if k != i); assert o["processos"] == [N2] and o["volta"]["vez"] == 1
    f.parar_de_tentar(o["id"]); assert not f.pedidos[o["id"]]["volta"]


def test_jusbr_entra_quando_o_pje_nao_entrega_e_a_resposta_diz(f, monkeypatch):
    falhar(f, "HTTP 503", monkeypatch); monkeypatch.setattr(f, "_no_jusbr", lambda n, *a, **k: {"processo": n, "situacao": "ok", "onde": "jus.br", "avisos": [], "consultado_em": "2026-12-30T10:00:00", "movimentos": [{"titulo": "x"}]})
    i = f.criar(f"{N1} {N2}", "x")["id"]; f.pedidos[i]["processos"] = [N1]; f.ligar(); acabar(f); c = K.ler_json(f.pasta(i) / "resultado.json")["consultas"][0]
    assert f.pedidos[i]["etapa"] == "pronto" and c["situacao"] == "parcial" and c["graus_nao_lidos"] == ["o PJe do TRT-6"] and "TRT-6 não entregou" in c["avisos"][0] and N1 not in f.lidos


# ---------------------------------------------------------------- lista do Astrea
def test_login_do_astrea_que_termina_em_outra_aba(tmp_path):
    """O site de mentira entra por uma aba nova, e a página inicial demora. Antes, o ONO não via o login."""
    codigo = f'''
import sys, runpy, json; sys.path.insert(0, {str(K.CODIGO_MOTOR)!r}); import navegador, base_astrea as b
antes = navegador.abrir
def abrir(pw, perfil, **k):
    ctx, page = antes(pw, {str(tmp_path / "perfil")!r})
    def rota(r):
        u = r.request.url
        if "/api/v2" in u: return r.fulfill(json={{}}, headers={{"access-control-allow-origin": "*", "access-control-allow-headers": "*"}})
        if "nova" in u: return r.fulfill(content_type="text/html", body="<script>fetch('https://app.astrea.net.br/api/v2/x',{{headers:{{authorization:'t'}}}})</script>")
        return r.fulfill(content_type="text/html", body="<input type=password><script>MODO&&setTimeout(()=>{{const a=document.createElement('a');a.href='/nova';a.target='_blank';document.body.append(a);a.click()}},300)</script>".replace("MODO", sys.argv[1]))
    ctx.route("**/*", rota); return ctx, page
navegador.abrir = abrir; b.Astrea.listar_processos = lambda self: [{{"numero": {N1!r}}}]
runpy.run_path({str(K.CODIGO_MOTOR / "astrea_login_e_lista.py")!r}, run_name="__main__")
'''
    r = lambda m: subprocess.run([sys.executable, "-c", codigo, m], capture_output=True, text=True, timeout=60, env={**os.environ, "ONO_MOTOR": str(K.MOTOR), "ONO_ESPERA_ASTREA": "6"})  # noqa: E731
    a = r("1"); assert "1 processos no Astrea" in a.stdout, a.stderr[-600:]
    a = r("0"); assert "ficou parada" in a.stderr, a.stderr[-600:]
