"""Tela do processo: os andamentos do tribunal chegam inteiros, com frase curta, e nada some sem a pessoa saber. Os títulos são de exemplo, sem dado real."""
import json, math, threading, urllib.error, urllib.request
import pytest
from playwright.sync_api import sync_playwright
from test_ono import C, CPF, K, N1, N2, painel
from ono import andamentos as M

G1, G2 = "1º grau", "2º grau"


def mov(data, titulo, grau=G1, **k): return {"data": data if "T" in data else data + "T10:00:00", "titulo": titulo, "grau": grau, **k}


def consulta(n, em, movs, **k): return {"processo": n, "consultado_em": em, "situacao": "ok", "movimentos": movs, **k}


@pytest.fixture
def pasta():
    feitos = []
    def cria(ident, *consultas):
        d = K.PEDIDOS / ident; d.mkdir(parents=True, exist_ok=True); K.gravar_json(d / "resultado.json", {"consultas": list(consultas)}); feitos.append(d)
        return ident, {"id": ident, "processos": [c["processo"] for c in consultas]}
    yield cria
    import shutil
    for d in feitos: shutil.rmtree(d, ignore_errors=True)


def novas(r, n=N1): return [m["titulo"] for m in r[n]["andamentos"] if m.get("nova")]


def test_nova_e_so_o_que_surgiu_depois_da_consulta_anterior(pasta):
    a = [mov("2026-01-05", "Distribuído por sorteio"), mov("2026-02-01", "Despacho")]
    ps = dict([pasta("a1", consulta(N1, "2026-02-02T09:00:00", a)), pasta("a2", consulta(N1, "2026-03-02T09:00:00", [*a, mov("2026-02-01T18:00:00", "Sentença"), mov("2026-01-02", "Certidão antiga que faltava"), mov("2026-02-10", "Acórdão", G2)]))])
    r = M.do_pedido("a2", ps)
    assert novas(r) == ["Sentença"] and r[N1]["comparado_com"] == "2026-02-02T09:00:00"   # mais velha que a última vista, ou de grau nunca lido, não é novidade
    assert novas(M.do_pedido("a1", ps)) == [] and M.do_pedido("a1", ps)[N1]["comparado_com"] == ""   # a primeira consulta não tem com o que comparar


def test_falha_ou_outro_portal_nao_serve_de_comparacao(pasta):
    a = [mov("2026-01-05", "Despacho")]
    ps = dict([pasta("b1", {**consulta(N1, "2026-01-06T09:00:00", a), "situacao": "falhou"}), pasta("b2", consulta(N1, "2026-01-07T09:00:00", a, onde="jus.br")), pasta("b3", consulta(N1, "2026-01-08T09:00:00", [*a, mov("2026-01-07", "Sentença")]))])
    assert M.do_pedido("b3", ps)[N1]["comparado_com"] == "" and not novas(M.do_pedido("b3", ps))


def test_pesquisa_extra_menor_nao_encurta_a_lista(pasta):
    ps = dict([pasta("c1", consulta(N1, "2026-01-06T09:00:00", [mov("2026-01-05", "A"), mov("2026-01-06", "B")]), consulta(N1, "2026-01-06T09:05:00", [mov("2026-01-06", "B")]))])
    assert len(M.do_pedido("c1", ps)[N1]["andamentos"]) == 2
    with pytest.raises(ValueError): M.do_pedido("../c1", ps)


