"""As falhas que a pessoa mandou em 23/12/2026: cada uma tem aqui o seu teste. Nada acessa tribunal."""
import http.server, json, os, pathlib, shutil, socket, subprocess, sys, threading, time
import pytest
from playwright.sync_api import sync_playwright
from test_ono import APOIO, C, CPF, K, N1, N2, T, cnj, esperar, p, limpo, pedidos, resp   # noqa: F401
from test_tribunais import ate, rede   # noqa: F401
import ver_tribunais as V

RAIZ = K.PROGRAMA.parent


# ---------------------------------------------------------------- 1. dois ONOs abertos ao mesmo tempo
def _porta():
    with socket.socket() as s: s.bind(("127.0.0.1", 0)); return s.getsockname()[1]


def _abrir(base, porta, *a):
    return subprocess.Popen([sys.executable, "-c", "import sys; from ono import painel, tribunais; tribunais.Tribunais.ligar = lambda s: None; from ono import janela; janela.disponivel = lambda: True; janela.Janela._propria = lambda s: (print('JANELA', flush=True), s.saindo.wait()); sys.argv += " + repr(list(a)) + "; painel.principal()"],
                            cwd=RAIZ, env={**os.environ, "ONO_DADOS": str(base), "ONO_PORTA": str(porta)}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)


def test_dois_cliques_no_mesmo_segundo_abrem_um_ono_so(tmp_path):
    porta = _porta(); ps = [_abrir(tmp_path, porta, "--sem-janela") for _ in range(3)]
    try:
        assert ate(lambda: sum(x.poll() is None for x in ps) == 1, 60), [x.poll() for x in ps]   # os outros esperam ele atender e saem
        time.sleep(1); assert sum(x.poll() is None for x in ps) == 1
        assert (tmp_path / "ono.log").read_text(encoding="utf-8").count(" aberto") == 1
        x = _abrir(tmp_path, porta); assert x.wait(40) == 0 and "JANELA" not in x.stdout.read()
        dono = next(x for x in ps if x.poll() is None); assert "JANELA" in dono.stdout.readline()   # já aberto: quem mostra a janela é ele
    finally:
        for x in ps: x.kill()
    y = _abrir(tmp_path, porta, "--sem-janela")   # caiu sem fechar direito: a trava não fica para trás
    try: assert ate(lambda: (tmp_path / "ono.log").read_text(encoding="utf-8").count(" aberto") == 2, 30)
    finally: y.kill()


def test_a_porta_nao_aceita_dois_no_windows():
    c = (K.PROGRAMA / "painel.py").read_text(encoding="utf-8")
    assert "SO_EXCLUSIVEADDRUSE" in c and 'allow_reuse_address = os.name != "nt"' in c and "return Servidor(" in c


# ---------------------------------------------------------------- 2. navegador que não abria (TargetClosedError)
def test_pasta_do_navegador_ocupada_usa_a_reserva(tmp_path, monkeypatch):
    import navegador, robo_pauta as rp
    dito = []; monkeypatch.setattr(rp, "log", dito.append); monkeypatch.setattr(navegador, "ESPERA_PERFIL", .2)
    with sync_playwright() as pw:
        a, _ = navegador.abrir(pw, tmp_path / "perfil"); b, pg = navegador.abrir(pw, tmp_path / "perfil")
        pg.goto("data:text/html,<h1>abriu"); assert pg.inner_text("h1") == "abriu" and (tmp_path / "perfil-reserva").is_dir()
        b.close(); a.close(); c, _ = navegador.abrir(pw, tmp_path / "perfil"); c.close()   # solta a pasta: volta à principal
    assert len(dito) == 2 and all("não abriu" in d and "chrom" in d for d in dito) and len(max(dito, key=len)) < 700, dito   # o motivo verdadeiro fica no registro


