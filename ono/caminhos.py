"""Onde ficam as coisas do ONO. O programa e os dados ficam separados, e os dados ficam fora do OneDrive."""
from __future__ import annotations

import json
import os
import re
import sys
import time
from pathlib import Path

PROGRAMA = Path(__file__).resolve().parent
CODIGO_MOTOR = PROGRAMA / "motor"
INTERFACE = PROGRAMA / "interface"
NAVEGADOR = PROGRAMA.parent / "navegador"   # o Chromium que o instalador baixa, só do ONO
SKILL = PROGRAMA / "skill" / "SKILL.md"
SEM_JANELA = 0x08000000 if os.name == "nt" else 0


def _base() -> Path:
    if os.environ.get("ONO_DADOS"):
        return Path(os.environ["ONO_DADOS"])
    if os.name == "nt":
        return Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local") / "ONO"
    return Path.home() / ".local" / "share" / "ONO"


BASE = _base()
MOTOR = BASE / "motor"                 # config.ini, sessão do navegador e registros do robô
DADOS_MOTOR = MOTOR / "dados_locais"
CONFIG = MOTOR / "config.ini"
BLOQUEIO = DADOS_MOTOR / "PDPJ_SENHA_BLOQUEADA.txt"
ENTRADA = BASE / "ordens" / "entrada"
FEITAS = BASE / "ordens" / "feitas"
FALHAS = BASE / "ordens" / "falhas"


def downloads() -> Path:
    """A pasta Downloads de verdade, mesmo que a pessoa a tenha mudado de lugar no Windows."""
    if os.environ.get("ONO_DOWNLOADS"):
        return Path(os.environ["ONO_DOWNLOADS"])
    if os.name == "nt":
        try:
            import ctypes
            import uuid
            ident, ponteiro = ctypes.create_string_buffer(uuid.UUID("374DE290-123F-4565-9164-39C4925E467B").bytes_le), ctypes.c_wchar_p()
            if ctypes.windll.shell32.SHGetKnownFolderPath(ident, 0, None, ctypes.byref(ponteiro)) == 0:
                p = Path(ponteiro.value)
                ctypes.windll.ole32.CoTaskMemFree(ponteiro)
                return p
        except (OSError, AttributeError, ValueError):
            pass
    return Path.home() / "Downloads"


PEDIDOS = BASE / "pedidos"             # uma pasta por pedido; é a única que o Claude enxerga
PROCESSOS = BASE / "processos"         # padrão para os PDFs, se a pessoa não escolher outra pasta
PAUTAS = BASE / "pautas"
REGISTRO = BASE / "ono.log"


def preparar() -> None:
    for p in (DADOS_MOTOR, ENTRADA, FEITAS, FALHAS, PEDIDOS):
        p.mkdir(parents=True, exist_ok=True)
    os.environ["ONO_MOTOR"] = str(MOTOR)
    os.environ["ROBO_NAO_ABRIR"] = "1"
    if str(CODIGO_MOTOR) not in sys.path:
        sys.path.insert(0, str(CODIGO_MOTOR))
    # A skill que acompanha esta versão fica ao lado dos pedidos: o Claude chamado pelo ONO usa sempre ela.
    alvo = PEDIDOS / ".claude" / "skills" / "ono" / "SKILL.md"
    alvo.parent.mkdir(parents=True, exist_ok=True)
    alvo.write_bytes(SKILL.read_bytes())


def anotar(texto: str) -> None:
    try:
        if REGISTRO.exists() and REGISTRO.stat().st_size > 5_000_000:
            os.replace(REGISTRO, REGISTRO.with_suffix(".anterior.log"))
        with open(REGISTRO, "a", encoding="utf-8") as f:
            f.write(f"[{time.strftime('%d/%m/%Y %H:%M:%S')}] {texto}\n")
    except OSError:
        pass


def trocar(tmp: Path, arquivo: Path) -> None:
    """Põe o arquivo novo no lugar do velho. No Windows, antivírus ou leitura no mesmo instante nega por um momento."""
    for tentativa in range(30):
        try:
            os.replace(tmp, arquivo)
            return
        except PermissionError:
            if tentativa == 29:
                raise
            time.sleep(0.1)


def gravar_json(arquivo: Path, dado) -> None:
    """Grava por inteiro ou não grava: escreve ao lado e troca no fim."""
    tmp = arquivo.with_name(arquivo.name + ".tmp")
    tmp.write_text(json.dumps(dado, ensure_ascii=False, indent=1), encoding="utf-8")
    trocar(tmp, arquivo)


def ler_json(arquivo: Path, padrao=None):
    try:
        return json.loads(Path(arquivo).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return padrao


# ------------------------------------------------------------------ número do processo
RX_CNJ = re.compile(r"(?<!\d)(\d{7})-?(\d{2})\.?(\d{4})\.?(\d)\.?(\d{2})\.?(\d{4})(?!\d)")


def cnj_valido(numero: str) -> bool:
    m = RX_CNJ.fullmatch(numero or "")
    if not m:
        return False
    n, dv, ano, j, tr, oo = m.groups()
    return 98 - int(n + ano + j + tr + oo + "00") % 97 == int(dv)


def numeros(texto: str) -> list[str]:
    achados = (f"{m[1]}-{m[2]}.{m[3]}.{m[4]}.{m[5]}.{m[6]}" for m in RX_CNJ.finditer(texto or ""))
    return list(dict.fromkeys(achados))