TODOS = [mov("2025-08-12", "Distribuído por sorteio"), mov("2025-08-20", "Audiência una designada (07/10/2025 09:20 SALA 1)"), mov("2025-08-21", "Expedido(a) notificação a(o) VIACAO EXEMPLO LTDA"),
         mov("2025-08-21T10:01:00", "Expedido(a) intimação a(o) ANA SOUZA"), mov("2025-08-25", "Publicado(a) o(a) intimação em 25/08/2025"), mov("2025-10-29", "Decorrido o prazo de VIACAO EXEMPLO LTDA em 28/10/2025"),
         mov("2025-11-06", "Proferido despacho de mero expediente"), mov("2025-11-06T10:01:00", "Despacho", documento=True, id_unico="abc1"), mov("2025-12-01", "Decorrido o prazo de UNIÃO FEDERAL em 30/11/2025"),
         mov("2026-01-10", "Expedido(a) intimação a(o) FULANO PERITO"), mov("2026-02-01", "Juntada a petição de Manifestação sobre o laudo"), mov("2026-03-01", "Andamento que ninguém conhece"),
         mov("2026-04-01", "Decorrido o prazo de ANA SOUZA em 31/03/2026"), mov("2026-06-01", "Sentença", documento=True), mov("2026-09-15", "Acórdão", G2, documento=True)]


@pytest.fixture(scope="module")
def pag():
    C.salvar({"cpf": CPF}); C.guardar_senha("senha-de-teste")
    x = painel.Painel(); s = x.servidor(0); threading.Thread(target=s.serve_forever, daemon=True).start()
    with sync_playwright() as pw:
        b = pw.chromium.launch(channel="chrome"); g = b.new_context(reduced_motion="reduce", viewport={"width": 840, "height": 762}).new_page()
        g.erros = []; g.on("pageerror", lambda e: g.erros.append(str(e)))
        g.goto(f"http://127.0.0.1:{s.server_address[1]}/"); g.wait_for_selector("#abas .on"); g.evaluate("setInterval = 0; atualizar = async () => {}; revelar(true)"); g.painel = x
        g.wait_for_function("!document.body.classList.contains('abrindo')")
        yield g
        b.close()
    s.shutdown()


def frases(pag, movs, cli="Ana Souza", emp="Viação Exemplo Ltda"):
    return pag.evaluate("([m, c, e]) => Mov.arrumar(m, c, e).map(o => [o.peso, o.titulo, o.det, o.orig.length])", [movs, cli, emp])


def test_nenhum_andamento_some(pag):
    r = frases(pag, TODOS); assert sum(x[3] for x in r) == len(TODOS)
    t = {x[1]: x for x in r}
    assert t["Andamento que ninguém conhece"][0] == 2 and t["Despacho do juiz"][3] == 2 and t["Audiência una marcada"][2] == "para 07/10/2025 às 9h20"
    assert t["Intimação para o nosso cliente"][2:] == ["publicada em 25/08/2025", 3] and t["Acabou um prazo do nosso cliente"][0] == 2
    assert "Manifestação sobre o laudo" in t and "Laudo do perito entregue" not in t   # falar do laudo não é entregar o laudo


def test_anexo_nao_vira_decisao_do_processo(pag, pasta):
    """Achado em andamentos de verdade: a parte junta sentença e alvará de outro processo como prova, no mesmo segundo da petição."""
    t = "2026-02-01T10:00:00"; ms = [mov(t, "CONTESTAÇÃO ACME", documento=True, id=1), mov(t, "SENTENÇA 0000001-11.2020.5.06.0001", documento=True, id=2, anexo_de=1), mov(t, "Laudo Pericial 3", documento=True, id=3, anexo_de=1), mov("2026-02-01T10:00:20", "Juntada a petição de Contestação", id=4)]
    velho = [{k: v for k, v in m.items() if k != "anexo_de"} for m in ms]   # pedido guardado antes desta versão
    for i, x in (("g1", ms), ("g2", velho)):
        r = M.do_pedido(i, dict([pasta(i, consulta(N1, "2026-03-01T09:00:00", x))]))[N1]["andamentos"]
        assert [bool(m.get("anexo")) for m in r] == [False, True, True, False]
        assert frases(pag, r) == [[3, "Contestação", "CONTESTAÇÃO ACME", 4]]
    junto = [mov(t, "Decisão", documento=True), mov(t, "Intimação", documento=True), mov(t, "Certidão de Trânsito em Julgado", documento=True)]
    assert not any(m.get("anexo") for m in M.do_pedido("g3", dict([pasta("g3", consulta(N1, "2026-03-01T09:00:00", junto))]))[N1]["andamentos"])


