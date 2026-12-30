"""PDF do processo que a própria pessoa baixou no site do tribunal: receber, conferir de qual processo é e guardar."""
from __future__ import annotations

import datetime as dt
import os
import re
import uuid
from collections import Counter
from pathlib import Path

from . import caminhos as K

PASTA = K.BASE / "recebidos"
MAXIMO = 700_000_000
RX_CHAVE = re.compile(r"[0-9a-f]{32}")


def receber(corpo, tamanho: int) -> dict:
    """Grava o que chegou e confere. Devolve {chave, processo, folhas}."""
    if not 0 < tamanho <= MAXIMO:
        raise ValueError("O PDF está vazio ou é grande demais para o ONO.")
    PASTA.mkdir(parents=True, exist_ok=True)
    chave = uuid.uuid4().hex
    arq = PASTA / f"{chave}.pdf"
    try:
        with open(arq, "wb") as f:
            falta = tamanho
            while falta:
                pedaco = corpo.read(min(falta, 1 << 20))
                if not pedaco:
                    raise ValueError("O PDF não chegou inteiro. Envie de novo.")
                f.write(pedaco)
                falta -= len(pedaco)
        r = olhar(arq)
    except BaseException:
        arq.unlink(missing_ok=True)
        raise
    K.gravar_json(arq.with_suffix(".json"), r)
    return {"chave": chave, "processo": r["processo"], "folhas": r["folhas"]}


def olhar(arq: Path) -> dict:
    from pypdf import PdfReader
    with open(arq, "rb") as f:
        if b"%PDF" not in f.read(1024):
            raise ValueError("Esse arquivo não é um PDF.")
    try:
        leitor = PdfReader(str(arq))
        if leitor.is_encrypted and not leitor.decrypt(""):
            raise ValueError("Esse PDF pede senha. Baixe de novo no site do tribunal, sem senha.")
        total = len(leitor.pages)
    except ValueError:
        raise
    except Exception:   # noqa: BLE001 - o leitor de PDF tem muitos tipos de erro
        raise ValueError("Não consegui abrir esse PDF. Ele pode ter sido baixado pela metade.") from None
    if not total:
        raise ValueError("Esse PDF não tem folhas.")
    vistos: Counter = Counter()
    primeiro = ""
    for i in dict.fromkeys([*range(min(10, total)), *range(max(0, total - 3), total)]):
        try:
            ns = K.numeros(leitor.pages[i].extract_text() or "")
        except Exception:   # noqa: BLE001 - folha sem texto
            ns = []
        ns = [n for n in ns if K.cnj_valido(n)]
        primeiro = primeiro or (ns[0] if ns else "")
        vistos.update(ns)
    maior = max(vistos.values(), default=0)   # o número do processo se repete em quase toda folha; empate: vale o que veio primeiro
    dono = primeiro if vistos.get(primeiro) == maior else next((n for n, q in vistos.items() if q == maior), "")
    return {"processo": dono, "citados": list(vistos), "folhas": total}


def guardar(chave: str, esperados: list[str], destino: Path) -> dict:
    """Confere se o PDF é do pedido e o põe na pasta dos processos. Devolve {numero, pdf, conferido}."""
    arq = PASTA / f"{chave}.pdf"
    r = K.ler_json(arq.with_suffix(".json")) if RX_CHAVE.fullmatch(chave or "") else None
    if not r or not arq.is_file():
        raise ValueError("Não achei o PDF enviado. Envie de novo.")
    achado = r["processo"]
    if esperados and achado and achado not in esperados:
        raise ValueError(f"Esse PDF é do processo {achado}, e o pedido é do processo {', '.join(esperados)}.")
    if not achado and len(esperados) != 1:
        raise ValueError("Não achei o número do processo dentro do PDF. Escreva o número no campo do cliente ou processo.")
    numero = achado or esperados[0]
    pasta = destino / "enviados"
    pasta.mkdir(parents=True, exist_ok=True)
    alvo = pasta / f"{numero} {dt.datetime.now():%Y-%m-%d %Hh%Mm%S}.pdf"
    os.replace(arq, alvo) if arq.stat().st_dev == pasta.stat().st_dev else _mover(arq, alvo)
    arq.with_suffix(".json").unlink(missing_ok=True)
    return {"numero": numero, "pdf": str(alvo), "conferido": bool(achado)}


def _mover(de: Path, para: Path) -> None:
    import shutil
    shutil.copyfile(de, para)
    de.unlink()
