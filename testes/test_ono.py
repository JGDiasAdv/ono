"""Testes do ONO com tribunal e Claude simulados. Rodar: python -m pytest testes"""
import base64, io, json, os, pathlib, shutil, sys, tempfile, threading, time, urllib.error, urllib.request
import pytest

RAIZ = pathlib.Path(__file__).resolve().parent.parent
APOIO = RAIZ / "testes" / "apoio"
DADOS = pathlib.Path(tempfile.mkdtemp(prefix="ono-teste-"))
os.environ.update(ONO_DADOS=str(DADOS), ONO_CLAUDE=str(APOIO / "claude_falso.py"), PYTHON_KEYRING_BACKEND="cofre_falso.Cofre",
                  PYTHONPATH=str(APOIO), USERPROFILE=str(DADOS / "usuario"))
sys.path[:0] = [str(RAIZ), str(APOIO)]
from ono import autenticador as A, caminhos as K, claude, configuracao as C, markdown, painel, pedidos  # noqa: E402
from ono import tribunais as T  # noqa: E402
T.olhar = lambda enderecos: ("ok", "", True)   # nenhum teste acessa tribunal
from ono import diagnostico as D  # noqa: E402
D.acha_endereco = lambda host: True
K.preparar()
CPF = "529.982.247-25"   # CPF de exemplo, público


def cnj(seq, ano=2024, j=5, tr=6, o=1):
    r = int(f"{seq:07d}{ano}{j}{tr:02d}{o:04d}00")
    return f"{seq:07d}-{98 - r % 97:02d}.{ano}.{j}.{tr:02d}.{o:04d}"


N1, N2 = cnj(123), cnj(456)


def doc(i, t, d): return {"id": i, "idUnicoDocumento": f"abc{i}", "titulo": t, "tipo": t, "data": d, "documento": True}


def pje(**k):
    base = {"docs": {"primeirograu": [doc(1, "Petição Inicial", "2024-03-02T10:00:00"), doc(2, "Sentença", "2024-08-01T10:00:00")],
                     "segundograu": [doc(3, "Acórdão", "2025-02-01T10:00:00")]},
            "movs": [{"id": 90, "titulo": "Expedido alvará", "data": "2025-06-01T09:00:00", "documento": False}],
            "textos": {"1": "Fulana de Tal pede horas extras no valor de R$ 1.234,56."}}
    K.gravar_json(DADOS / "pje.json", {**base, **k})


def resp(**k):
    K.gravar_json(DADOS / "claude.json", {"localizar": {"estado": "localizado", "candidatos": [{"processo": N1, "cliente": "Fulana de Tal", "encontrado_em": ["infinitum"]}]}, **k})


@pytest.fixture(scope="session")
def p():
    C.salvar({"cpf": CPF}); C.guardar_senha("senha-de-teste")
    x = painel.Painel()
    for m in x.motores.lista: m.comando = lambda s, a: [sys.executable, "-u", str(APOIO / "motor_falso.py"), str(K.CODIGO_MOTOR), s, *a]
    x.fila.ligar(); yield x
    x.fila.parando = True


@pytest.fixture(autouse=True)
def limpo():
    pje(); resp(); (DADOS / "bloquear").unlink(missing_ok=True); K.BLOQUEIO.unlink(missing_ok=True); (DADOS / "chamadas.jsonl").unlink(missing_ok=True)
    shutil.rmtree(K.PROCESSOS, ignore_errors=True); yield


def esperar(p, i, etapas, s=120):
    fim = time.time() + s
    while time.time() < fim:
        if p.fila.pedidos[i]["etapa"] in etapas: return p.fila.pedidos[i]
        time.sleep(.1)
    raise AssertionError(p.fila.pedidos[i])


FIM = ("pronto", "falhou", "escolher", "cancelado")


# ---------------------------------------------------------------- configuração e autenticador
def test_cpf_e_pasta():
    with pytest.raises(ValueError): C.salvar({"cpf": "111.111.111-11"})
    with pytest.raises(ValueError): C.salvar({"pasta_processos": "relativa"})
    C.salvar({"cpf": CPF, "pasta_processos": str(DADOS / "100% ok")}); C.salvar({"usar_astrea": True})
    assert C.ler()["pasta_processos"].endswith("100% ok") and (DADOS / "100% ok").is_dir()
    import robo_pauta as rp
    assert rp.ler_config().get("robo", "pasta_processos").endswith("100% ok")
    C.salvar({"pasta_processos": str(K.PROCESSOS)})
    assert CPF not in json.dumps(C.situacao()) and "52998224725" not in json.dumps([C.situacao(), C.ler()])


