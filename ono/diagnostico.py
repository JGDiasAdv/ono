"""O que conferir neste computador quando um tribunal recusa ou falha: endereço (DNS) e relógio. Só olha; o relógio quem acerta é a pessoa."""
from __future__ import annotations

import os
import socket
import subprocess
import time
from urllib.parse import urlparse

from . import caminhos as K

TOLERA = 20   # segundos: o código do autenticador vale 30


def acha_endereco(host: str) -> bool:
    """O DNS encontra o site? Se não, limpa o cache do DNS do Windows e pergunta de novo."""
    for vez in (1, 2):
        try:
            return bool(socket.getaddrinfo(host, 443))
        except OSError:
            if vez == 1 and os.name == "nt":
                try:
                    subprocess.run(["ipconfig", "/flushdns"], capture_output=True, timeout=15, creationflags=K.SEM_JANELA)
                except (OSError, subprocess.TimeoutExpired):
                    pass
    return False


def frase_relogio(desvio: float | None) -> str:
    if desvio is None or abs(desvio) <= TOLERA:
        return ""
    quanto = f"{abs(desvio):.0f} segundos" if abs(desvio) < 120 else f"{abs(desvio) / 60:.0f} minutos"
    return f"O relógio do Windows está {quanto} {'atrasado' if desvio > 0 else 'adiantado'}. Acerte em Configurações do Windows, Hora e idioma: o código do autenticador depende disso."


def conferir(ids: list[str], tribunais) -> str:
    """Uma frase para juntar ao motivo da falha."""
    hosts = list(dict.fromkeys(urlparse(e).hostname for i in ids for e in tribunais.sites[i]["enderecos"]))
    perdidos = [h for h in hosts if not acha_endereco(h)]
    desvio = tribunais.desvio()
    ruins = [frase_relogio(desvio), f"O DNS deste computador não encontrou {', '.join(perdidos)}." if perdidos else ""]
    K.anotar(f"  diagnóstico: DNS {'falhou' if perdidos else 'ok'}, relógio {'sem referência' if desvio is None else f'{desvio:+.0f}s'}")
    if any(ruins):
        return " ".join(r for r in ruins if r)
    return "Conferi neste computador: DNS certo" + (", data e hora certas." if desvio is not None else ".")