def test_ordem_de_quem_tenta_abrir(monkeypatch):
    import navegador
    monkeypatch.setattr(navegador, "ESPERA_PERFIL", 0); monkeypatch.setattr(navegador, "_anotar", lambda *a: None); feitas = []

    def tentar(canal, pasta):
        feitas.append((canal, pasta)); raise RuntimeError("Chromium distribution 'chrome' is not found at C:/x" if canal == "chrome" else "Target page, context or browser has been closed")
    with pytest.raises(navegador.NaoAbriu, match="não abriu. Encerre o ONO"): navegador._abrir_perfil(tentar, "p", ["msedge", "chrome", "chromium"])
    assert feitas == [("msedge", "p"), ("msedge", "p"), ("msedge", "p-reserva"), ("chrome", "p-reserva"), ("chromium", "p-reserva")]   # outro navegador nunca abre a pasta do Edge
    with pytest.raises(navegador.NaoAbriu, match="Instale o ONO de novo"): navegador._abrir_perfil(tentar, "p", ["chrome"])


# ---------------------------------------------------------------- 3. TRT-11: em manutenção ou fora do ar
TRT11 = """<html><head><title>TRT11 - Sistemas Temporariamente Indisponíveis</title></head><body><p>Recursos de acessibilidade disponíveis.</p>
<a>Ir para o Conteúdo</a> | <a>Ir para a mensagem</a><header>Portal TRT11<p>Comunicado Oficial — Indisponibilidade de serviço</p></header>
<nav><a>Serviços</a><a>Suporte técnico</a><a>Disponibilidade de Sistemas</a></nav><h1>Sistemas temporariamente indisponíveis</h1>
<p>Informamos que o sistema que você tentou acessar está <strong>temporariamente indisponível</strong>.</p><p>A nossa Secretaria já está trabalhando para restabelecer o acesso o mais breve possível.</p>
<li>Serviços — consultar manutenções programadas, obter certidão de indisponibilidade</li></body></html>"""


def test_aviso_do_trt11_mostra_a_frase_e_nao_o_menu():
    est, diz = V.ler(504, "https://x/", TRT11)
    assert est == "fora" and diz == "Informamos que o sistema que você tentou acessar está temporariamente indisponível. A nossa Secretaria já está trabalhando para restabelecer o acesso o mais breve possível."


@pytest.mark.parametrize("status,pagina,certo", [
    (403, TRT11, "recusa"), (429, "<h1>Sistema em manutenção</h1>", "recusa"),                                       # barreira do site não prova que ele parou
    (200, "<nav><a>Disponibilidade de Sistemas</a><a>Manutenção programada</a></nav><main>Bem-vindo</main>", "ok"),    # menu
    (200, "<p>O PJe ficará indisponível de 22 a 29 de dezembro para manutenção programada.</p>", "ok"),              # aviso de outro dia
    (200, "<p>Quando o sistema estiver indisponível, peça a certidão.</p>", "ok"),
    (200, "<p>Aviso: sistema em manutenção</p><input type=password>", "ok"),                                           # a entrada abriu: vale a entrada
    (503, "<p>O PJe estará indisponível até 29/12 para manutenção programada.</p>", "manutencao"),
    (200, "<p>O sistema está em manutenção neste momento.</p>", "manutencao")])
def test_criterio(status, pagina, certo): assert V.ler(status, "https://x/", pagina)[0] == certo


def test_so_vale_parado_duas_vezes_e_nas_duas_entradas():
    est, visitas = {}, []

    class S(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a): pass

        def do_GET(self):
            if "favicon" in self.path: self.send_response(404); self.end_headers(); return
            visitas.append(self.path); f = est.get(self.path, [(200, "<input type=password>")]); c, t = f.pop(0) if len(f) > 1 else f[0]
            self.send_response(c); self.send_header("Content-Type", "text/html; charset=utf-8"); self.end_headers(); self.wfile.write(t.encode())
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), S); threading.Thread(target=s.serve_forever, daemon=True).start(); u = f"http://127.0.0.1:{s.server_address[1]}"
    est.update({"/parado": [(504, TRT11)], "/parado2": [(504, "")], "/uma": [(504, TRT11)], "/tropeco": [(503, ""), (200, "<input type=password>")]})
    r = subprocess.run([sys.executable, str(K.CODIGO_MOTOR / "ver_tribunais.py")], input=json.dumps({"parado": [u + "/parado", u + "/parado2"], "uma": [u + "/uma", u + "/ok"], "tropeco": [u + "/tropeco"]}),
                       capture_output=True, text=True, timeout=90, cwd=K.CODIGO_MOTOR, env={**os.environ, "PYTHONUTF8": "1"}); s.shutdown()
    d = json.loads(r.stdout.strip().splitlines()[-1])
    assert d["parado"][0] == "fora" and d["parado"][1].startswith("Informamos") and d["parado"][2] == "O navegador do ONO abriu as 2 entradas do site duas vezes e recebeu o erro 504", d
    assert d["uma"][0] == "ok" and d["tropeco"] == ["ok", "", ""] and visitas.count("/parado") == 2, (d, visitas)


