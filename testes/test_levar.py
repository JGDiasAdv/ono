"""Levar os acessos para outro ONO: arquivo cifrado, ida e volta para um cofre vazio, e as recusas que não podem se repetir lá."""
import base64, json, threading
import pytest
from playwright.sync_api import sync_playwright
from test_ono import C, CPF, DADOS, K, p, limpo, painel   # noqa: F401
from ono import levar
import robo_eproc as re_, robo_pauta as rp, robo_totp, senhas as S

c = "".join(filter(str.isdigit, CPF)); COFRE = DADOS / "cofre_teste.json"
URI = "otpauth://totp/x?secret=JBSWY3DPEHPK3PXP"; FORTE = "frase-do-arquivo"


def vazio():
    for t in S.contas(): (K.DADOS_MOTOR / "senhas" / f"{t}.json").unlink()
    COFRE.unlink(missing_ok=True); K.CONFIG.unlink(missing_ok=True); K.BLOQUEIO.unlink(missing_ok=True)


@pytest.fixture(autouse=True)
def origem(monkeypatch, tmp_path):
    """O computador que já funciona, com um pouco de tudo."""
    monkeypatch.setenv("ONO_DOWNLOADS", str(tmp_path)); vazio()
    C.salvar({"cpf": CPF, "usuario_eproc": "PE012345", "trts": [6, 2], "eproc": ["TJRS"]}); C.guardar_senha("Geral%1ç")
    C.guardar_acesso("TRT6", "", "só-trt6"); C.guardar_acesso("TJRS", "RS1", "só-rs"); C.guardar_extra(2, "Dois#2")
    for k in ("TJRS", "TJRS-2G"): robo_totp.guardar_conta(c, k, URI)
    __import__("keyring").set_password(robo_totp.SERVICO_TOTP, c, URI)
    S.recusou("TJRJ", c, "Geral%1ç"); S._gravar("TJRJ", {**S.ler("TJRJ"), "boa": S._marca("TJRJ", c, "Dois#2")}); S.parar("TJSC", "conta bloqueada")
    yield
    vazio(); C.salvar({"cpf": CPF}); C.guardar_senha("senha-de-teste")


def b64(f): return base64.b64encode(f.read_bytes()).decode()


def test_ida_e_volta(p, tmp_path):
    f = tmp_path / p.acao("acessos-levar", {"senha": FORTE, "outra": FORTE})["arquivo"]
    cru = f.read_bytes()
    assert f.suffix == ".ono" and not any(x.encode() in cru for x in (c, "Geral%1ç", "Dois#2", "só-rs", "JBSWY3DPEHPK3PXP", "TJRS"))
    antes, quem = C.ler(), C.acessos(); vazio(); assert not C.situacao()["pronto"]
    r = p.acao("acessos-trazer", {"arquivo": "data:;base64," + b64(f), "senha": FORTE})
    assert r == {"senhas": 4, "codigos": 3} and C.ler() == antes and C.acessos() == quem
    assert (rp.obter_senha(c), rp.senha_do_pje(c, "TRT6"), re_.senha_do_tribunal(c, "TJRS"), S.extra(c, 2)) == ("Geral%1ç", "só-trt6", "só-rs", "Dois#2")
    assert robo_totp.uri_guardada(c) == URI and robo_totp.chaves_guardadas(c) == ["TJRS", "TJRS-2G"]
    assert S.proxima("TJRJ", c, "Geral%1ç") == (2, "Dois#2") and S.proxima("TJSC", c, "Geral%1ç") is None   # a recusada não vai de novo, e o que o site parou continua parado
    p.acao("acessos-trazer", {"arquivo": b64(f), "senha": FORTE}); assert C.acessos() == quem   # repetir não estraga


def test_recusas(p, tmp_path):
    for a, b in (("curta", "curta"), (FORTE, "outra-frase-x")):
        with pytest.raises(ValueError): p.acao("acessos-levar", {"senha": a, "outra": b})
    C.guardar_senha("senha-de-tribunal")
    with pytest.raises(ValueError, match="tribunal"): p.acao("acessos-levar", {"senha": "senha-de-tribunal", "outra": "senha-de-tribunal"})
    K.BLOQUEIO.write_text("x")
    with pytest.raises(ValueError, match="suspenso"): p.acao("acessos-levar", {"senha": FORTE, "outra": FORTE})
    K.BLOQUEIO.unlink(); assert not list(tmp_path.iterdir())
    f = levar.exportar(FORTE, FORTE); g = levar.exportar(FORTE, FORTE); assert f != g and f.read_bytes() != g.read_bytes()
    torto = bytearray(f.read_bytes()); torto[-1] ^= 1; vazio(); C.salvar({"cpf": CPF})
    for arq, s in ((b64(f), "senha-errada-1"), (base64.b64encode(torto).decode(), FORTE), (base64.b64encode(b"%PDF").decode(), FORTE), ("@@", FORTE), ("", FORTE)):
        with pytest.raises(ValueError): p.acao("acessos-trazer", {"arquivo": arq, "senha": s})
    ruim = levar.abrir(f.read_bytes(), FORTE); ruim["senhas"]["eproc"]["TJXX"] = "x"
    with pytest.raises(ValueError, match="mesma versão"): p.acao("acessos-trazer", {"arquivo": base64.b64encode(levar.fechar(ruim, FORTE)).decode(), "senha": FORTE})
    assert not COFRE.exists()   # nada pela metade
    C.salvar({"cpf": "111.444.777-35"})
    with pytest.raises(ValueError, match="outro CPF"): p.acao("acessos-trazer", {"arquivo": b64(f), "senha": FORTE})
    assert not COFRE.exists()


def test_pela_tela(tmp_path):
    s = painel.Painel().servidor(0); threading.Thread(target=s.serve_forever, daemon=True).start()
    with sync_playwright() as pw:
        b = pw.chromium.launch(channel="chrome"); g = b.new_context(reduced_motion="reduce", viewport={"width": 1040, "height": 820}).new_page()
        def abre():
            g.goto(f"http://127.0.0.1:{s.server_address[1]}/"); g.wait_for_selector("#abas .on"); g.evaluate("revelar(true)")
            g.wait_for_function("() => !document.body.classList.contains('abrindo')"); g.evaluate("ir('acessos')")
        abre(); g.fill("#lv-s", FORTE); g.fill("#lv-o", FORTE); g.click("#f-levar .on")
        g.wait_for_function("() => document.querySelector('#f-levar .erro').textContent.includes('Downloads')", timeout=20000); assert g.input_value("#lv-s") == ""
        f = next(tmp_path.glob("*.ono")); vazio(); abre(); assert g.is_hidden("#f-levar")
        g.set_input_files("#tz-a", str(f)); g.fill("#tz-s", "errada-errada"); g.click("#f-trazer .on"); g.wait_for_function("() => document.querySelector('#f-trazer .erro').textContent.includes('Não abriu')", timeout=20000)
        g.fill("#tz-s", FORTE); g.click("#f-trazer .on"); g.wait_for_function("() => document.querySelector('#f-trazer .erro').textContent.includes('Pronto')", timeout=20000)
        assert g.is_visible("#f-levar") and rp.obter_senha(c) == "Geral%1ç"
        b.close()
    s.shutdown()
