"""Baixa o Chromium do ONO, mostrando o andamento em linhas que o instalador entende. Uso: python -m ono.baixar_navegador
As frases saem sem acento de propósito: a janela do instalador não garante a letra certa."""
import os
import re
import subprocess
import sys

from . import caminhos as K


def principal() -> int:
    from playwright._impl._driver import compute_driver_executable, get_driver_env
    print("Preparando o navegador do ONO...", flush=True)
    p = subprocess.Popen([*map(str, compute_driver_executable()), "install", "chromium", "--no-shell"],
                         env={**get_driver_env(), "PLAYWRIGHT_BROWSERS_PATH": str(K.NAVEGADOR)},
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, creationflags=K.SEM_JANELA)
    visto, grande, fim = -1, False, []
    for linha in p.stdout:
        t = linha.decode("utf-8", "replace").strip()
        fim = [*fim, t][-4:]
        if t.startswith("Downloading"):
            grande, visto = "hrom" in t, -1
        m = re.search(r"(\d+)% of", t)
        if grande and m and int(m[1]) // 10 > visto:
            visto = int(m[1]) // 10
            print(f"Baixando o navegador do ONO: {m[1]}%", flush=True)
    if p.wait():
        K.BASE.mkdir(parents=True, exist_ok=True)
        K.anotar("instalador: o navegador não foi baixado: " + " | ".join(fim)[:600])
        print("O navegador nao foi baixado.", flush=True)
        return 1
    print("Navegador do ONO pronto.", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(principal())