def test_importar_deixa_o_onedrive_de_fora():
    velho = DADOS / "usuario" / "Documents" / "Robo-PJe"; velho.mkdir(parents=True)
    ini = "[pje]\ncpf = %s\n[robo]\npasta_processos = C:\\Users\\x\\OneDrive - Escritorio\\Processos\npasta_saida = %s\n" % (CPF, DADOS / "pautas-antigas")
    (velho / "config.ini").write_text(ini, encoding="utf-8")
    antes = C.ler()["pasta_processos"]; C.importar()
    assert C.ler()["pasta_processos"] == antes and C.ler()["pasta_pautas"].endswith("pautas-antigas")
    assert (velho / "config.ini").read_text(encoding="utf-8") == ini
    C.salvar({"pasta_pautas": str(K.PAUTAS)}); shutil.rmtree(velho)


def test_acessos_por_tribunal(p):
    import keyring, robo_eproc as re_, robo_pauta as rp, robo_totp
    um = lambda t: next(a for a in C.acessos() if a["id"] == t)
    c = "".join(x for x in CPF if x.isdigit())
    with pytest.raises(ValueError): p.acao("acesso", {"tribunal": "TJXX", "senha": "x"})
    with pytest.raises(ValueError): p.acao("acesso", {"tribunal": "TJRS"})
    with pytest.raises(ValueError): p.acao("acesso", {"tribunal": "PDPJ", "usuario": "111.111.111-11", "senha": "nova"})
    assert rp.obter_senha(c) == "senha-de-teste"                                   # CPF errado: nada foi trocado
    p.acao("acesso", {"tribunal": "TJRS", "usuario": "rs 012345", "senha": "só-do-rs"})
    p.acao("acesso", {"tribunal": "TJRS", "senha": "trocada"})                       # só a senha: o usuário continua
    cfg = rp.ler_config()
    assert re_.usuario_eproc(cfg, c, "TJRS") == "RS012345" and re_.senha_do_tribunal(c, "TJRS", "geral") == "trocada"
    assert re_.senha_do_tribunal(c, "TJSC", "geral") == "geral" and rp.obter_senha(c) == "senha-de-teste"   # os outros não mudam
    uri = "otpauth://totp/x?secret=JBSWY3DPEHPK3PXP"
    for k in ("TJRS", "TJRS-2G", "TJSC"): robo_totp.guardar_conta(c, k, uri)
    assert um("TJRS") == {"id": "TJRS", "usuario": "RS012345", "senha": True, "codigo": True, "proprio": True} and not um("TJMG")["proprio"]
    assert "trocada" not in json.dumps(p.estado()) and c not in json.dumps(p.estado())
    p.acao("acesso-apagar", {"tribunal": "TJRS"})
    assert not um("TJRS")["proprio"] and robo_totp.chaves_guardadas(c) == ["TJSC"] and re_.senha_do_tribunal(c, "TJRS") is None
    p.acao("acesso-apagar", {"tribunal": "TJSC"})
    K.BLOQUEIO.write_text("x"); p.acao("acesso", {"tribunal": "PDPJ", "senha": "senha-de-teste"}); assert not K.BLOQUEIO.exists()   # senha nova libera


