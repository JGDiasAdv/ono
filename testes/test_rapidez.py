"""Pergunta de andamento não baixa o processo; a conversão nunca fica parada numa folha."""
import time
import pytest
from reportlab.pdfgen import canvas
from test_ono import C, DADOS, FIM, K, N1, esperar, limpo, p, pedidos, pje, resp   # noqa: F401
from ono import andamentos as AN, markdown as M


def andamentos_de(i, p): return AN.do_pedido(i, dict(p.fila.pedidos))[N1]["andamentos"]


def pdf(caminho, folhas):
    c = canvas.Canvas(str(caminho))
    for n in range(1, folhas + 1):
        for l in range(6): c.drawString(40, 800 - l * 15, f"Linha {l} da folha {n}, com texto corrido de uma peça")
        c.showPage()
    c.save(); return caminho


@pytest.mark.parametrize("q,tipo", [
    ("Qual é o status atual do processo?", "movimentacoes"), ("Qual foi a última movimentação e o que ela significa?", "movimentacoes"), ("andamento", "movimentacoes"),
    ("Há audiência ou perícia marcada? Informe data, hora e local ou link.", "movimentacoes"), ("Há prazo em curso para o nosso cliente? Qual e até quando?", "movimentacoes"),
    ("A audiência inicial já foi marcada?", "movimentacoes"), ("já saiu sentença?", "movimentacoes"), ("", "movimentacoes"),
    ("Faça um resumo do processo", "autos"), ("O que diz a contestação?", "autos"), ("Qual o valor dos cálculos?", "autos"), ("o laudo foi favorável?", "autos"), ("resuma a petição inicial", "autos")])
def test_a_pergunta_escolhe_a_pesquisa(q, tipo): assert pedidos.leitura_para(q)["tipo"] == tipo


def test_andamento_sem_baixar_nada_e_depois_o_processo_inteiro(p):
    C.salvar({"usar_infinitum": False, "usar_astrea": False})
    try:
        i = p.acao("pedido", {"busca": N1, "pergunta": "Qual é o status atual do processo?"})["id"]; e = esperar(p, i, FIM)
        assert e["etapa"] == "pronto" and e["tipo"] == "movimentacoes" and e["leu"], e
        assert "_baixados" not in K.ler_json(DADOS / "pje.json") and not (K.PEDIDOS / i / "autos").exists()
        a = andamentos_de(i, p); assert "Expedido alvará" in [m["titulo"] for m in a] and {m["grau"] for m in a} == {"1º grau", "2º grau"}
        p.acao("aprofundar", {"id": i}); e = esperar(p, i, FIM)
        assert e["etapa"] == "pronto" and e["tipo"] == "autos" and (K.PEDIDOS / i / "autos" / N1 / "indice.md").exists() and len(K.ler_json(DADOS / "pje.json")["_baixados"]) == 3
        assert {m["grau"] for m in andamentos_de(i, p)} == {"1º grau", "2º grau"}
        with pytest.raises(ValueError): p.acao("aprofundar", {"id": i})
    finally: C.salvar({"usar_infinitum": True, "usar_astrea": True})


def test_andamentos_aparecem_antes_da_conversao(p, monkeypatch):
    visto = []
    def olha(pdf, saida, avisar, parou):
        i = p.fila.agora["navegador"] or next(v for k, v in p.fila.agora.items() if v and k.startswith("navegador")); visto.append((p.fila.pedidos[i]["etapa"], bool(p.fila.pedidos[i].get("leu")), len(andamentos_de(i, p))))
        return {"documentos": 0, "folhas": 1, "folhas_com_aviso": 0, "nao_baixados": 0}
    monkeypatch.setattr(M, "converter", olha)
    i = p.fila.criar(N1, "resumo", "skill")["id"]; assert esperar(p, i, FIM)["etapa"] == "pronto"
    assert visto and visto[0][0] == "baixar" and visto[0][1] and visto[0][2] >= 4


