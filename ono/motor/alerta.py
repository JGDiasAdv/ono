# -*- coding: utf-8 -*-
"""
ALERTA NA TELA quando a SENHA DO PDPJ for BLOQUEADA (acontece principalmente no TJPE).
Abre uma janela por cima de tudo, sem travar o robô, e só uma vez por bloqueio: volta a alertar
depois que o bloqueio for resolvido (arquivo dados_locais\\PDPJ_SENHA_BLOQUEADA.txt apagado).

Teste:  py alerta.py --teste
"""
import datetime as dt, json, os, subprocess, sys
import robo_pauta as rp

ESTADO = os.path.join(rp.DADOS, "alerta_bloqueio.json")

TITULO = "ONO — SENHA DO PDPJ BLOQUEADA"


def mostrar(titulo, texto):
    """Janela de alerta (MessageBox do Windows, sempre por cima) num processo separado, para não parar o robô."""
    codigo = ("import ctypes,sys; ctypes.windll.user32.MessageBoxW(0, sys.argv[2], sys.argv[1], 0x30 | 0x40000 | 0x10000)")
    exe = sys.executable.replace("python.exe", "pythonw.exe")
    if not os.path.exists(exe):
        exe = sys.executable
    subprocess.Popen([exe, "-c", codigo, titulo, texto], creationflags=getattr(subprocess, "DETACHED_PROCESS", 0))


def alertar_bloqueio_pdpj(quando, onde=""):
    try:
        st = json.load(open(ESTADO, encoding="utf-8")) if os.path.exists(ESTADO) else {}
    except Exception:
        st = {}
    if st.get("alertado"):
        return
    texto = (f"A senha do PDPJ foi BLOQUEADA em {quando}{' (' + onde + ')' if onde else ''}.\n\n"
             "O robô PAROU de tentar entrar no PJe (TRTs, TJPE, TRF5) para não piorar o bloqueio.\n\n"
             "O que fazer:\n"
             "1. Na tela de login do PJe, clique em 'Solicitar nova senha'.\n"
             "2. Com a senha nova, abra a aba Acessos do ONO.\n"
             "3. Ao guardar a senha nova, o ONO libera o login.")
    mostrar(TITULO, texto)
    st["alertado"] = dt.datetime.now().isoformat()
    json.dump(st, open(ESTADO, "w", encoding="utf-8"), ensure_ascii=False)
    rp.log("[ALERTA] alerta de senha do PDPJ bloqueada mostrado na tela")


def liberar():
    """Bloqueio resolvido: apaga a trava e permite um novo alerta no próximo bloqueio."""
    import senhas
    senhas.liberar(senhas.PDPJ)
    for f in (rp.AVISO_BLOQUEIO, ESTADO):
        try:
            os.remove(f)
        except FileNotFoundError:
            pass


if __name__ == "__main__":
    if "--teste" in sys.argv:
        mostrar(TITULO + " (TESTE)", "Teste: é assim que o alerta vai aparecer quando a senha do PDPJ for bloqueada.")
        print("alerta de teste mostrado")
    else:
        print(__doc__)