def test_para_mim_esta_abrindo(p, rede, monkeypatch):
    rede["trt6"] = ("fora", "o site respondeu com o erro 504", True); i = p.fila.criar(N1, "q", "skill")["id"]
    assert ate(lambda: p.fila.pedidos[i].get("espera")); x = next(x for x in p.tribunais.ver()["lista"] if x["id"] == "TRT6")
    assert x["estado"] == "fora" and "consulta simples" in x["como"] and not x["liberado"]
    p.acao("tribunal-abre", {"id": "TRT6"}); assert esperar(p, i, ("pronto", "falhou"))["etapa"] == "pronto"
    assert next(x for x in p.tribunais.ver()["lista"] if x["id"] == "TRT6")["liberado"] and p.tribunais.caidos(["TRT6"]) and not p.tribunais.fora(["TRT6"])
    rede.clear(); p.tribunais._seguro(["TRT6"]); assert not p.tribunais.liberado   # voltou: a exceção acaba
    with pytest.raises(ValueError): p.acao("tribunal-abre", {"id": "TRT6"})
    abertos = []; monkeypatch.setattr("ono.painel.webbrowser.open", abertos.append); p.acao("tribunal-site", {"id": "TRT6"}); assert abertos == ["https://pje.trt6.jus.br/primeirograu/login.seam"]
    with pytest.raises(ValueError): p.acao("tribunal-site", {"id": "https://outro"})


# ---------------------------------------------------------------- 4. processo que não está no eproc, e vários processos com motivos diferentes
def test_nao_achei_diz_onde_procurou_e_nao_repete(monkeypatch, tmp_path):
    import tribunais_eproc as te
    t = te.nao_achei("TJSP", ["TJSP 1º grau", "TJSP 2º grau"], "Processo não cadastrado")
    assert t.startswith("não encontrado no eproc do TJSP") and "TJSP 2º grau" in t and "O site disse: Processo não cadastrado." in t and t.endswith("O TJSP ainda tem processos no e-SAJ.")
    assert "Projudi" in te.nao_achei("TJPR", ["x"]) and "sistema antigo" in te.nao_achei("TJRS", ["x"])
    m, a = pedidos.motivo_e_acao(t); assert a == "nao-achei" and m.endswith("use Enviar PDF do processo.")
    assert pedidos.motivo_e_acao("TJSP 1º grau: sem acesso (senha recusada); " + t)[1] == "repetir" == pedidos.motivo_e_acao("o site caiu")[1]


def test_eproc_guarda_o_que_o_site_disse_e_espera_a_tela_lenta(tmp_path):
    import consulta_eproc as ce, navegador
    n = cnj(5, j=8, tr=26)

    class S(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a): pass

        def do_GET(self):
            q = self.path; h = "<form action='/r'><input id=txtNumProcessoPesquisaRapida name=q></form>"
            if "/r?" in q: h += "<div id=divInfraExcecao>Processo " + n + " não encontrado.</div>" if K.numeros(n)[0].replace("-", "").replace(".", "") in q else "<script>setTimeout(()=>document.body.innerHTML='<table id=tblEventos></table>',2500)</script>"
            self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.end_headers(); self.wfile.write(f"<body>{h}</body>".encode())
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), S); threading.Thread(target=s.serve_forever, daemon=True).start()
    with sync_playwright() as pw:
        ctx, pg = navegador.abrir(pw, tmp_path / "x"); pg.goto(f"http://127.0.0.1:{s.server_address[1]}/"); z = ce.Sessao(ctx, pg, None, {"nome": "TJSP"}); z.pausa = 0
        assert z.abrir_processo(n) is False and z.disse == "Processo não encontrado", z.disse
        assert z.abrir_processo(cnj(6, j=8, tr=26)) is True; ctx.close()
    s.shutdown()


