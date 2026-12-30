"""1.12.1: o jus.br como outra porta. Nada aqui acessa o portal, o PJe nem senha de verdade."""
import io, json, re
import pytest
from playwright.sync_api import sync_playwright
from test_ono import C, CPF, K, T, cnj, p, limpo, pedidos, resp   # noqa: F401
from test_portais import S1, P1, _fila, _linha
from jusbr_falso import Jusbr, tramitacao

R1, R2, E1 = cnj(70, j=8, tr=16, o=1), cnj(71, j=8, tr=16, o=0), cnj(72, j=8, tr=10, o=1)
PUB = "PUBLICO"


def _pdf(txt, folhas=1):
    from reportlab.pdfgen import canvas
    b = io.BytesIO(); c = canvas.Canvas(b)
    for i in range(folhas): c.drawString(50, 700, f"{txt} folha {i + 1} com texto suficiente para a leitura"); c.showPage()
    c.save(); return b.getvalue()


@pytest.fixture()
def jus(tmp_path, monkeypatch):
    """Roda o script inteiro, com navegador de verdade, contra o portal de mentira."""
    import baixar_processo as bp, consulta_jusbr as jb, consulta_pje2 as c2, consultar_movimentacoes as cm, navegador, robo_pauta as rp
    C.salvar({"cpf": CPF}); abertos = []; monkeypatch.setattr(cm, "SAIDA", str(tmp_path / "mov")); monkeypatch.setattr(bp, "SAIDA", str(tmp_path / "proc")); monkeypatch.setattr(jb.time, "sleep", lambda s: None)
    monkeypatch.setattr(rp, "abrir_contexto", lambda pw, cfg, visivel=None, **k: navegador.abrir(pw, tmp_path / "perfil")); monkeypatch.setattr(rp, "obter_senha", lambda c: "x")

    def rodar(n, modo="", pje=True, **k):
        s = Jusbr(**k); abertos.append(s); v = {"pje": 0, "fala": [], "s": s}
        monkeypatch.setattr(jb, "PORTAL", s.base); monkeypatch.setattr(jb, "API", s.base + "/api/v2"); monkeypatch.setattr(rp, "log", v["fala"].append)

        def entrar(page, login, url, base):
            v["pje"] += 1; login.motivo = "" if pje else "a senha foi recusada"
            if pje == "entra": s.logado = True
            return bool(pje)
        monkeypatch.setattr(c2, "entrar", entrar); monkeypatch.setattr("sys.argv", ["x", n, *([modo] if modo else [])]); jb.main()
        v["r"] = json.loads((tmp_path / "mov" / "_ultima_consulta.json").read_text("utf-8"))[n]
        return v
    yield rodar
    for s in abertos: s.fechar()


def test_jusbr_le_os_graus_sem_digitar_senha_e_sem_guardar_cpf(jus):
    ts = [tramitacao(R1, [("2026-02-01T10:00:00", "Juntada de petição"), ("2026-11-05T09:00:00", "Sentença registrada")]), tramitacao(R1, [("2026-12-10T09:00:00", "Conclusos ao relator")], grau="G2", origem="2")]
    v = jus(R1, processos={R1: ts}, vencida=1); r = v["r"]
    assert [(l["data"][:10], l["grau"], l["titulo"]) for l in r["linhas"]] == [("2026-02-01", "1º grau", "Juntada de petição"), ("2026-11-05", "1º grau", "Sentença registrada"), ("2026-12-10", "2º grau", "Conclusos ao relator")]
    assert r["onde"] == "jus.br" and r["mais_nova"] == "2026-12-10" and r["capas"][0]["orgao"] == "2ª Vara Cível" and v["pje"] == 0 and v["s"].sem_ficha == 0
    assert "11111111111" not in json.dumps(r) and "Segredo" not in json.dumps(r) and "ficha" not in "".join(v["fala"]) + json.dumps(r)