def test_uma_senha_por_pje(p):
    """A senha que vai para o formulário é a do tribunal em que o robô está entrando; sem ela, a geral."""
    import robo_pauta as rp
    from playwright.sync_api import sync_playwright
    c = "".join(x for x in CPF if x.isdigit()); um = lambda t: next(a for a in C.acessos() if a["id"] == t)
    assert not um("TRT6")["proprio"] and len(rp.PJES) == 27
    p.acao("acesso", {"tribunal": "TRT6", "senha": "só-do-trt6"}); p.acao("acesso", {"tribunal": "TJPE", "senha": "só-do-tjpe"})
    assert um("TRT6")["senha"] and "só-do-trt6" not in json.dumps(p.estado(), ensure_ascii=False)
    form = "<input id=username><input type=password id=s><button type=button id=kc-login>ok</button>"
    with sync_playwright() as pw:
        b = pw.chromium.launch(channel="chrome"); g = b.new_page(); g.wait_for_timeout = lambda ms: None
        for t, certa in (("TRT6", "só-do-trt6"), ("TRT2", "senha-de-teste"), ("TST", "senha-de-teste"), ("TJPE", "só-do-tjpe")):
            g.set_content(form); l = rp.Login(c, rp.obter_senha(c), True); l.tribunal = t; l.preencher_sso(g)
            assert (g.input_value("#username"), g.input_value("#s")) == (c, certa), t
        b.close()
    for t in ("TRT6", "TJPE"): p.acao("acesso-apagar", {"tribunal": t})
    assert not um("TRT6")["proprio"] and rp.obter_senha(c) == "senha-de-teste"


def test_pauta_baixa_para_a_pasta_downloads(p, monkeypatch):
    """O botão ao lado de Buscar pauta copia a planilha para Downloads, sem trocar nada que já esteja lá."""
    from pathlib import Path
    d = K.BASE / "Downloads"; monkeypatch.setenv("ONO_DOWNLOADS", str(d)); d.mkdir(exist_ok=True)
    f = Path(C.ler()["pasta_pautas"]) / "Pauta de teste.xlsx"; f.parent.mkdir(parents=True, exist_ok=True); f.write_bytes(b"nova")
    (d / f.name).write_bytes(b"outro arquivo da pessoa")
    r = Path(p.acao("baixar", {"arquivo": str(f)})["arquivo"])
    assert r == d / "Pauta de teste (2).xlsx" and r.read_bytes() == b"nova" and (d / f.name).read_bytes() == b"outro arquivo da pessoa"
    assert p.acao("baixar", {"arquivo": str(f)})["arquivo"] == str(r) and len(list(d.iterdir())) == 2   # clicar de novo não repete
    for ruim in (str(K.BASE / "configuracao.ini"), "/etc/passwd", str(f.parent), str(f.parent / "nao-existe.xlsx")):
        with pytest.raises(ValueError): p.acao("baixar", {"arquivo": ruim})


def test_ao_vivo_fala_portugues():
    from ono.aovivo import Vivo, traduzir
    for tecnica in ("N: 1g: ids [77] (HTTP 200)", "  goto 1g: TimeoutError", 'N: 1g: resposta dadosbasicos: {"id": 7}', "playwright._impl._errors.TimeoutError: x", "  (aviso no login: Error)"):
        assert traduzir(tecnica) is None, tecnica
    v = Vivo(); v.assunto["navegador"] = "Maria"
    assert v.motor("TRT-6: entrando...") == "TRT-6: entrando"
    for i in (20, 40): v.motor(f"X: 1g: baixando documento {i} de 80")
    a = v.ver(); assert len(a["ativas"]) == 1 and a["ativas"][0]["parte"] == .5 and a["ativas"][0]["cena"] == "docs" and a["ativas"][0]["sobre"] == "Maria"
    assert [r["texto"] for r in a["recentes"]] == ["TRT-6: entrando"]
    v.motor(r"=== Pronto: 3 audiências. Planilha: C:\x\y.xlsx"); assert v.ver()["ativas"][0]["texto"] == "Pronto: 3 audiências."
    v.acabou("navegador"); assert not v.ver()["ativas"]


def test_todo_eproc_tem_endereco_e_numero():
    import tribunais_eproc as te
    assert set(te.JTR.values()) == set(te.TRIBUNAIS) == {i[1] for i in te.INSTANCIAS}
    for jtr, t in te.JTR.items():
        j, tr = map(int, jtr.split(".")); assert te.instancias_do_numero(cnj(1, j=j, tr=tr))[0]["tribunal"] == t