def test_sem_documento_novo_nao_remonta_nem_converte_de_novo(p, monkeypatch):
    voltas = []; real = M.converter; monkeypatch.setattr(M, "converter", lambda *a: voltas.append(1) or real(*a))
    i = p.fila.criar(N1, "resumo", "skill")["id"]; assert esperar(p, i, FIM)["etapa"] == "pronto"; pdf_ = K.PROCESSOS / f"{N1}.pdf"; antes = pdf_.read_bytes()
    import os; os.utime(pdf_, (1, 1)); p.fila.lidos.clear()   # passou mais de uma hora: volta ao tribunal
    j = p.fila.criar(N1, "resumo", "skill")["id"]; assert esperar(p, j, FIM)["etapa"] == "pronto"
    assert pdf_.read_bytes() == antes and time.time() - pdf_.stat().st_mtime < 60 and len(voltas) == 1
    a, b = ((K.PEDIDOS / x / "autos" / N1) for x in (i, j)); assert (a / "0001.md").read_bytes() == (b / "0001.md").read_bytes() and (a / "indice.md").read_bytes() == (b / "indice.md").read_bytes()
    c = K.ler_json(DADOS / "pje.json"); c["docs"]["primeirograu"].append({**c["docs"]["primeirograu"][0], "id": 4, "idUnicoDocumento": "abc4", "titulo": "Despacho", "data": "2025-07-01T10:00:00"}); K.gravar_json(DADOS / "pje.json", c)
    os.utime(pdf_, (1, 1)); p.fila.lidos.clear(); k = p.fila.criar(N1, "resumo", "skill")["id"]; assert esperar(p, k, FIM)["etapa"] == "pronto"
    assert len(voltas) == 2 and "Despacho" in (K.PEDIDOS / k / "autos" / N1 / "indice.md").read_text(encoding="utf-8")


def test_toda_folha_aparece_na_ordem(tmp_path):
    r = M.converter(pdf(tmp_path / "a.pdf", 95), tmp_path / "s"); assert r["folhas"] == 95 and r["folhas_com_aviso"] == 0
    t = "".join((tmp_path / "s" / f"{i:04d}.md").read_text(encoding="utf-8") for i in range(1, r["documentos"] + 1))
    ordem = [int(l.split()[2]) for l in t.splitlines() if l.startswith("## Folha")]; assert ordem == list(range(1, 96)) and all(f"Linha 5 da folha {n}," in t for n in ordem)


@pytest.mark.parametrize("mal", ["time.sleep(99)", "os._exit(3)"])
def test_folha_que_emperra_nao_segura_o_resto(tmp_path, monkeypatch, mal):
    """O caso de 23/12/2026: a conversão parou em 100 de 266 documentos, com o processador parado."""
    fonte = open(M.__file__, encoding="utf-8").read(); velho = "            t, avisos = _folha(folha, lambda n=n: do_pypdf(n))\n"; assert fonte.count(velho) == 1
    ruim = tmp_path / "markdown_ruim.py"; ruim.write_text(fonte.replace(velho, f"            if n == 37:\n                import time\n                {mal}\n" + velho), encoding="utf-8")
    monkeypatch.setattr(M, "__file__", str(ruim)); monkeypatch.setattr(M, "PRAZO_FOLHA", 2)
    t = time.time(); r = M.converter(pdf(tmp_path / "a.pdf", 60), tmp_path / "s"); assert time.time() - t < 20
    ind = (tmp_path / "s" / "indice.md").read_text(encoding="utf-8"); assert r["folhas_com_aviso"] == 1 and "37: NÃO CONVERTIDA (a folha demorou demais" in ind and "conferir no PDF" in ind
    assert "Linha 0 da folha 38," in (tmp_path / "s" / "0002.md").read_text(encoding="utf-8")