def test_jusbr_sem_entrada_usa_a_do_pje_e_para_se_ainda_pedir_senha(jus):
    ts = {R1: [tramitacao(R1, [("2026-02-01T10:00:00", "Juntada")])]}
    v = jus(R1, processos=ts, logado=False, pje="entra"); assert v["pje"] == 1 and len(v["r"]["linhas"]) == 1
    v = jus(R1, processos=ts, logado=False, pje=False); assert v["pje"] == 1 and "a senha foi recusada" in v["r"]["erro"] and not any("/api" in u for u in v["s"].pedidos)
    v = jus(R1, processos=ts, logado=False, pje=True); assert "não digita senha nele" in v["r"]["erro"] and v["pje"] == 1


def test_jusbr_termo_sigilo_erro_e_nao_achado(jus):
    ts = {R1: [tramitacao(R1, [("2026-02-01T10:00:00", "Juntada")])]}
    v = jus(R1, processos=ts, termo=True); assert "só você pode aceitar" in v["r"]["erro"] and not any("/api" in u for u in v["s"].pedidos)
    v = jus(R1, processos=ts, erro=403); assert "sigilo" in v["r"]["erro"] and not v["r"].get("nao_achei")
    v = jus(R1, processos=ts, erro=500); assert "erro 500" in v["r"]["erro"] and not v["r"].get("nao_achei")
    v = jus(R1, processos={}); assert v["r"]["nao_achei"] and "não encontrado no jus.br" in v["r"]["avisos"][0]


def test_jusbr_autos_viram_um_pdf_so_com_indice(jus, tmp_path):
    from ono import markdown
    a = f"/api/v2/processos/{R1}/documentos/1-"
    docs = [("Petição inicial", "Petição", "2026-01-02T10:00:00", "application/pdf", PUB), ("online.html", "Outros", "2026-02-02T10:00:00", "text/html", PUB), ("Laudo", "Outros", "2026-03-02T10:00:00", "application/pdf", "SIGILOSO"), ("Contestação", "Outros", "2026-04-02T10:00:00", "application/pdf", PUB)]
    arq = {a + "1/binario": (200, _pdf("inicial", 2), "application/pdf"), a + "2/texto": (200, "Vistos. Defiro o pedido de prova, com texto suficiente.\nIntimem-se.".encode(), "text/plain"), a + "2/binario": (502, b"", "text/plain"),
           a + "4/binario": (502, b"", "text/plain"), a + "4/texto": (200, "Contestação do réu <b>com sinal</b> e texto suficiente.".encode(), "text/plain")}
    v = jus(R1, "--autos", processos={R1: [tramitacao(R1, [("2026-01-02T10:00:00", "Distribuído")], docs)]}, arquivos=arq); r = v["r"]
    assert r["pedidos"] == 4 and r["vieram"] == 3 and r["nao_vieram"] == 1 and not any(u == a + "3/binario" for u in v["s"].pedidos)   # com sigilo: aparece na lista e não é pedido
    ind = json.loads((tmp_path / "proc" / f"{R1}-jusbr_indice.json").read_text("utf-8")); assert [(d["titulo"], d["fls_inicio"], d["fls_fim"]) for d in ind["documentos"]] == [("Petição - inicial" if 0 else "Petição inicial", 1, 2), ("online.html", 3, 3), ("Contestação", 4, 4)] and ind["falhas"][0]["titulo"] == "Laudo"
    m = markdown.converter(K.Path(r["pdf"]) if hasattr(K, "Path") else __import__("pathlib").Path(r["pdf"]), tmp_path / "md", lambda t: None); assert m["folhas"] == 4
    md = "".join(x.read_text("utf-8") for x in sorted((tmp_path / "md").glob("0*.md"))); assert "Defiro o pedido" in md and "com sinal" in md