def test_linha_do_tempo_so_aceita_o_que_foi_lido():
    from ono import linha as L
    assert len(L.SITUACOES) == 34
    js = (K.INTERFACE / "linha.js").read_text(encoding="utf-8"); assert all(f'{c}:["' in js for c in L.SITUACOES)   # a tela tem texto para todas
    assert all(f"| `{c}` |" in (K.CODIGO_MOTOR.parent / "skill" / "SKILL.md").read_text(encoding="utf-8") for c in L.SITUACOES)
    h = [{"data": "2025-10-07", "situacao": "audm", "marcada": "2025-10-21T09:00"}, {"data": "2025-08-12", "situacao": "prot"},
         {"data": "2999-01-01", "situacao": "sent"}, {"data": "2025-11-01", "situacao": "inventada"}, {"data": "ontem", "situacao": "sent"}]
    r = L.conferir([{"processo": N1, "historico": h, "audiencia": "xx", "pericia": ["med", "zz"], "recuperacao": 7}, {"processo": cnj(77), "historico": h}], [N1])
    assert len(r) == 1 and [e["situacao"] for e in r[0]["historico"]] == ["prot", "audm"] and r[0]["audiencia"] == "indef" and r[0]["pericia"] == ["med"] and r[0]["recuperacao"] == "nao"
    assert L.conferir([{"processo": N1, "historico": h[2:]}], [N1]) == [] and L.conferir("x", [N1]) == []
    civel = cnj(5, j=8, tr=26); assert L.conferir([{"processo": civel, "historico": h}], [civel]) == []   # a linha é só do trabalhista
    L.corrigir(r, N1, "concl"); assert r[0]["historico"][-1]["situacao"] == "concl" and r[0]["historico"][-1]["marcada"] == "" and r[0]["confirmada"]
    with pytest.raises(ValueError): L.corrigir(r, N1, "inventada")


def test_todos_os_processos_do_cliente(p):
    """Arquivado não é baixado, processo que falha aparece como não consultado e homônimos nunca são misturados."""
    n9 = cnj(9); cand = lambda n, c="Maria Silva", s="": {"processo": n, "cliente": c, "situacao": s, "encontrado_em": ["infinitum"]}
    lin = [{"processo": N1, "empresa": "Empresa A", "historico": [{"data": "2025-01-10", "situacao": "prot"}, {"data": "2025-02-10", "situacao": "concl"}]}]
    json.dump({"localizar": {"estado": "escolher", "candidatos": [cand(N1), cand(n9, s="Arquivado")]}, "linhas": lin,
               "secoes": [{"titulo": "Decisões", "itens": [{"rotulo": "Sentença", "texto": "Ainda não saiu.", "fonte": "Ata"}]}, {"titulo": "Vazia", "itens": []}]}, open(DADOS / "claude.json", "w"))
    i = p.fila.criar("Maria Silva", "status")["id"]; assert esperar(p, i, FIM)["etapa"] == "escolher"
    p.fila.escolher(i, "todos"); e = esperar(p, i, ("pronto", "falhou")); assert e["etapa"] == "pronto" and e["processos"] == [N1], e
    r = e["resposta"]; assert [s["titulo"] for s in r["secoes"]] == ["Decisões"] and r["linhas"][0]["historico"][-1]["situacao"] == "concl" and r["consultas"][N1]["falhou"] == ""
    p.acao("linha", {"id": i, "processo": N1, "situacao": "sent"}); assert p.fila.pedidos[i]["resposta"]["linhas"][0]["historico"][-1]["situacao"] == "sent"
    json.dump({"localizar": {"estado": "escolher", "candidatos": [cand(N1), cand(N2, "Maria Silva Souza")]}}, open(DADOS / "claude.json", "w"))
    i = p.fila.criar("Maria Silva", "status")["id"]; assert esperar(p, i, FIM)["etapa"] == "escolher"
    with pytest.raises(ValueError): p.fila.escolher(i, "todos")
    p.fila.cancelar(i)


def qr(texto, escala=6):
    import qrcode
    b = io.BytesIO(); q = qrcode.QRCode(box_size=escala); q.add_data(texto); q.make_image().save(b, "PNG"); return b.getvalue()


def migracao(contas):
    def campo(n, v): return bytes([n << 3 | 2, len(v)]) + v
    out = b""
    for emissor, nome in contas:
        m = campo(1, b"12345678901234567890") + campo(2, nome.encode()) + campo(3, emissor.encode()) + b"\x20\x01\x28\x01\x30\x02"
        out += campo(1, m)
    from urllib.parse import quote
    return "otpauth-migration://offline?data=" + quote(base64.b64encode(out).decode())