CASOS = [
    ("Julgado(s) procedente(s) em parte o(s) pedido(s) (Ação Trabalhista - Rito Ordinário (985) / ) de FULANA", 1, "Sentença", "Procedente em parte"),
    ("Julgado(s) improcedente(s) o(s) pedido(s) ( / Embargos à Execução) de ACME", 1, "Decisão sobre Embargos à Execução", "Improcedente"),
    ("Conhecido o recurso de ACME LTDA - CNPJ: 00.000.000/0001-00 e provido em parte", 1, "Recurso julgado", "de ACME LTDA: aceito em parte"),
    ("Conhecido o recurso de FULANA - CPF: 000.000.000-00 e não provido", 1, "Recurso julgado", "de FULANA: negado"),
    ("Não admitido o Recurso de Revista de ACME LTDA", 1, "Recurso de Revista não admitido", "de ACME LTDA"),
    ("Recebido(s) o(s) Agravo de Petição de ACME LTDA sem efeito suspensivo", 2, "Agravo de Petição admitido", "de ACME LTDA"),
    ("Não recebido(s) o(s) Recurso Ordinário de ACME LTDA", 2, "Recurso Ordinário não admitido", "de ACME LTDA"),
    ("Não acolhidos os Embargos de Declaração de ACME LTDA - CNPJ: 00.000.000/0001-00", 1, "Embargos de declaração negados", "de ACME LTDA"),
    ("Acolhidos em parte os Embargos de Declaração de FULANA", 1, "Embargos de declaração aceitos em parte", "de FULANA"),
    ("Não concedida a tutela provisória de urgência antecipada incidente de FULANA", 1, "Tutela de urgência negada", ""),
    ("Transitado em julgado em 04/12/2026", 1, "Trânsito em julgado", "em 04/12/2026"),
    ("Conclusos os autos para julgamento Proferir sentença a JUIZ", 1, "Foi para o juiz dar a sentença", ""),
    ("Conclusos os autos para julgamento (relatar) a JUIZ", 2, "Foi para o relator", ""),
    ("Conclusos os autos para julgamento dos Embargos de Declaração a JUIZ", 2, "Foi para o juiz decidir os embargos", ""),
    ("Conclusos os autos para decisão de admissibilidade do recurso a JUIZ", 2, "Foi para o juiz decidir", "admissibilidade do recurso"),
    ("Conclusos os autos para despacho (genérica) a JUIZ", 0, "andamento interno", ""),
    ("Incluído em pauta o processo para 18/11/2026 09:00 ()", 2, "Julgamento marcado", "para 18/11/2026 às 9h"),
    ("Audiência de encerramento de instrução cancelada (02/03/2026 10:30 Sala)", 2, "Audiência de encerramento de instrução cancelada", "seria em 02/03/2026 às 10h30"),
    ("Remetidos os autos para Tribunal Superior do Trabalho para processar recurso", 2, "Processo enviado ao TST", "para julgar o recurso"),
    ("Devolvido o mandado pelo Oficial de Justiça (cumprido com finalidade não atingida)", 2, "Mandado devolvido", "cumprido com finalidade não atingida"),
    ("Publicado(a) o(a) acórdão em 19/11/2026", 2, "Acórdão publicado", "pode abrir prazo"),
    ("Arquivados os autos provisoriamente", 1, "Arquivado provisoriamente", ""),
]


@pytest.mark.parametrize("titulo,peso,frase,detalhe", CASOS, ids=[c[2] for c in CASOS])
def test_frase_do_andamento(pag, titulo, peso, frase, detalhe): assert frases(pag, [mov("2026-12-01", titulo)]) == [[peso, frase, detalhe, 1]]


