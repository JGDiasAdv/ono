exec(open('/tmp/ono/n/p20.py').read().split("R, B =")[0])
sub('/tmp/ono/interface_107/ono.js', [("E.agora, E.vivo, v, E.claude, E.astrea, $('#filtro').value]", "E.agora, E.vivo, v, E.claude, E.astrea, E.config, $('#filtro').value]")])
T = '/tmp/ono_v1/testes/test_ono.py'
sub(T, [
    ('''    i = p.fila.criar("Fulana de Tal", "Já saiu o alvará?")["id"]
    e = esperar(p, i, FIM); assert e["etapa"] == "pronto", e
''', '''    i = p.fila.criar("Fulana de Tal", "Já saiu o alvará?")["id"]
    e = esperar(p, i, FIM); assert e["etapa"] == "escolher" and not (K.PEDIDOS / i / "resultado.json").exists(), e   # um só processo: ainda assim nada é baixado sem a pessoa escolher
    p.fila.escolher(i, N1); e = esperar(p, i, ("pronto", "falhou")); assert e["etapa"] == "pronto", e
'''),
    ('''N1[:8] + "00" + N1[10:]}]}, "a")''', '''N1[:8] + "00" + N1[10:]}]}, "a", ["infinitum"])'''),
    ('''def test_rotina_movimentacoes(p):''', '''def test_escolhe_entre_todos_os_processos_da_pessoa(p):
    """Número digitado: acha o dono, lista todos os processos dele e só baixa o escolhido."""
    cand = lambda n, c="Maria Silva", o="infinitum": {"processo": n, "cliente": c, "encontrado_em": [o]}
    fora = cnj(8, j=8, tr=26); resp(localizar={"estado": "escolher", "candidatos": [cand(N1), cand(N2), cand(fora)]})
    i = p.fila.criar(N1, "status")["id"]; e = esperar(p, i, FIM); ped = K.ler_json(K.PEDIDOS / i / "pedido.json")
    assert e["etapa"] == "escolher" and e["processos"] == [] and ped["numero"] == N1 and ped["usar_astrea"] and ped["usar_infinitum"], e
    assert [(c["processo"], c["digitado"], c["atende"]) for c in e["candidatos"]][:2] == [(N1, True, True), (N2, False, True)]
    assert "_baixados" not in K.ler_json(DADOS / "pje.json")
    p.fila.escolher(i, N2); e = esperar(p, i, ("pronto", "falhou")); assert e["etapa"] == "pronto" and e["processos"] == [N2], e
    resp(localizar={"estado": "nao-encontrado", "candidatos": []})   # sem cadastro: consulta o número e diz que faltou a lista
    i = p.fila.criar(N1, "status")["id"]; e = esperar(p, i, FIM); assert e["etapa"] == "pronto" and "não deu para listar" in e["ressalva_busca"], e
    assert p.fila.criar(N1, "status", "liz", "ordem-da-liz")["etapa"] == "baixar"; esperar(p, "ordem-da-liz", FIM)   # ordem de outra skill já traz o processo certo


def test_caixas_mandam_na_busca(p):
    """Desmarcado, o cadastro não é consultado nem aparece."""
    nome = "José da Conceição"; ast = K.DADOS_MOTOR / "astrea_processos.json"
    K.gravar_json(ast, {"gerado_em": "x", "processos": [{"numero": N1, "cliente": nome, "titulo": "José x Loja", "situacao": "Active"}, {"numero": N2, "cliente": nome, "titulo": nome}, {"numero": cnj(9), "cliente": "Outra"}]})
    try:
        p.acao("config", {"usar_infinitum": False})
        for busca in ("jose conceicao", N1):   # só Astrea: o Claude nem é chamado para procurar
            (DADOS / "chamadas.jsonl").unlink(missing_ok=True); i = p.fila.criar(busca, "status")["id"]; e = esperar(p, i, FIM)
            assert e["etapa"] == "escolher" and [c["processo"] for c in e["candidatos"]] == [N1, N2] and e["candidatos"][0]["situacao"] == "Ativo", e
            assert not (DADOS / "chamadas.jsonl").exists() and all(c["encontrado_em"] == ["astrea"] for c in e["candidatos"]); p.fila.cancelar(i)
        ast.unlink(); i = p.fila.criar(nome, "status")["id"]; e = esperar(p, i, FIM); assert e["etapa"] == "falhou" and "Atualizar lista" in e["motivo"] and e["acao"] == "config"
        p.acao("config", {"usar_infinitum": True, "usar_astrea": False})
        resp(localizar={"estado": "escolher", "candidatos": [{"processo": N1, "cliente": nome, "encontrado_em": ["Infinitum", "astrea"]}, {"processo": N2, "cliente": nome, "encontrado_em": ["astrea"]}]})
        i = p.fila.criar(nome, "status")["id"]; e = esperar(p, i, FIM)
        assert [(c["processo"], c["encontrado_em"]) for c in e["candidatos"]] == [(N1, ["infinitum"])] and not (K.PEDIDOS / i / "candidatos_astrea.json").exists(), e; p.fila.cancelar(i)
        p.acao("config", {"usar_infinitum": False}); i = p.fila.criar(nome, "status")["id"]; assert esperar(p, i, FIM)["acao"] == "config"
        i = p.fila.criar(N1, "status")["id"]; assert esperar(p, i, FIM)["etapa"] == "pronto"   # nenhum ligado: pelo número ainda funciona
    finally:
        p.acao("config", {"usar_infinitum": True, "usar_astrea": True}); ast.unlink(missing_ok=True)


def test_rotina_movimentacoes(p):'''),
])
D = '/tmp/ono_v1/testes/test_design.py'
s = open(D, encoding='utf-8').read()
s += '''

def test_caixa_de_busca_responde_na_hora(tela):
    """Desmarcar o Astrea ou o Infinitum muda o aviso do cartão, fica guardado e volta ao estado certo se não guardar."""
    from test_ono import C
    tela.evaluate("ir('config')"); est = lambda: tela.inner_text("#e-busca")
    for i, k in (("#u-astrea", "usar_astrea"), ("#u-infinitum", "usar_infinitum")):
        tela.click(i); tela.wait_for_function("k => E.config[k] === false && !$('#e-busca').textContent.includes(k === 'usar_astrea' ? 'Astrea' : 'Infinitum')", arg=k); assert C.ler()[k] is False
    assert "nenhum" in est().lower()
    for i, k in (("#u-astrea", "usar_astrea"), ("#u-infinitum", "usar_infinitum")):
        tela.click(i); tela.wait_for_function("k => E.config[k] === true", arg=k)
    tela.route("**/api/config", lambda r: r.fulfill(status=400, content_type="application/json", body='{"erro": "x"}'))
    tela.locator("#u-astrea").click(); tela.wait_for_timeout(400); assert tela.is_checked("#u-astrea"); tela.unroute("**/api/config")
'''
open(D, 'w', encoding='utf-8').write(s)