def test_qr():
    C.salvar({"cpf": CPF})
    r = A.receber_imagem(qr("otpauth://totp/PDPJ:joao?secret=GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ&issuer=PDPJ"))
    assert [g["tribunal"] for g in r["guardadas"]] == ["PDPJ"] and len(r["guardadas"][0]["codigo"]) == 6
    assert C.situacao()["pdpj_2fa"]
    r = A.receber_imagem(qr(migracao([("TJMG", "eproc"), ("Google", "x@gmail.com")])))
    assert [g["tribunal"] for g in r["guardadas"]] == ["TJMG"] and r["ignoradas"] == 1
    r = A.receber_imagem(qr("otpauth://totp/conta?secret=GEZDGNBVGY3TQOJQ"))
    assert r["perguntas"] and not r["guardadas"]
    with pytest.raises(ValueError): A.atribuir(r["perguntas"][0]["id"], "BANCO")
    A.atribuir(r["perguntas"][0]["id"], "TJSP")
    assert {c["tribunal"] for c in A.codigos()} == {"PDPJ", "TJMG", "TJSP"}
    for ruim in (b"nada", qr("https://exemplo.com")):
        with pytest.raises(ValueError): A.receber_imagem(ruim)
    with pytest.raises(ValueError): A.receber_chave("abc", "PDPJ")


# ---------------------------------------------------------------- do nome à resposta
def test_nome_ate_a_resposta(p):
    i = p.fila.criar("Fulana de Tal", "Já saiu o alvará?")["id"]
    e = esperar(p, i, FIM); assert e["etapa"] == "escolher" and not (K.PEDIDOS / i / "resultado.json").exists(), e   # um só processo: ainda assim nada é baixado sem a pessoa escolher
    p.fila.escolher(i, N1); e = esperar(p, i, ("pronto", "falhou")); assert e["etapa"] == "pronto", e
    r = K.ler_json(K.PEDIDOS / i / "resposta.json"); assert "1.234,56" in r["resposta"] and "Li** 3" in r["resposta"], r
    res = K.ler_json(K.PEDIDOS / i / "resultado.json")["consultas"][0]
    assert res["situacao"] == "ok" and res["documentos_novos_neste_download"] == 3 and any(m["titulo"] == "Expedido alvará" for m in res["movimentos"])
    assert pathlib.Path(r["pdfs"][0]).is_file()
    ch = [json.loads(l) for l in open(DADOS / "chamadas.jsonl")]
    assert len(ch) == 2 and "Fulana" not in json.dumps(ch) and not any("create" in x or "update" in x for x in json.dumps(ch).split(","))
    assert "--disallowedTools" in ch[1]["args"] and "--allowedTools" in ch[0]["args"]


def test_incremental_e_grau_que_falhou(p):
    i = p.fila.criar(N1, "status")["id"]; assert esperar(p, i, FIM)["etapa"] == "pronto"
    velho = time.time() - 7200; os.utime(K.PROCESSOS / f"{N1}.pdf", (velho, velho))
    d = K.ler_json(DADOS / "pje.json")["docs"]; d["primeirograu"].append(doc(4, "Despacho", "2025-07-01T10:00:00"))
    pje(docs=d, falha=["segundograu"])
    i = p.fila.criar(N1, "status")["id"]; assert esperar(p, i, FIM)["etapa"] == "pronto"
    assert K.ler_json(DADOS / "pje.json")["_baixados"] == ["4"]   # só o novo
    c = K.ler_json(K.PEDIDOS / i / "resultado.json")["consultas"][0]
    assert c["situacao"] == "parcial" and c["graus_nao_lidos"] == ["2º grau"] and c["avisos"], c
    assert [x["titulo"] for x in K.ler_json(K.PROCESSOS / f"{N1}_indice.json")["documentos"]] == ["Petição Inicial", "Sentença", "Acórdão", "Despacho"]


def test_download_recente_e_reaproveitado(p):
    for _ in range(2):
        i = p.fila.criar(N1, "status")["id"]; assert esperar(p, i, FIM)["etapa"] == "pronto"
    assert len(K.ler_json(DADOS / "pje.json")["_baixados"]) == 3