def test_cada_processo_com_o_seu_motivo(p, monkeypatch):
    a, b, c = cnj(1, j=8, tr=16), cnj(2, j=5, tr=2, o=0), cnj(3, j=8, tr=16, o=0)
    def pesquisar(self, n, *x): raise pedidos.Falha(*pedidos.motivo_e_acao(f"Não consegui consultar o processo {n}. " + ("id trocado" if n == b else "não encontrado no eproc do TJPR. Procurei em TJPR 1º grau.")))
    monkeypatch.setattr(pedidos.Fila, "pesquisar", pesquisar); monkeypatch.setattr(pedidos, "NOVA_TENTATIVA", 0)
    i = p.fila.criar(f"{a} {b} {c}", "q", "skill")["id"]; e = esperar(p, i, ("pronto", "falhou")); l = e["motivo"].split("\n")
    assert e["etapa"] == "falhou" and l[0] == "Não consegui consultar nenhum dos 3 processos." and len(l) == 3, e["motivo"]
    assert l[1].startswith(f"{a}, {c}: Não encontrado no eproc do TJPR") and l[2].startswith(f"{b}: Id trocado"), l


# ---------------------------------------------------------------- 5. lista do Astrea que nunca foi carregada
def test_sem_a_lista_do_astrea_procura_so_no_infinitum_e_avisa(p):
    lista = K.DADOS_MOTOR / "astrea_processos.json"; lista.unlink(missing_ok=True); C.salvar({"usar_astrea": True, "usar_infinitum": True})
    resp(localizar={"estado": "localizado", "candidatos": [{"processo": n, "cliente": "Fulana de Tal", "encontrado_em": ["infinitum"]} for n in (N1, N2)]})
    try:
        i = p.fila.criar("Fulana de Tal", "q")["id"]; e = esperar(p, i, ("escolher", "falhou"))
        assert e["etapa"] == "escolher" and e["falta_astrea"] and "Procurei só no Infinitum" in e["ressalva_busca"] and "erro" not in e["ressalva_busca"], e
        d = json.loads((K.PEDIDOS / i / "pedido.json").read_text(encoding="utf-8")); assert d["usar_astrea"] is False and not (K.PEDIDOS / i / "candidatos_astrea.json").exists()
        K.gravar_json(lista, {"gerado_em": "2026-12-23", "processos": [{"numero": N1, "cliente": "Fulana de Tal", "titulo": "x", "situacao": "active"}]})
        p.acao("repetir", {"id": i}); e = esperar(p, i, ("escolher", "falhou")); assert not e["falta_astrea"] and "Procurei só" not in (e["ressalva_busca"] or ""); p.fila.cancelar(i)
        lista.unlink(); C.salvar({"usar_infinitum": False}); e = esperar(p, p.fila.criar("Fulana de Tal", "q")["id"], ("escolher", "falhou")); assert e["acao"] == "astrea" and "fazendo o login do Astrea uma vez" in e["motivo"]
    finally:
        lista.unlink(missing_ok=True); C.salvar({"usar_astrea": True, "usar_infinitum": True})


# ---------------------------------------------------------------- 6. audiência de processo que só existe no 2º grau
class PJe:
    def __init__(self, onde, aud): self.onde, self.aud, self.grau, self.url = onde, aud, "", "https://pje.trt2.jus.br/primeirograu/"


