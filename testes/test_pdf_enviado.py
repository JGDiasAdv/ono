"""PDF que a pessoa baixou no site do tribunal: conferir, separar em documentos, responder. PDFs fictícios."""
import io, json, threading, urllib.error, urllib.request
import pytest
from pypdf import PdfReader
from reportlab.pdfgen import canvas
from test_ono import C, CPF, K, N1, N2, T, cnj, esperar, p, limpo, resp   # noqa: F401
from test_tribunais import ate, rede   # noqa: F401
from ono import markdown, recebidos


def pdf(folhas, marcas=()):
    b = io.BytesIO(); c = canvas.Canvas(b)
    for i, ls in enumerate(folhas):
        for m, t in marcas:
            if m == i: c.bookmarkPage(f"m{i}"); c.addOutlineEntry(t, f"m{i}")
        for k, l in enumerate(ls): c.drawString(40, 800 - 16 * k, l)
        c.showPage()
    c.save(); return b.getvalue()


def do_pje(n, extra=()):
    f = lambda i, k, *l: [f"Processo {n}", *l, "texto do documento " * 4, f"ID. {i} - Pág. {k}"]
    return pdf([[f"Processo {n}", "PODER JUDICIÁRIO " * 3], f("abc1234", 1, "Petição"), f("abc1234", 2, *extra), f("def5678", 1, "Sentença"),
                ["SUMÁRIO", "abc1234 02/03/2024 10:00 Petição Inicial", "def5678 01/08/2024 11:30 Sentença"]])


def mandar(b): return recebidos.receber(io.BytesIO(b), len(b))


def test_recebe_e_descobre_o_processo():
    r = mandar(do_pje(N1, [f"apensado ao {N2}"])); assert r["processo"] == N1 and r["folhas"] == 5
    for ruim, erro in ((b"<html>", "não é um PDF"), (b"%PDF-1.4 lixo", "pela metade")):
        with pytest.raises(ValueError, match=erro): mandar(ruim)
    with pytest.raises(ValueError, match="inteiro"): recebidos.receber(io.BytesIO(b"%PDF"), 100)
    assert len(list(recebidos.PASTA.glob("*.pdf"))) == 1 and mandar(pdf([["folha sem numero"]]))["processo"] == ""


def test_separa_os_documentos():
    d = markdown.separar(PdfReader(io.BytesIO(do_pje(N1))))
    assert [(x["titulo"], x.get("id_unico"), x["fls_inicio"], x["fls_fim"]) for x in d][1:3] == [("Petição Inicial", "abc1234", 2, 3), ("Sentença", "def5678", 4, 5)] and d[1]["data"].startswith("02/03/2024")
    d = markdown.separar(PdfReader(io.BytesIO(pdf([["a"]] * 6, [(1, "Petição Inicial - abc1234 - 02/03/2024"), (4, "Ata")]))))
    assert [(x["titulo"], x["fls_inicio"], x["fls_fim"]) for x in d] == [("Capa", 1, 1), ("Petição Inicial - abc1234 - 02/03/2024", 2, 4), ("Ata", 5, 6)] and d[1]["id_unico"] == "abc1234"
    d = markdown.separar(PdfReader(io.BytesIO(pdf([["sem nada"]] * 45)))); assert [(x["fls_inicio"], x["fls_fim"]) for x in d] == [(1, 20), (21, 40), (41, 45)]


def test_pelo_consultar_sem_tocar_no_tribunal(p, rede):
    rede["trt6"] = ("fora", "", True)   # nem parado o tribunal atrapalha
    r = p.acao("pedido", {"busca": "", "pergunta": "q", "pdf": mandar(do_pje(N1))["chave"]}); e = esperar(p, r["id"], ("pronto", "falhou"))
    assert e["etapa"] == "pronto" and e["processos"] == [N1] and "Li o PDF que você enviou" in e["resposta"]["ressalva"]
    res = K.ler_json(K.PEDIDOS / r["id"] / "resultado.json")["consultas"][0]; assert res["origem"] == "pdf-enviado" and res["documentos"] == 3
    assert "enviados" in e["resposta"]["pdfs"][0] and p._do_ono(e["resposta"]["pdfs"][0]).is_file()
    assert "Sentença" in (K.PEDIDOS / r["id"] / "autos" / N1 / "indice.md").read_text(encoding="utf-8")


def test_processo_errado_ou_sem_numero(p, rede):
    with pytest.raises(ValueError, match="Esse PDF é do processo"): p.acao("pedido", {"busca": N2, "pergunta": "q", "pdf": mandar(do_pje(N1))["chave"]})
    s = mandar(pdf([["folha sem numero"]]))["chave"]
    with pytest.raises(ValueError, match="Não achei o número"): p.acao("pedido", {"busca": "Fulana", "pergunta": "q", "pdf": s})
    e = esperar(p, p.acao("pedido", {"busca": N1, "pergunta": "q", "pdf": s})["id"], ("pronto", "falhou")); assert "confira se ele é o certo" in e["resposta"]["ressalva"]
    with pytest.raises(ValueError, match="Envie de novo"): p.acao("pedido", {"busca": N1, "pergunta": "q", "pdf": "../../x"})


def test_no_pedido_que_o_tribunal_recusou(p, rede, monkeypatch):
    from ono import pedidos as P
    def nega(self, *a): raise P.Falha("O site do TRT-6 recusou o acesso do ONO (erro 403)", "repetir")
    monkeypatch.setattr(P.Fila, "pesquisar", nega); i = p.fila.criar(N1, "q", "skill")["id"]; esperar(p, i, ("falhou",))
    with pytest.raises(ValueError, match="Esse PDF é do processo"): p.acao("usar-pdf", {"id": i, "pdf": mandar(do_pje(N2))["chave"]})
    p.acao("usar-pdf", {"id": i, "pdf": mandar(do_pje(N1))["chave"]}); assert esperar(p, i, ("pronto",))["resposta"]["estado"] == "respondido"


def test_envio_pela_tela(p, rede, tmp_path):
    from playwright.sync_api import sync_playwright
    s = p.servidor(0); threading.Thread(target=s.serve_forever, daemon=True).start(); u = f"http://127.0.0.1:{s.server_address[1]}/"
    with pytest.raises(urllib.error.HTTPError): urllib.request.urlopen(urllib.request.Request(u + "api/pdf", b"%PDF", method="POST"))   # sem a chave da janela
    (tmp_path / "autos.pdf").write_bytes(do_pje(N1)); (tmp_path / "x.pdf").write_bytes(b"nada")
    with sync_playwright() as pw:
        g = pw.chromium.launch(channel="chrome").new_page(); g.goto(u); g.wait_for_selector("#abas .on"); g.evaluate("revelar(true); ir('consultar')")
        g.set_input_files("#pdf", tmp_path / "x.pdf"); g.wait_for_selector("#f-pedido .erro:has-text(\'não é um PDF\')")
        g.set_input_files("#pdf", tmp_path / "autos.pdf"); g.wait_for_selector("#pdf-t:text-is(\'PDF, 5 folhas\')")
        assert g.input_value("#busca") == N1; g.fill("#pergunta", "Qual o status?"); g.click("#f-pedido button.on"); g.wait_for_selector("#pdf-t:text-is(\'Usar PDF\')")
        assert g.input_value("#busca") == ""
    s.shutdown(); assert ate(lambda: max(p.fila.pedidos.values(), key=lambda e: e["criado"])["etapa"] == "pronto")