def test_dividir_e_juntar_da_o_mesmo_resultado(tmp_path, monkeypatch):
    import threading
    pdf(tmp_path / "a.pdf", 130); saidas = []
    for k in (1, 5):
        monkeypatch.setattr(M, "LEITORES", k); monkeypatch.setattr(M, "_vagas", threading.BoundedSemaphore(k)); ditos = []
        M.converter(tmp_path / "a.pdf", tmp_path / str(k), ditos.append); saidas.append({f.name: f.read_bytes() for f in (tmp_path / str(k)).glob("*.md")})
        assert all(("5 conversores" in t) == (k == 5) for t in ditos)
    assert saidas[0] == saidas[1] and len(saidas[0]) == 8


def test_muitas_folhas_emperradas_nao_somam_vinte_segundos_cada(tmp_path, monkeypatch):
    fonte = open(M.__file__, encoding="utf-8").read(); velho = "            t, avisos = _folha(folha, lambda n=n: do_pypdf(n))\n"
    ruim = tmp_path / "markdown_ruim.py"; ruim.write_text(fonte.replace(velho, "            if 5 <= n <= 12:\n                import time; time.sleep(99)\n" + velho), encoding="utf-8")
    monkeypatch.setattr(M, "__file__", str(ruim)); monkeypatch.setattr(M, "PRAZO_FOLHA", 3); monkeypatch.setattr(M, "PRAZO_CURTO", 1)
    t = time.time(); r = M.converter(pdf(tmp_path / "a.pdf", 20), tmp_path / "s"); assert r["folhas_com_aviso"] == 8 and time.time() - t < 21


def test_tabela_mantem_as_colunas(tmp_path):
    c = canvas.Canvas(str(tmp_path / "a.pdf"))
    for l in range(12):
        for k, x in enumerate((60, 200, 330, 460)): c.drawString(x, 780 - l * 18, f"{l}{k}0,0{k}" if (l, k) != (3, 1) else "")   # a célula vazia não puxa as outras
    c.showPage(); c.save(); M.converter(tmp_path / "a.pdf", tmp_path / "s"); t = (tmp_path / "s" / "0001.md").read_text(encoding="utf-8"); assert "TABELA" in t
    ls = t.split("```")[1].strip("\n").split("\n"); assert len(ls) == 12
    for k in (2, 3): assert len({l.index(f"{i}{k}0,0{k}") for i, l in enumerate(ls)}) == 1, t


def test_desenhos_que_se_repetem_nao_viram_laco(tmp_path):
    """Uma folha com 40 desenhos que usam a mesma lista de desenhos: olhar um dentro do outro daria milhões de voltas."""
    from pypdf import PdfWriter
    from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject
    w = PdfWriter(clone_from=str(pdf(tmp_path / "a.pdf", 2))); xo = DictionaryObject(); res = DictionaryObject({NameObject("/XObject"): w._add_object(xo)})
    for i in range(40):
        f = DecodedStreamObject(); f.set_data(b"q Q"); f.update({NameObject("/Type"): NameObject("/XObject"), NameObject("/Subtype"): NameObject("/Form"), NameObject("/Resources"): res})
        xo[NameObject(f"/F{i}")] = w._add_object(f)
    w.pages[0]["/Resources"][NameObject("/XObject")] = xo
    w.write(str(tmp_path / "b.pdf")); t = time.time(); r = M.converter(tmp_path / "b.pdf", tmp_path / "s"); assert r["folhas_com_aviso"] == 0 and time.time() - t < 8


def test_cancelar_interrompe_a_conversao(tmp_path):
    t0 = time.time()
    with pytest.raises(M.Interrompida): M.converter(pdf(tmp_path / "a.pdf", 400), tmp_path / "s", parou=lambda: True)
    assert time.time() - t0 < 10


def test_pdf_estragado_vira_erro(tmp_path):
    (tmp_path / "a.pdf").write_bytes(b"%PDF-1.4 nada")
    with pytest.raises(Exception): M.converter(tmp_path / "a.pdf", tmp_path / "s")