def test_decisao_e_resultado_sao_um_fato_so(pag):
    d = "2026-06-11T09:0"
    ms = [mov(d + "0:00", "Sentença", documento=True), mov(d + "0:00", "Arbitradas e não dispensadas as custas processuais no valor de R$ 100,00"), mov(d + "0:00", "Concedida a gratuidade da justiça a ANA SOUZA"), mov(d + "0:00", "Julgado(s) procedente(s) o(s) pedido(s) (Ação Trabalhista (985)/ ) de ANA SOUZA")]
    (peso, titulo, det, n), = frases(pag, ms); assert (peso, titulo, n) == (1, "Sentença", 4) and det.startswith("Procedente") and "Justiça gratuita concedida" in det and "R$ 100,00" in det
    assert frases(pag, [mov(d + "0:00", "Decisão", documento=True), mov(d + "0:00", "Não concedida a tutela provisória de urgência antecipada incidente de ANA")]) == [[1, "Tutela de urgência negada", "", 2]]


def test_peca_repetida_no_segundo_grau_aparece_uma_vez(pag):
    ms = [mov("2026-06-11", "Agravo de Petição", documento=True, id_unico="a1"), mov("2026-06-11", "Agravo de Petição", G2, documento=True, id_unico="a1")]
    assert [x[3] for x in frases(pag, ms)] == [2]


def doc(titulo, polo="", papel="", assinou="", grau=G1, dia="2026-05-01", **k):
    return mov(dia, titulo, grau, documento=True, **{c: v for c, v in (("polo", polo), ("papel", papel), ("assinou", assinou)) if v}, **k)


def test_quem_juntou_vem_do_tribunal_e_nao_do_polo_do_recurso():
    p = M._partes([doc("Manifestação", "ativo", "", "ADV UM"), doc("Manifestação", "passivo", "", "ADV DOIS"), doc("Laudo", "Perito", "Perito"), doc("Decisão", "Servidor", "Magistrado", "JUIZ"),
                   doc("Agravo", "ativo", "", "ADV DOIS", G2), doc("Contraminuta", "passivo", "", "OUTRO", G2), doc("Petição", "", "Terceiro Interessado"), doc("Manifestação"), doc("Contestação"), doc("Réplica")], N1)
    # no 2º grau, "polo ativo" é quem recorreu: aqui, a empresa, reconhecida pelo advogado
    assert {i: v[0] for i, v in p.items()} == {0: "Reclamante", 1: "Reclamada", 2: "Perito", 4: "Reclamada", 5: "Recorrido", 6: "Terceiro", 8: "Reclamada", 9: "Reclamante"}
    assert [i for i, v in p.items() if v[1]] == [8, 9]   # deduzido só pelo tipo da peça
    assert M._partes([doc("Contestação")], "0000001-11.2025.8.17.0001")[0] == ("Réu", True)


def test_motor_guarda_quem_juntou():
    import sys
    sys.path.insert(0, str(K.APP / "motor") if hasattr(K, "APP") else str(__import__("pathlib").Path(M.__file__).parent / "motor"))
    import consultar_movimentacoes as cm
    a, b = cm.itens_timeline([{"id": 1, "titulo": "Manifestação", "data": "2026-05-01T10:00:00", "documento": True, "tipoPolo": "passivo", "participacaoProcesso": "Reclamada", "nomeSignatario": "ADV DOIS"},
                              {"id": 2, "titulo": "Conclusos", "data": "2026-05-01T10:00:00", "documento": False, "tipoPolo": "movimento", "nomeResponsavel": "interno"}])
    assert (a["polo"], a["papel"], a["assinou"]) == ("passivo", "Reclamada", "ADV DOIS") and "polo" not in b and "assinou" not in b