def test_falha_nao_vira_resposta(p):
    i = p.fila.criar(N1, "status")["id"]; esperar(p, i, FIM)
    velho = time.time() - 7200; os.utime(K.PROCESSOS / f"{N1}.pdf", (velho, velho))
    pje(falha=["primeirograu", "segundograu"])
    i = p.fila.criar(N1, "status")["id"]; e = esperar(p, i, FIM)
    assert e["etapa"] == "falhou" and K.ler_json(K.PEDIDOS / i / "resposta.json")["estado"] == "nao-consegui", e
    pje(); p.fila.repetir(i); assert esperar(p, i, FIM)["etapa"] == "pronto"


def test_senha_recusada_para_tudo(p):
    (DADOS / "bloquear").touch(); resp(localizar={"estado": "localizado", "candidatos": [{"processo": N2, "cliente": "B"}]})
    i = p.fila.criar(N2, "status")["id"]; e = esperar(p, i, FIM); assert e["etapa"] == "falhou" and e["acao"] == "acessos"
    antes = K.REGISTRO.read_text(encoding="utf-8").count("motor:")
    i = p.fila.criar(N2, "status")["id"]; assert esperar(p, i, FIM)["etapa"] == "falhou"
    assert K.REGISTRO.read_text(encoding="utf-8").count("motor:") == antes   # nem abriu o navegador
    C.guardar_senha("outra"); assert not K.BLOQUEIO.exists()


def test_homonimos(p):
    resp(localizar={"estado": "localizado", "candidatos": [{"processo": N1, "cliente": "A"}, {"processo": N2, "cliente": "B"}]})
    i = p.fila.criar("Maria Silva", "status")["id"]; assert esperar(p, i, FIM)["etapa"] == "escolher"
    with pytest.raises(ValueError): p.fila.escolher(i, cnj(999))
    p.fila.escolher(i, N2); e = esperar(p, i, ("pronto", "falhou")); assert e["etapa"] == "pronto" and e["processos"] == [N2]


def test_pesquisa_extra_e_limites(p):
    resp(pesquisar={"processos": [N1], "tipo": "movimentacoes", "dias": 30}, parar_em=1)
    i = p.fila.criar(N1, "status")["id"]; e = esperar(p, i, FIM); assert e["etapa"] == "pronto" and e["buscas_restantes"] == 1, e
    assert [c["tipo"] for c in K.ler_json(K.PEDIDOS / i / "resultado.json")["consultas"]] == ["autos", "movimentacoes"]
    resp(pesquisar={"processos": [N2], "tipo": "autos"})
    i = p.fila.criar(N1, "status")["id"]; assert esperar(p, i, FIM)["etapa"] == "falhou"   # processo alheio


def test_claude_sem_login(p):
    resp(sem_login=True); i = p.fila.criar(N1, "x")["id"]; e = esperar(p, i, FIM)
    assert e["acao"] == "claude" and "sem login" in e["motivo"] and e["parou_em"] == "localizar"   # avisa antes de baixar
    resp(); p.fila.repetir(i); assert esperar(p, i, FIM)["etapa"] == "pronto"


def test_cancelar(p):
    i = p.fila.criar(N1, "x")["id"]; time.sleep(1); p.fila.cancelar(i); time.sleep(3)
    assert p.fila.pedidos[i]["etapa"] == "cancelado" and p.motor.proc is None


def test_ordem_por_arquivo(p):
    K.gravar_json(K.ENTRADA / "20270110-alvara.json", {"formato": "ono-ordem/1", "id": "20270110-alvara", "origem": "liz", "processos": [N1], "tipo": "decisoes", "pergunta": "x", "dias": 90})
    K.gravar_json(K.ENTRADA / "ruim.json", {"formato": "ono-ordem/1", "id": "ruim", "processos": ["123"], "tipo": "pauta"})
    fim = time.time() + 10
    while time.time() < fim and list(K.ENTRADA.glob("*.json")): time.sleep(.2)
    assert esperar(p, "20270110-alvara", FIM)["etapa"] == "pronto" and K.ler_json(K.FALHAS / "ruim.motivo.json")["motivo"]


def ordem_da_liz(i, *ns, **k):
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
    errado = N1[:-1] + "9"
    ordem_da_liz("liz-nome", processos=[], busca="Maria Silva"); ordem_da_liz("liz-dois", N1, N2); ordem_da_liz("liz-errado", errado)
    fim = time.time() + 15
    while time.time() < fim and list(K.ENTRADA.glob("*.json")): time.sleep(.1)
    assert all(K.ler_json(K.FALHAS / f"{n}.motivo.json")["motivo"] for n in ("liz-nome", "liz-dois", "liz-errado"))


