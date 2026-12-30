import os
import sys


def _trocar_pelo_programa() -> bool:
    """Atalho antigo, que chama o Python direto: passa a vez ao ONO.exe, que é quem tem o nome e o ícone no Windows."""
    from .caminhos import PROGRAMA
    exe = PROGRAMA.parent / "ONO.exe"
    if os.name != "nt" or os.environ.get("ONO_PROGRAMA") or "--confere" in sys.argv or not exe.exists() or not (PROGRAMA.parent / "ONO.exe.ok").exists():
        return False
    import subprocess
    try:
        subprocess.Popen([str(exe), *sys.argv[1:]], cwd=str(exe.parent))
        return True
    except OSError:   # o Windows recusou o ONO.exe: segue pelo Python, como antes
        return False


if __name__ == "__main__" and not _trocar_pelo_programa():
    from .painel import principal
    sys.exit(principal())
