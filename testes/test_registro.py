"""O que o registro de 22/12/2026 mostrou: cada falha real tem aqui o seu teste, num site de mentira."""
import ast, os, re, shutil, subprocess, sys, threading, time
import pytest
from playwright.sync_api import sync_playwright
from test_ono import C, CPF, K, N1, pedidos

TJ = "0001234-56.2024.8.17.2001"
os.environ["ONO_MOTOR"] = str(K.MOTOR); sys.path.insert(0, str(K.CODIGO_MOTOR))


def motor():
    C.salvar({"cpf": CPF})
    import baixar_processo as bp, robo_pauta as rp, navegador
    return bp, rp, navegador


@pytest.mark.skipif(not shutil.which("node"), reason="sem node para conferir")
def test_todo_javascript_do_motor_tem_sintaxe_valida():
    vistos = 0
    for f in [*K.CODIGO_MOTOR.glob("*.py"), *K.CODIGO_MOTOR.parent.glob("*.py")]:
        for no in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            if isinstance(no, ast.Constant) and isinstance(no.value, str) and re.match(r"\s*(async\s*)?(\(.*?\)|\w+)\s*=>", no.value):
                vistos += 1; r = subprocess.run(["node", "--check", "-"], input=f"({no.value.strip()}\n)", text=True, capture_output=True)
                assert r.returncode == 0, (f.name, no.lineno, r.stderr[-300:])
    assert vistos >= 10


@pytest.mark.parametrize("caso", ["demora", "ausente", "nunca"])
def test_tjpe_espera_o_processo_sem_pesquisar_de_novo(tmp_path, monkeypatch, caso):
    """O resultado pode levar minutos. Achou: baixa pelo formulário do próprio site. Não achou ou o prazo acabou: para, sem uma segunda busca."""
    bp, rp, navegador = motor()
    import baixar_tjpe as t, macros_ono as mac
    vistos = {"pesquisa": 0, "campos": None}
    campos = "".join(f"<input id='fPP:numeroProcesso:{c}'>" for c in ("numeroSequencial", "numeroDigitoVerificador", "Ano", "NumeroOrgaoJustica"))
    chega = {"demora": f"<a target=_blank href='/1g/autos'>{TJ}</a>", "ausente": "Nenhum processo encontrado", "nunca": ""}[caso]

    def rota(r):
        u = r.request.url
        if "/baixar" in u: return r.fulfill(headers={"Content-Type": "application/pdf", "Content-Disposition": "attachment; filename=autos.pdf"}, body=b"%PDF-1.4 de mentira")
        if "ConsultaProcesso" in u:
            vistos["pesquisa"] += 1
            h = campos + f"""<button id='fPP:searchProcessos' onclick="document.title=[...document.querySelectorAll('input')].map(i=>i.value).join('|');setTimeout(()=>document.getElementById('fPP:processosTable').innerHTML=`{chega}`,4500)">ok</button><div id='fPP:processosTable'></div>"""
        elif "/autos" in u:
            h = "<a href='#' title='Download autos do processo'>baixar</a><input type=button value=Download onclick=\"document.body.append('O documento será gerado')\">"
        elif "AreaDeDownload" in u:
            h = f"""<form id=f method=post action='https://pje.cloud.tjpe.jus.br/1g/baixar'></form><table>
              <tr><td>{TJ}</td><td>100%</td><td><a href='#' onclick="document.getElementById('f').submit();return false">Download</a></td></tr></table>"""
        else: h = "painel"
        r.fulfill(content_type="text/html; charset=utf-8", body=f"<html><body>{h}</body></html>")

    def abrir(pw, cfg, visivel=None, **extra):
        ctx, page = navegador.abrir(pw, tmp_path / "perfil", proxy={"server": "http://127.0.0.1:9"}, **extra); ctx.route("**/*", rota); ctx.set_default_timeout(8000); vistos["page"] = page
        return ctx, page
    achar = mac.localizar_autos
    def achar_ja(page, *a, **k):
        vistos["campos"] = page.title(); return achar(page, *a, espera=7 if caso == "nunca" else 90, **k)
    monkeypatch.setattr(mac, "localizar_autos", achar_ja)
    monkeypatch.setattr(rp, "abrir_contexto", abrir); monkeypatch.setattr(t.time, "sleep", lambda s: None)
    monkeypatch.setattr(t.c2, "entrar", lambda *a: True); monkeypatch.setattr(sys, "argv", ["x", str(tmp_path), TJ])
    fala = []; monkeypatch.setattr(t, "log", fala.append)
    if caso == "demora":
        t.main(); assert (tmp_path / f"{TJ}.pdf").read_bytes().startswith(b"%PDF"), fala
    else:
        with pytest.raises(SystemExit) as fim: t.main()
        assert fim.value.code == 4 and not (tmp_path / f"{TJ}.pdf").exists(), fala
        assert any(("não foi localizado" if caso == "ausente" else "Isso não quer dizer que o processo não existe") in f for f in fala), fala
    assert vistos["pesquisa"] == (1 if caso == "demora" else 2) and vistos["campos"] == "0001234|56|2024|2001", vistos