def test_quem_esta_na_tela_passa_na_frente(p):
    f = pedidos.Fila.__new__(pedidos.Fila); f.trava, f.agora = p.fila.trava, {}
    f.pedidos = {"a": {"etapa": "baixar", "origem": "liz", "criado": "1"}, "b": {"etapa": "baixar", "origem": "pessoa", "criado": "2"}, "c": {"etapa": "baixar", "origem": "liz", "criado": "0"}}
    assert f._proximo(("baixar",))["origem"] == "pessoa"
    f.pedidos["b"]["etapa"] = "pronto"; assert f._proximo(("baixar",))["criado"] == "0"


def test_entradas_ruins(p):
    for b in ("ab", N1[:-1] + "9", cnj(1, j=8, tr=17)[:-4] + "999", "0001234-55.2024.5.06"):
        with pytest.raises(ValueError): p.fila.criar(b, "x")
    assert pedidos.sistema(cnj(1, j=8, tr=17)) == "tjpe" and pedidos.sistema(cnj(1, j=8, tr=13)) == "eproc" and pedidos.sistema(cnj(5, j=4, tr=5)) == "jusbr"   # desde a 1.12.1, o resto do país vai pelo jus.br


def test_conferencias_do_claude():
    r = claude.conferir_localizar({"id": "a", "acao": "localizar", "estado": "localizado", "candidatos": [{"processo": N1}, {"processo": N1[:8] + "00" + N1[10:]}]}, "a", ["infinitum"])
    assert r["estado"] == "escolher" and len(r["candidatos"]) == 1 and "descartados" in r["ressalva"]
    with pytest.raises(claude.FalhaClaude): claude.extrair("sem bloco nenhum")
    with pytest.raises(claude.FalhaClaude): claude.conferir_resposta({"id": "b", "acao": "responder", "estado": "respondido", "resposta": "x"}, "a", [N1], False)


def test_astrea():
    K.gravar_json(K.DADOS_MOTOR / "astrea_processos.json", {"gerado_em": "x", "processos": [{"numero": N1, "cliente": "José da Conceição", "titulo": "José x Loja"}, {"numero": N2, "cliente": "Joseane Dias", "titulo": ""}]})
    assert [c["processo"] for c in pedidos.candidatos_astrea("jose conceicao")["processos"]] == [N1]


def test_escolhe_entre_todos_os_processos_da_pessoa(p):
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
        ast.unlink(); i = p.fila.criar(nome, "status")["id"]; e = esperar(p, i, FIM); assert e["etapa"] == "falhou" and "Carregue a lista" in e["motivo"] and e["acao"] == "astrea"
        p.acao("config", {"usar_infinitum": True, "usar_astrea": False})
        resp(localizar={"estado": "escolher", "candidatos": [{"processo": N1, "cliente": nome, "encontrado_em": ["Infinitum", "astrea"]}, {"processo": N2, "cliente": nome, "encontrado_em": ["astrea"]}]})
        i = p.fila.criar(nome, "status")["id"]; e = esperar(p, i, FIM)
        assert [(c["processo"], c["encontrado_em"]) for c in e["candidatos"]] == [(N1, ["infinitum"])] and not (K.PEDIDOS / i / "candidatos_astrea.json").exists(), e; p.fila.cancelar(i)
        p.acao("config", {"usar_infinitum": False}); i = p.fila.criar(nome, "status")["id"]; assert esperar(p, i, FIM)["acao"] == "config"
        i = p.fila.criar(N1, "status")["id"]; assert esperar(p, i, FIM)["etapa"] == "pronto"   # nenhum ligado: pelo número ainda funciona
    finally:
        p.acao("config", {"usar_infinitum": True, "usar_astrea": True}); ast.unlink(missing_ok=True)