@pytest.mark.parametrize("onde,aud,certo", [("segundograu", [], "vazio"), ("primeirograu", [{"dataInicio": "2027-02-01T10:00:00"}], "tem"), ("", [], "nada")])
def test_audiencias_no_segundo_grau(monkeypatch, onde, aud, certo):
    import baixar_processo as bp, consulta_audiencias as ca, consultar_movimentacoes as cm, robo_pauta as rp
    g = {"v": "", "esqueceu": 0}
    monkeypatch.setattr(bp, "entrar_primeiro", lambda *a: g.update(v="primeirograu") or True); monkeypatch.setattr(bp, "entrar_grau", lambda pg, l, b, grau: g.update(v=grau) or True)
    monkeypatch.setattr(cm, "ids_do_processo", lambda pg, n: ([9], 200) if g["v"] == onde else ([], 404)); monkeypatch.setattr(bp, "ler_api", lambda pg, r: {"status": 200, "json": aud})
    monkeypatch.setattr(rp, "esquecer_grau", lambda *a: g.update(esqueceu=g["esqueceu"] + 1)); monkeypatch.setattr(rp, "log", lambda m: None)
    r = ca.consultar(None, None, cnj(6, tr=2, o=0))
    if certo == "vazio": assert r == [{"id": 9, "audiencias": [], "grau": "2º grau"}] and g["esqueceu"] == 1
    elif certo == "tem": assert r[0]["audiencias"] == aud and "grau" not in r[0] and not g["esqueceu"]
    else: assert "nem no 2º grau" in r["erro"] and g["esqueceu"] == 1


# ---------------------------------------------------------------- 7. TJPE: PDF pronto que abria na tela em vez de baixar
@pytest.mark.parametrize("modo", ["anexo", "tela", "aba", "post"])
def test_pdf_do_tjpe_como_o_site_mandar(tmp_path, modo):
    import macros_ono as mac, navegador

    class S(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a): pass

        def do_GET(self):
            if self.path.startswith("/pdf"): return self.pdf()
            self.send_response(200); self.send_header("Content-Type", "text/html"); self.end_headers()
            self.wfile.write(f"<form id=f method=post action='/ir' target='{'_blank' if modo == 'aba' else '_self'}'><input name=v value=7></form><a href='#' onclick=\"document.getElementById('f').submit();return false\">Download</a>".encode())

        def do_POST(self):
            corpo = self.rfile.read(int(self.headers.get("Content-Length") or 0))
            if modo == "post": return self.pdf() if corpo == b"v=7" else self.send_error(400)
            self.send_response(302); self.send_header("Location", "/pdf?x=1"); self.end_headers()

        def pdf(self):
            self.send_response(200); self.send_header("Content-Type", "application/pdf"); self.send_header("Content-Disposition", ("attachment" if modo == "anexo" else "inline") + "; filename=a.pdf")
            self.end_headers(); self.wfile.write(b"%PDF-1.4 de mentira")
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), S); threading.Thread(target=s.serve_forever, daemon=True).start(); u = f"http://127.0.0.1:{s.server_address[1]}/"
    with sync_playwright() as pw:
        ctx, pg = navegador.abrir(pw, tmp_path / "x", accept_downloads=True); pg.goto(u); t = time.time()
        assert mac.baixar_pdf(pg.get_by_role("link", name="Download").first, str(tmp_path / "a.pdf"), 20) == 19 and (tmp_path / "a.pdf").read_bytes().startswith(b"%PDF")
        assert time.time() - t < 12 and len(ctx.pages) == 1; pg.goto(u); ctx.close()
    s.shutdown()


def test_motivo_do_tjpe_e_legivel():
    f = pedidos.Fila.__new__(pedidos.Fila); m = f._motivo_tjpe
    assert m("x\nRESULTADO 1: ERRO ao baixar: TimeoutError: Timeout 300000ms exceeded\n=========================== logs ===========================") == "O PDF ficou pronto, mas o download não terminou: o site demorou demais."
    assert "montar o PDF" in m("RESULTADO 1: não ficou pronto a tempo") and m("login não concluído: senha recusada\n") == "Login não concluído: senha recusada"
    assert f._ultima("[10:00:00] algo útil\n===========\n") == "algo útil" and f._ultima("RuntimeError: o navegador do ONO não abriu") == "o navegador do ONO não abriu"