def test_site_que_recusa_e_avisado_sem_espera_nem_senha(tmp_path):
    bp, rp, navegador = motor()
    with sync_playwright() as pw:
        ctx, page = navegador.abrir(pw, tmp_path / "perfil", proxy={"server": "http://127.0.0.1:9"}); pedidas = []
        ctx.route("**/*", lambda r: (pedidas.append(r.request.url), r.fulfill(status=403, content_type="text/html", body="<h1>403 ERROR</h1>Request blocked"))[1])
        login = rp.Login(CPF, "senha-de-teste", True); t = time.time()
        with pytest.raises(rp.AcessoRecusado, match="TRT-2 recusou"): bp.entrar_primeiro(page, login, 2)
        ctx.close()
    assert time.time() - t < 10 and not getattr(login, "_senha_enviada", 0) and len([u for u in pedidas if "favicon" not in u]) == 4, pedidas   # duas entradas, a limpeza e uma volta só


def test_espera_pelo_codigo_nao_se_renova_para_sempre():
    for f in ("robo_eproc.py", "baixar_processo.py"):
        for l in (K.CODIGO_MOTOR / f).read_text(encoding="utf-8").splitlines():
            if "time.time() + 180)" in l: assert "if not aviso_manual" in l or "if primeira" in l, l


def test_configuracao_gravada_por_dois_ao_mesmo_tempo(monkeypatch):
    motor(); erros, negou, troca = [], [], os.replace

    def replace(a, b):   # o Windows nega enquanto outro programa lê
        if len(negou) < 7: negou.append(1); raise PermissionError(5, "Acesso negado")
        return troca(a, b)
    monkeypatch.setattr(K.os, "replace", replace)

    def salvar():
        try:
            for i in range(6): C.salvar({"usar_astrea": bool(i % 2)})
        except Exception as e: erros.append(e)
    ts = [threading.Thread(target=salvar) for _ in range(4)]; [t.start() for t in ts]; [t.join() for t in ts]
    assert not erros and len(negou) == 7 and C.situacao()["cpf"]


def test_grau_que_faltou_sempre_aparece_na_ressalva(monkeypatch, tmp_path):
    f = pedidos.Fila.__new__(pedidos.Fila); fim = {}
    f.pedidos = {"a": {"origem": "pessoa", "busca": N1, "processos": [N1], "tipo": "movimentacoes", "pergunta": "", "buscas_restantes": 0}}
    f.pasta = lambda i: tmp_path; f.mudar = lambda *a, **k: None; f._seguir = lambda i, **k: fim.update(k)
    from ono.motor_exec import Motores; f.motores, f.eu = Motores(), threading.local()
    K.gravar_json(tmp_path / "resultado.json", {"consultas": [{"processo": N1, "consultado_em": "x", "situacao": "parcial", "graus_nao_lidos": ["2º grau"]}]})
    monkeypatch.setattr(pedidos.claude, "chamar", lambda *a: {}); monkeypatch.setattr(pedidos.claude, "conferir_resposta", lambda *a: {"acao": "responder", "estado": "respondido", "ressalva": "", "motivo": ""})
    f._responder("a"); assert fim["etapa"] == "pronto" and "não consegui ler 2º grau" in fim["resposta"]["ressalva"]
