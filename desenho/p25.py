"""1.5.0: pedidos da Liz (22/12/2026). Quem está na tela passa na frente; a Liz só pede por número; a tela diz de quem é o pedido; a skill devolve a linha do tempo."""
exec(open('/tmp/ono/n/p20.py').read().split("R, B =")[0])
R, B = '/tmp/ono_v1/ono/', '/tmp/ono/interface_107/'
sub(R + 'pedidos.py', [
    ('return min(fila, key=lambda e: e["criado"]) if fila else None', 'return min(fila, key=lambda e: (e["origem"] == "liz", e["criado"])) if fila else None   # quem está na tela passa na frente da Liz'),
    ('''                dias = o.get("dias")
''', '''                if o.get("origem") == "liz" and len(K.numeros(str(busca or ""))) != 1:   # sem número, alguém teria de escolher na tela, e a Liz ficaria esperando
                    raise ValueError("a Liz pede um processo por vez, pelo número")
                dias = o.get("dias")
'''),
])
sub(B + 'ono.js', [
    ("h('span', {class: 'pl mot'}, p.pergunta)", "h('span', {class: 'pl mot'}, p.origem === 'liz' ? 'Pedido da Liz' : p.pergunta)"),
])
sub(R + 'skill/SKILL.md', [
    ('''### Como escrever para a tela
''', '''### Quando quem pediu foi a Liz

Se `origem` em `pedido.json` for `liz`, a resposta não é para uma pessoa ler no ONO: o programa entrega o arquivo à Liz, que preenche o status do processo no card "Precisa de humano". Nesse caso:

- O principal é `linhas`, seguindo a parte **Linha do tempo**, com o `historico` desde o protocolo até a situação de hoje. É o único lugar de onde a Liz tira a etapa e as datas.
- A pesquisa traz só os títulos dos movimentos. Quando a situação de hoje depende do que uma decisão diz (por exemplo, "Decisão" ou "Ata de audiência" sem mais detalhe), pedir uma nova ordem com `tipo` igual a `decisoes` e o menor número de `dias` que alcance esse documento. Não pedir `autos`.
- Se `movimentos` não chegar até o protocolo, começar o `historico` na primeira situação que tem prova e dizer isso em `ressalva`.
- `documento` em cada entrada é o título do movimento ou do documento que prova a mudança.
- `resposta`: uma ou duas frases com a situação de hoje e a data. `secoes`: lista vazia.
- `ressalva`: só o que o atendente precisa saber antes de responder, em frases curtas. Nada de CPF, valores, dado de saúde ou resultado de perícia médica.
- Laudo entregue, sentença ou acórdão recentes, acordo, valores e alvará: `revisar_advogado` igual a `true`.
- Processo que não é trabalhista: `linhas` vazia e, em `resposta`, só o último movimento, com a data.

### Como escrever para a tela
'''),
    ('`origem` é `pessoa`, `liz` ou o nome da skill que pediu.', '`origem` é `pessoa`, `liz` ou o nome da skill que pediu. Se quem pede é a Liz, usar sempre `liz`, com um processo por ordem, `tipo` igual a `movimentacoes` e `dias` igual a 3650 na primeira consulta do processo ou 120 nas seguintes. O programa reconhece a origem e devolve a linha do tempo para o card dela.'),
])
sub(R + '__init__.py', [('1.4.2', '1.5.0')])
f = '/tmp/ono_v1/LEIA-ME.txt'; b = open(f, 'rb').read(); assert b.count(b'1.4.2') == 1; open(f, 'wb').write(b.replace(b'1.4.2', b'1.5.0'))
sub('/tmp/ono_v1/testes/test_ono.py', [('''def test_entradas_ruins(p):
''', '''def ordem_da_liz(i, *ns, **k):
    K.gravar_json(K.ENTRADA / f"{i}.json", {"formato": "ono-ordem/1", "id": i, "origem": "liz", "processos": list(ns), "tipo": "movimentacoes", "pergunta": "status e andamento para a linha do tempo", "dias": 3650, **k})


def test_pedido_da_liz_volta_com_a_linha_do_tempo(p):
    h = [{"data": "2024-03-02", "situacao": "prot", "documento": "Petição Inicial"}, {"data": "2024-08-01", "situacao": "sent", "documento": "Sentença"}]
    resp(linhas=[{"processo": N1, "empresa": "Empresa Exemplo", "historico": h}])
    i = "20261222-142000-liz-0000123"; ordem_da_liz(i, N1)
    fim = time.time() + 15
    while time.time() < fim and i not in p.fila.pedidos: time.sleep(.1)
    assert esperar(p, i, FIM)["etapa"] == "pronto"
    pasta = K.PEDIDOS / i; r, res, ped = (K.ler_json(pasta / f"{n}.json") for n in ("resposta", "resultado", "pedido"))
    assert ped["origem"] == "liz" and K.ler_json(pasta / "estado.json")["etapa"] == "pronto"
    assert r["estado"] == "respondido" and r["id"] == i and r["consultadoEm"] and [x["situacao"] for x in r["linhas"][0]["historico"]] == ["prot", "sent"]
    assert res["consultas"][0]["tipo"] == "movimentacoes" and {"data", "grau", "titulo", "categoria"} <= set(res["consultas"][0]["movimentos"][0])
    print("EXEMPLO", json.dumps(res["consultas"][0]["movimentos"][:2], ensure_ascii=False))
    p.fila.corrigir_linha(i, N1, "concl")   # a correção da pessoa chega à Liz pelo mesmo arquivo
    l = K.ler_json(pasta / "resposta.json")["linhas"][0]; assert l["historico"][-1]["situacao"] == "concl" and l["confirmada"]


def test_pedido_da_liz_que_falha_avisa(p):
    pje(docs={}, movs=[]); i = "20261222-142100-liz-0000456"; ordem_da_liz(i, N2)
    fim = time.time() + 15
    while time.time() < fim and i not in p.fila.pedidos: time.sleep(.1)
    assert esperar(p, i, FIM)["etapa"] == "falhou"
    r = K.ler_json(K.PEDIDOS / i / "resposta.json"); assert r["estado"] == "nao-consegui" and r["motivo"]


def test_pedido_da_liz_recusado(p):
    trf5 = cnj(5, j=4, tr=5)
    ordem_da_liz("liz-nome", processos=[], busca="Maria Silva"); ordem_da_liz("liz-dois", N1, N2); ordem_da_liz("liz-trf5", trf5)
    fim = time.time() + 15
    while time.time() < fim and list(K.ENTRADA.glob("*.json")): time.sleep(.1)
    assert all(K.ler_json(K.FALHAS / f"{n}.motivo.json")["motivo"] for n in ("liz-nome", "liz-dois", "liz-trf5"))


def test_quem_esta_na_tela_passa_na_frente(p):
    f = pedidos.Fila.__new__(pedidos.Fila); f.trava = p.fila.trava
    f.pedidos = {"a": {"etapa": "baixar", "origem": "liz", "criado": "1"}, "b": {"etapa": "baixar", "origem": "pessoa", "criado": "2"}, "c": {"etapa": "baixar", "origem": "liz", "criado": "0"}}
    assert f._proximo(("baixar",))["origem"] == "pessoa"
    f.pedidos["b"]["etapa"] = "pronto"; assert f._proximo(("baixar",))["criado"] == "0"


def test_entradas_ruins(p):
''')])
