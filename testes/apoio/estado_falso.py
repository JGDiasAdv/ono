"""Um estado cheio para olhar as telas: pedidos em todas as etapas, tribunais em todas as situações. Tudo inventado."""
import datetime as dt


def cnj(seq, ano=2024, j=5, tr=6, o=1):
    r = int(f"{seq:07d}{ano}{j}{tr:02d}{o:04d}00")
    return f"{seq:07d}-{98 - r % 97:02d}.{ano}.{j}.{tr:02d}.{o:04d}"


def pedido(i, etapa, nome, n, pergunta, **k):
    c = {"processo": n, "cliente": nome, "parte_contraria": "Loja Exemplo Ltda.", "tribunal": k.pop("trib", ""), "situacao": "Ativo", "encontrado_em": ["infinitum"], "digitado": False, "atende": True}
    return {"id": f"p{i}", "etapa": etapa, "busca": nome, "pergunta": pergunta, "criado": k.pop("criado", f"2026-12-30T0{9 - i % 8}:12:00"), "processos": [n], "candidatos": [c], "andamento": "", "espera": None, "leu": "",
            "motivo": "", "acao": "", "origem": "pessoa", "tipo": "", "resposta": None, "ressalva_busca": "", "dispensado": False, "falta_astrea": False, "tentativas": 0, **k}


def resposta(t, n, secoes=True, **k):
    return {"resposta": t, "fontes": [{"processo": n, "documento": "Despacho", "id": "a1b2", "data": "15/12/2026", "folha": "212"}, {"processo": n, "documento": "Ata de audiência", "id": "", "data": "02/10/2026", "folha": "180"}],
            "secoes": [{"titulo": "Audiências", "itens": [{"rotulo": "Próxima", "texto": "Designada audiência de instrução para 12/02/2027, às 9h40.", "fonte": "Despacho de 15/12/2026"}]}] if secoes else [],
            "linhas": [{"processo": n, "empresa": "Loja Exemplo Ltda.", "audiencia": "conv", "pericia": [], "momento": "antes", "recuperacao": "nao", "suspenso": False,
                        "historico": [{"data": "2025-08-12", "situacao": "prot"}, {"data": "2026-10-02", "situacao": "audm"}]}], "pdfs": [], "consultas": {n: {"em": "2026-12-30T08:55:00"}}, "ressalva": "", "consultadoEm": "2026-12-30T08:55:00", **k}