def test_jusbr_decisoes_e_tribunal_que_nao_entrega_documento(jus):
    a = f"/api/v2/processos/{R1}/documentos/1-"; dia = lambda i: f"2026-03-{i:02d}T10:00:00"  # noqa: E731
    docs = [("Petição", "Petição", dia(1), "text/html", PUB), ("Decisão liminar", "Outros", dia(2), "text/html", PUB)]
    v = jus(R1, "--baixar-decisoes", processos={R1: [tramitacao(R1, [(dia(1), "x")], docs)]}, arquivos={a + "2/texto": (200, "Indefiro a liminar pedida pela parte autora.".encode(), "text/plain")}); r = v["r"]
    assert r["pedidos"] == r["vieram"] == 1 and [l["titulo"] for l in r["linhas"] if l.get("arquivo")] == ["Decisão liminar"] and not any("/1-1/" in u for u in v["s"].pedidos)
    v = jus(R1, "--autos", processos={R1: [tramitacao(R1, [(dia(1), "x")], [(f"Peça {i}", "Outros", dia(i), "application/pdf", PUB) for i in range(1, 20)])]}); r = v["r"]
    assert r["vieram"] == 0 and "não entregou nenhum" in r["avisos"][0] and not r.get("pdf") and len([u for u in v["s"].pedidos if "/documentos/" in u]) == 8 and len(r["linhas"]) == 20   # desiste no quarto


# ---------------------------------------------------------------- a fila escolhe a porta
def _eproc_nao(n, trib):
    import tribunais_eproc as te
    return {n: {"linhas": [], "avisos": [te.nao_achei(trib, [f"{trib} 1º grau"], "Processo não encontrado")]}}


def _autos_nao(pasta, n, trib):
    """O download dos autos no eproc que não acha o processo: o motivo vem no _status.json."""
    import tribunais_eproc as te
    return {"baixar_processo.py": (0, "", lambda: K.gravar_json(pasta / "_status.json", {n: {"situacao": "ERRO", "fim": "9999", "erro": "RuntimeError: " + te.nao_achei(trib, [f"{trib} 1º grau"])}}))}


def _jus(n, **k): return {n: {"linhas": [_linha(n)], "avisos": [], "graus_nao_lidos": [], "onde": "jus.br", "mais_nova": "2026-12-01", "capas": [], **k}}


def test_tjpr_fora_do_eproc_vai_ao_jusbr(monkeypatch, tmp_path):
    f, ch = _fila(monkeypatch, tmp_path, {"consulta_eproc.py": (0, "", _eproc_nao(R1, "TJPR")), "consulta_jusbr.py": (0, "", _jus(R1))}); fala = []
    r = f.pesquisar(R1, "movimentacoes", 120, tmp_path, fala.append); assert r["situacao"] == "ok" and r["onde"] == "jus.br" and r["mais_nova"] == "2026-12-01" and fala == ["Não está no sistema do tribunal. Procurando no jus.br"]
    assert [c[0] for c in ch] == ["consulta_eproc.py", "consulta_jusbr.py"] and not f.sem_registro
    f, ch = _fila(monkeypatch, tmp_path, {**_autos_nao(tmp_path, R1, "TJPR"), "consulta_jusbr.py": (0, "", {R1: {"linhas": [], "nao_achei": True, "avisos": ["x"]}})})
    with pytest.raises(pedidos.Falha) as x: f.pesquisar(R1, "autos", 120, tmp_path, print)
    assert x.value.acao == "nao-achei" and R1 in f.sem_registro and "Também não encontrado no jus.br" in str(x.value) and "Projudi" not in str(x.value) and str(x.value).count("Enviar PDF") == 1, x.value
    f, ch = _fila(monkeypatch, tmp_path, {**_autos_nao(tmp_path, R1, "TJPR"), "consulta_jusbr.py": (0, "", {R1: {"erro": "o jus.br respondeu com o erro 503"}})})
    with pytest.raises(pedidos.Falha, match="erro 503") as x: f.pesquisar(R1, "autos", 120, tmp_path, print)
    assert x.value.acao == "repetir" and not f.sem_registro