def test_tela_diz_quem_juntou(pag):
    r = pag.evaluate("""ms => { const r = movimentacoes(ms, 'Ana', 'Viação', ''); return [...r.querySelectorAll('.it')].map(x => [x.querySelector('.tx b').textContent, (x.querySelector('.qm') || {}).textContent || '']); }""",
                     [doc("Manifestação", dia="2026-05-04", parte="Reclamada"), doc("Réplica", dia="2026-05-03", parte="Reclamante", pelo_tipo=True), doc("Manifestação", dia="2026-05-02"), doc("Despacho", dia="2026-05-01")])
    assert r == [["Manifestação", "Reclamada"], ["Réplica", "Reclamante"], ["Manifestação", "parte não informada"], ["Despacho do juiz", ""]]


@pytest.mark.parametrize("texto,frase", [("Audiência de conciliação (execução) por videoconferência designada (02/03/2026 10:30 SALA)", "Audiência de conciliação (execução) marcada"),
                                         ("Audiência una (rito sumaríssimo) realizada (02/03/2026 10:30 SALA)", "Audiência una (rito sumaríssimo) realizada"),
                                         ("Audiência instrução designada (02/03/2026 10:30 SALA)", "Audiência de instrução marcada"), ("Audiência designada (02/03/2026 10:30)", "Audiência (tipo não informado) marcada")])
def test_audiencia_sempre_diz_o_tipo(pag, texto, frase): assert frases(pag, [mov("2026-02-01", texto)])[0][1] == frase


def test_ata_diz_o_tipo_da_audiencia_do_dia(pag):
    assert frases(pag, [mov("2026-02-01", "Audiência inicial realizada (01/02/2026 10:30 SALA)"), mov("2026-02-01T11:00:00", "Ata da Audiência", documento=True)])[0][1] == "Ata da audiência inicial"


def test_na_duvida_o_prazo_aparece(pag):
    """Só vai para a rotina o que é da outra parte com certeza."""
    t = {x[1]: x for x in frases(pag, TODOS)}
    assert t["prazo da outra parte encerrado"][0] == 0 and t["Acabou um prazo"][:3] == [2, "Acabou um prazo", "UNIÃO FEDERAL"] and t["Intimação"][:3] == [2, "Intimação", "FULANO PERITO"]
    assert all(x[0] for x in frases(pag, TODOS, "", "") if "razo" in x[1] or "ntima" in x[1])   # sem saber quem é o cliente, nada de prazo é recolhido
    assert frases(pag, [mov("2026-01-01", "Decorrido o prazo de MARIA SOUZA LIMA em 01/01/2026")], "Ana Souza", "João Souza")[0][0] == 2   # sobrenome comum não basta


def pedido(ident, procs, linhas=()):
    return {"id": ident, "etapa": "pronto", "busca": "Ana", "pergunta": "Status?", "criado": "2026-12-22T12:40:00", "processos": procs, "ressalva_busca": "",
            "candidatos": [{"processo": n, "cliente": "Ana Souza", "parte_contraria": "Viação Exemplo Ltda", "situacao": "", "encontrado_em": []} for n in procs],
            "resposta": {"resposta": "Saiu a decisão.", "consultadoEm": "2026-12-22T12:40:00", "fontes": [], "pdfs": [], "secoes": [], "linhas": list(linhas)}}


def poe(pag, p, tema=""):
    pag.evaluate("([p, t]) => { aplicarTema(t); ir('consultar'); $$('.foto').forEach(e => e.remove()); const e = cartaoPedido(p, false); e.classList.add('foto'); $('section:not([hidden])').prepend(e); }", [p, tema])


LINHA = {"processo": N1, "empresa": "Viação Exemplo Ltda", "audiencia": "una", "pericia": [], "momento": "indef", "recuperacao": "nao", "historico": [{"data": "2025-08-12", "situacao": "prot"}, {"data": "2026-09-15", "situacao": "acord"}]}