def encher(e, etapa="pronto"):
    """Recebe o estado de verdade, vazio, e devolve cheio. `etapa` é a do pedido que está na mesa."""
    a, b, c, d, f, g = cnj(111), cnj(222, j=8, tr=17), cnj(333), cnj(444, tr=2), cnj(555, j=4, tr=4), cnj(666, j=8, tr=26)
    vez = {"localizar": {"andamento": "Procurando os processos da pessoa no Infinitum"}, "baixar": {"andamento": "Baixando os autos: documento 4 de 9"}, "responder": {"andamento": "O Claude está lendo o processo", "leu": ""},
           "escolher": {"processos": []}, "pronto": {"resposta": resposta("Sim. Há audiência de instrução marcada para 12/02/2027, às 9h40, na 3ª Vara do Trabalho do Recife.", c)}}[etapa]
    e["pedidos"] = [pedido(1, etapa, "CARLA MODELO LIMA", c, "Tem audiência marcada?", trib="3ª Vara do Trabalho do Recife", **vez),
                    pedido(2, "pronto", "ANA EXEMPLO DE SOUZA", a, "Saiu a sentença?", resposta=resposta("Sim. A sentença saiu em 03/12/2026 e foi procedente em parte.", a)),
                    pedido(3, "pronto", "BRUNO AMOSTRA ROCHA", b, "Qual foi a última movimentação?", resposta=resposta("Os autos foram conclusos para despacho em 18/12/2026.", b, False)),
                    pedido(4, "baixar", "DANIEL FICTÍCIO PRADO", d, "O alvará já saiu?", espera={"texto": "TRT-2 em manutenção", "sites": ["TRT2"]}),
                    pedido(5, "localizar", "ELISA TESTE MOURA", f, "Tem prazo aberto?"),
                    pedido(6, "falhou", "FÁBIO EXEMPLO NUNES", g, "Qual foi a última decisão?", motivo="O tribunal recusou a consulta. Isso não é “sem novidade”: o ONO não conseguiu ver o processo.", parou_em="baixar"),
                    pedido(7, "pronto", "GABRIELA MOSTRA DIAS", cnj(777), "Qual é o status atual do processo?", criado="2026-11-18T10:00:00", resposta=resposta("O processo está concluso para sentença.", cnj(777), False)),
                    pedido(8, "cancelado", "HUGO MODELO REIS", cnj(888, tr=15), "Resumo", criado="2026-11-03T10:00:00", motivo="Cancelado por você.")]
    if etapa == "escolher":
        x = e["pedidos"][0]; x["candidatos"] = [dict(x["candidatos"][0], processo=cnj(n), situacao=s) for n, s in ((333, "Ativo"), (334, ""), (335, "Arquivado"))]
    viva = etapa in ("localizar", "baixar", "responder")
    e["agora"].update(pedidos=["p1"] if viva else [], rodando="x" if viva else "")
    if viva: e["agora"]["navegadores"][0].update(rodando=True, usando=True)
    q = lambda i, t, cena, **k: {"id": i, "quem": "navegador", "texto": t, "cena": cena, "sobre": "Carla Modelo Lima", "falha": False, "parte": None, "quando": f"2026-12-30T08:5{i % 10}:00", **k}  # noqa: E731
    e["vivo"] = {"ativas": [q(7, "Baixando os autos: documento 4 de 9", "docs", parte=.44)] if viva else [],
                 "recentes": [q(1, "Entrando no PJe do TRT-6", "entrar"), q(2, "Código do autenticador aceito", "entrar"), q(3, "Abrindo o processo", "ler"), q(4, "2º grau: não entrei nesta parte", "ler", falha=True), q(5, "Lendo os andamentos", "ler"), q(6, "Preparando os documentos", "docs")]}
    for x in e["tribunais"]["lista"]:
        s = {"TRT2": "manutencao", "TJBA-1G": "fora", "TRT15": "recusa"}.get(x["id"], "ok")
        x.update(estado=s, em="2026-12-30T08:40:00", desde="2026-12-30T07:10:00", como="Conferido", diz={"manutencao": "Sistema em manutenção programada", "fora": "o site não respondeu"}.get(s, ""))
    e["tribunais"].update(em="2026-12-30T08:40:00", conferindo=False, sem_internet=False)
    e["tribunais"]["uso"]["lista"] = [{"id": "TRT6", "nome": "TRT-6", "total": 42}, {"id": "TJPE", "nome": "TJPE", "total": 11}]
    r = lambda i, nome, t, s, x="": {"id": i, "nome": nome, "titulo": t, "estado": s, "texto": x, "quando": "2026-12-30 08:30:00", "arquivos": ["C:\\ONO\\Pautas\\pauta.xlsx"] if s == "pronta" else []}  # noqa: E731
    e["rotinas"] = [r("r1", "pauta", "Pauta de 30/12 a 06/01", "pronta", "Pronto."), r("r2", "movimentacoes", "Movimentações de 3 processos", "rodando", "Lendo o processo 2 de 3"), r("r3", "eproc", "Processos do eproc", "falhou", "O eproc do TJRS recusou a senha."),
                    r("r4", "novidades", "Novidades por cliente", "fila", "Esperando a vez"), r("r5", "audiencias", "Audiências de 2 processos", "espera", "Esperando o TRT-2 voltar")]
    return e