def test_autos_do_tjsp_preferem_o_jusbr_e_caem_no_esaj(monkeypatch, tmp_path):
    from test_jusbr import _pdf as folha
    (tmp_path / "a.pdf").write_bytes(folha("autos", 2)); (tmp_path / "ped").mkdir()
    es = (0, "", {S1: {"linhas": [_linha(S1)], "avisos": [], "onde": "e-SAJ do TJSP, consulta pública"}})
    f, ch = _fila(monkeypatch, tmp_path, {**_autos_nao(tmp_path, S1, "TJSP"), "consulta_esaj.py": es, "consulta_jusbr.py": (0, "", _jus(S1, pedidos=3, vieram=2, pdf=str(tmp_path / "a.pdf")))})
    r = f.pesquisar(S1, "autos", 120, tmp_path / "ped", lambda t: None)
    assert [c[0] for c in ch] == ["baixar_processo.py", "consulta_jusbr.py"] and r["situacao"] == "parcial" and r["documentos_que_nao_vieram"] == 1 and r["folhas"] == 2 and (tmp_path / "ped" / r["pasta"] / "indice.md").exists()
    f, ch = _fila(monkeypatch, tmp_path, {**_autos_nao(tmp_path, S1, "TJSP"), "consulta_esaj.py": es, "consulta_jusbr.py": (0, "", _jus(S1, pedidos=3, vieram=0))})
    r = f.pesquisar(S1, "autos", 120, tmp_path / "ped", lambda t: None); assert r["so_publico"] and [c[0] for c in ch][-2:] == ["consulta_jusbr.py", "consulta_esaj.py"]


def test_senha_do_pje_travada_nao_usa_o_jusbr_e_nao_impede_o_esaj(monkeypatch, tmp_path):
    K.BLOQUEIO.parent.mkdir(parents=True, exist_ok=True); K.BLOQUEIO.write_text("x")
    try:
        f, ch = _fila(monkeypatch, tmp_path, {**_autos_nao(tmp_path, S1, "TJSP"), "consulta_esaj.py": (0, "", {S1: {"linhas": [_linha(S1)], "avisos": [], "onde": "e-SAJ"}})})
        monkeypatch.setattr(f, "_sem_bloqueio", lambda: None)
        assert f.pesquisar(S1, "autos", 120, tmp_path, print)["onde"] == "e-SAJ" and [c[0] for c in ch] == ["baixar_processo.py", "consulta_esaj.py"]
        f, ch = _fila(monkeypatch, tmp_path, _autos_nao(tmp_path, R1, "TJPR")); monkeypatch.setattr(f, "_sem_bloqueio", lambda: None)
        with pytest.raises(pedidos.Falha) as x: f.pesquisar(R1, "autos", 120, tmp_path, print)
        assert x.value.acao == "repetir" and not f.sem_registro and len(ch) == 1
    finally: K.BLOQUEIO.unlink()


def test_trt_e_tjpe_sem_o_processo_tambem_vao_ao_jusbr(monkeypatch, tmp_path):
    n = cnj(73); nao = {n: {"linhas": [], "avisos": ["processo não encontrado no 1º grau (ou sem acesso)"]}}
    f, ch = _fila(monkeypatch, tmp_path, {"consultar_movimentacoes.py": (0, "", nao), "consulta_jusbr.py": (0, "", _jus(n))}); assert f.pesquisar(n, "movimentacoes", 120, tmp_path, print)["onde"] == "jus.br"
    nao = {n: {"linhas": [], "avisos": ["não entrei no 2º grau", "processo não encontrado no 1º grau (ou sem acesso)"]}}
    f, ch = _fila(monkeypatch, tmp_path, {"consultar_movimentacoes.py": (0, "", nao)})
    with pytest.raises(pedidos.Falha): f.pesquisar(n, "movimentacoes", 120, tmp_path, print)
    assert len(ch) == 1
    f, ch = _fila(monkeypatch, tmp_path, {"baixar_tjpe.py": (4, "[10:00:00] ERRO na pesquisa: O processo não foi localizado no TJPE", None), "consulta_jusbr.py": (0, "", _jus(P1))})
    assert f.pesquisar(P1, "movimentacoes", 120, tmp_path, print)["onde"] == "jus.br" and [c[0] for c in ch] == ["baixar_tjpe.py", "consulta_jusbr.py"]