@pytest.mark.parametrize("tema", ["", "editorial-claro", "editorial-escuro", "jg-claro", "jg-escuro"])
def test_tela_do_processo(pag, pasta, tema):
    i, e = pasta("d1", consulta(N1, "2026-12-22T12:40:00", TODOS)); pag.painel.fila.pedidos[i] = {**pedido(i, [N1]), **e}
    try:
        pag.evaluate("andamentos.clear(); vistos.clear()"); poe(pag, pedido(i, [N1], [LINHA]), tema); pag.wait_for_selector(".foto .mv")
        vis = lambda: pag.evaluate("$$('.foto .it').filter(x => !x.hidden).length"); assert vis() == 8
        medida = pag.evaluate("""() => { const e = [], R = x => x.getBoundingClientRect(), q = (x, p) => parseFloat(getComputedStyle(x)[p]);
          $$('.foto :is(.it .mi,.it em,.pl,.pl>b,.selo)').filter(x => x.checkVisibility() && !x.closest('.sv')).forEach(x => { if (Math.abs(q(x, 'borderTopLeftRadius') - R(x).height / 2) > .06) e.push('raio ' + x.className + x.textContent); });
          const l = $$('.foto .it:not([hidden]) .tx').map(x => R(x).left); if (Math.max(...l) - Math.min(...l) > .06) e.push('texto torto');
          const pe = $('.foto').querySelectorAll('*'); pe.forEach(x => { if (x.checkVisibility() && [...x.childNodes].some(n => n.nodeType === 3 && n.data.trim()) && q(x, 'fontSize') < 11) e.push('letra pequena: ' + x.textContent); });
          if ($('.foto').scrollWidth > $('.foto').clientWidth) e.push('cartão vaza'); return e; }""")
        assert not medida, medida
        pag.click(".foto .mais"); assert vis() > 8
        pag.click(".foto .mv-f [data-f=dec]"); assert vis() == 3
        poe(pag, pedido(i, [N1], [LINHA]), tema); pag.wait_for_selector(".foto .mv"); assert vis() == 3   # o cartão refeito guarda o filtro
        pag.click(".foto .mv-f [data-f=tudo]")   # os trechos abrem com movimento: espera assentar
        pag.wait_for_function("n => $$('.foto .mv-o li').filter(x => x.checkVisibility() && x.getBoundingClientRect().height > 0).length === n", arg=len(TODOS), timeout=5000)
        assert not pag.erros
    finally: pag.painel.fila.pedidos.pop(i)


def test_varios_processos_abrem_no_lugar(pag, pasta):
    i, e = pasta("e1", consulta(N1, "2026-12-22T12:40:00", TODOS)); pag.painel.fila.pedidos[i] = {**pedido(i, [N1, N2]), **e}
    try:
        p = pedido(i, [N1, N2], [LINHA]); p["resposta"]["consultas"] = {N2: {"em": "2026-12-22T12:40:00", "falhou": "O tribunal não respondeu."}}
        poe(pag, p); assert pag.locator(".foto .pz").count() == 2 and pag.locator(".foto .mv").count() == 0
        pag.locator(".foto .pz>summary").first.click(); pag.wait_for_selector(".foto .mv")
        pag.locator(".foto .pz>summary").nth(1).click(); pag.locator('.foto .pz-c', has_text='O tribunal não respondeu.').wait_for()
        assert "Não consegui consultar" in pag.inner_text(".foto") and not pag.erros
    finally: pag.painel.fila.pedidos.pop(i)


def test_titulo_do_tribunal_nunca_vira_codigo(pag, pasta):
    i, e = pasta("f1", consulta(N1, "2026-12-22T12:40:00", [mov("2026-01-01", "<img src=x onerror=\"window.furo=1\">")])); pag.painel.fila.pedidos[i] = {**pedido(i, [N1]), **e}
    try:
        poe(pag, pedido(i, [N1])); pag.wait_for_selector(".foto .mv"); assert pag.locator(".foto .mv img").count() == 0 and "<img" in pag.inner_text(".foto .mv") and pag.evaluate("window.furo") is None
    finally: pag.painel.fila.pedidos.pop(i)


def test_rota_pede_a_chave(pag):
    with pytest.raises(urllib.error.HTTPError) as x: urllib.request.urlopen(pag.url + "api/andamentos?id=x")
    assert x.value.code in (401, 403)