def test_busca_curta_no_infinitum_avisa_e_o_drive_completa(p):
    """O painel do Infinitum só tem os processos acompanhados: achar um não prova que a pessoa só tem um."""
    nome, n3 = "Fulana de Tal", cnj(9); cand = lambda n, *o: {"processo": n, "cliente": nome, "encontrado_em": list(o)}
    buscar = lambda: esperar(p, p.fila.criar(nome, "status")["id"], FIM)
    chamada = lambda: json.loads((DADOS / "chamadas.jsonl").read_text(encoding="utf-8").splitlines()[-1])["args"]
    try:
        p.acao("config", {"usar_infinitum": True, "usar_astrea": False}); assert C.ler()["usar_drive"] is False   # o Drive só entra se a pessoa ligar
        resp(localizar={"estado": "localizado", "candidatos": [cand(N1, "infinitum"), cand(N2, "drive")]}); e = buscar()
        assert [c["processo"] for c in e["candidatos"]] == [N1] and "Procurei só no Infinitum" in e["ressalva_busca"] and "pode ter outros" in e["ressalva_busca"], e
        assert "Drive" not in " ".join(chamada()); p.fila.cancelar(e["id"])
        p.fila.ja_consultados = lambda b: []; resp(localizar={"estado": "nao-encontrado", "candidatos": []}); e = buscar(); del p.fila.ja_consultados; assert e["etapa"] == "falhou" and "Procurei só no Infinitum" in e["motivo"], e
        p.acao("config", {"usar_drive": True})
        resp(localizar={"estado": "escolher", "consultados": ["infinitum", "drive"], "candidatos": [cand(N1, "infinitum", "drive"), cand(N2, "drive"), cand(n3, "drive")]}); e = buscar()
        assert [c["processo"] for c in e["candidatos"]] == [N1, N2, n3] and K.ler_json(K.PEDIDOS / e["id"] / "pedido.json")["usar_drive"] is True, e
        assert "peça do escritório" in e["ressalva_busca"] and "Procurei só" not in e["ressalva_busca"] and "Não consegui" not in e["ressalva_busca"], e
        a = chamada(); livres = a[a.index("--allowedTools") + 1].split(","); drive = [x for x in livres if "rive" in x]
        assert drive and all(x.endswith("__search_files") for x in drive) and any("infinitum_publijus" in x for x in livres); p.fila.cancelar(e["id"])
        resp(localizar={"estado": "localizado", "consultados": ["infinitum"], "candidatos": [cand(N1, "infinitum")]}); e = buscar()   # o Drive não abriu: não pode parecer que não tinha nada
        assert "Não consegui procurar no Drive" in e["ressalva_busca"], e; p.fila.cancelar(e["id"])
        p.acao("config", {"usar_infinitum": False}); resp(localizar={"estado": "localizado", "consultados": ["drive"], "candidatos": [cand(N2, "drive")]}); e = buscar()
        assert [c["processo"] for c in e["candidatos"]] == [N2] and "infinitum" not in " ".join(chamada()), e; p.fila.cancelar(e["id"])
    finally:
        p.acao("config", {"usar_infinitum": True, "usar_astrea": True, "usar_drive": False})


def test_rotina_movimentacoes(p):
    p.rotinas.pedir("movimentacoes", {"processos": N1}); fim = time.time() + 90
    while time.time() < fim and p.rotinas.lista[0]["estado"] in ("fila", "rodando"): time.sleep(.2)
    r = p.rotinas.lista[0]; assert r["estado"] == "pronta" and r["arquivos"], r


# ---------------------------------------------------------------- janela
def test_servidor_so_atende_a_janela(p):
    s = p.servidor(0); threading.Thread(target=s.serve_forever, daemon=True).start(); u = f"http://127.0.0.1:{s.server_address[1]}"
    ab = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    def pedir(c, d=None, **h):
        try: r = ab.open(urllib.request.Request(u + c, None if d is None else json.dumps(d).encode(), {k.replace("_", "-"): v for k, v in h.items()})); return r.status, r.read().decode()
        except urllib.error.HTTPError as e: return e.code, e.read().decode()
    assert pedir("/api/estado")[0] == 403 and pedir("/api/senha", {"senha": "x"})[0] == 403
    assert pedir("/", Host="site-ruim.com")[0] == 403 and pedir("/../painel.py")[0] == 404
    c, t = pedir("/api/estado", X_ONO_Chave=p.chave); assert c == 200 and "senha-de-teste" not in t and "52998224725" not in t
    assert pedir("/api/abrir", {"arquivo": str(K.CONFIG)}, X_ONO_Chave=p.chave)[0] == 400
    assert pedir("/api/nada", {}, X_ONO_Chave=p.chave)[0] == 404
    s.shutdown()