def test_qualquer_numero_valido_e_aceito_e_a_ressalva_diz_a_data(monkeypatch, tmp_path):
    assert pedidos.sistema(E1) == "jusbr" and pedidos.grupos_de([E1]) == {f"proc:{E1}", "pdpj"} and T.do_processo(E1) == ["PDPJ", "JUSBR"] and "JUSBR" in T.sites(); pedidos.Fila._conferir_numero(E1)
    f, ch = _fila(monkeypatch, tmp_path, {"consulta_jusbr.py": (0, "", _jus(E1))}); assert f.pesquisar(E1, "movimentacoes", 120, tmp_path, print)["onde"] == "jus.br" and ch == [("consulta_jusbr.py", E1)]
    e = {"id": "a", "etapa": "responder", "origem": "pessoa", "busca": E1, "processos": [E1], "tipo": "movimentacoes", "pergunta": "x", "buscas_restantes": 0}; f.pedidos["a"] = e; pasta = f.pasta("a"); pasta.mkdir(parents=True, exist_ok=True)
    K.gravar_json(pasta / "resultado.json", {"consultas": [{"processo": E1, "situacao": "ok", "consultado_em": "2026-12-23T12:00:00", "onde": "jus.br", "mais_nova": "2026-12-01", "documentos_que_nao_vieram": 2}]})
    monkeypatch.setattr(pedidos.claude, "chamar", lambda *a: {}); monkeypatch.setattr(pedidos.claude, "conferir_resposta", lambda *a: {"acao": "responder", "estado": "respondido", "resposta": "ok", "ressalva": ""}); monkeypatch.setattr(f, "mudar", lambda *a, **k: None); monkeypatch.setattr(f, "_seguir", lambda *a, **k: e.update(k))
    f._responder("a"); assert e["resposta"]["ressalva"] == "Li pelo jus.br, o portal nacional, que pode estar atrasado em relação ao tribunal: o registro mais novo lá é de 01/12/2026. 2 documentos não vieram por ele."


def test_jusbr_documento_em_rtf_vira_texto(jus):
    """Prova de 23/12/2026: no TJSP, 1 de 14 decisões não tinha texto pronto e veio em RTF."""
    import consulta_jusbr as jb
    rtf = (r"{\rtf1\ansi\ansicpg1252\deff0{\fonttbl{\f0\fswiss Arial;}}{\colortbl;\red0\green0\blue0;}{\*\generator Editor;}{\header P\'e1gina do tribunal\par}" "\r\n"
           r"\pard\b DECIS\'c3O\b0\par Vistos.\line A decis\u227?o fica \{suspensa\} at\'e9 o ju\u237\'edzo decidir\endash conforme \i o art. 300\i0 .\par{\pict\wmetafile8 0102ab}Intimem-se.}")
    assert jb.texto_do_rtf(rtf) == "DECISÃO\nVistos.\nA decisão fica {suspensa} até o juízo decidir–conforme o art. 300.\nIntimem-se."
    a = f"/api/v2/processos/{R1}/documentos/1-"
    v = jus(R1, "--baixar-decisoes", processos={R1: [tramitacao(R1, [("2026-01-02T10:00:00", "x")], [("Decisão", "Decisão", "2026-02-02T10:00:00", "application/rtf", PUB)])]}, arquivos={a + "1/binario": (200, rtf.encode("latin-1"), "application/rtf")})
    from pypdf import PdfReader
    arq = [l["arquivo"] for l in v["r"]["linhas"] if l.get("arquivo")]; assert v["r"]["vieram"] == 1 and "Intimem-se" in PdfReader(arq[0]).pages[0].extract_text()
