"""Chama o Claude instalado no computador com a skill /ono e confere a resposta antes de usar.

O texto digitado pela pessoa e o conteúdo dos autos nunca entram na linha de comando: o Claude recebe
só o caminho da pasta do pedido. Ele roda apenas com leitura de arquivos, consulta ao Infinitum e, se a pessoa
ligar, busca no Google Drive.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

from . import caminhos as K
from . import linha

PRAZO_MIN = 15
LEITURA_INFINITUM = ("infinitum_organizations_list", "infinitum_publijus_oabs_list", "infinitum_publijus_processes_list",
                     "infinitum_databases_list", "infinitum_database_fields_list", "infinitum_database_records_list",
                     "infinitum_database_records_get")
# o conector pode aparecer com nomes diferentes, conforme foi ligado (conta do claude.ai ou direto no computador)
SERVIDORES = ("claude_ai_Infinitum_MCP", "claude_ai_Infinitum", "Infinitum_MCP", "Infinitum", "infinitum")
# do Drive, só a busca: o trecho que ela devolve já traz o cabeçalho da peça, com o número e as partes
LEITURA_DRIVE = ("search_files",)
SERVIDORES_DRIVE = ("claude_ai_Google_Drive_MCP", "claude_ai_Google_Drive", "Google_Drive_MCP", "Google_Drive", "google_drive")
CONECTORES = {"infinitum": (SERVIDORES, LEITURA_INFINITUM), "drive": (SERVIDORES_DRIVE, LEITURA_DRIVE)}
TIPOS = ("movimentacoes", "decisoes", "audiencias", "autos")


class FalhaClaude(Exception):
    pass


class LimiteClaude(FalhaClaude):
    """O uso da conta acabou por enquanto. Não é defeito do pedido: a fila espera e tenta de novo."""


RX_LIMITE = re.compile(r"(?:usage|session|weekly|hour|opus|sonnet|rate|your)[\w\s-]{0,20}limit|limit (?:was |has been )?reached|limit\W{1,3}resets", re.I)


def achar() -> str:
    c = []
    if os.environ.get("ONO_CLAUDE"):
        c.append(os.environ["ONO_CLAUDE"])
    if os.environ.get("USERPROFILE"):
        c.append(str(Path(os.environ["USERPROFILE"]) / ".local" / "bin" / "claude.exe"))
    if os.environ.get("APPDATA"):
        c.append(str(Path(os.environ["APPDATA"]) / "npm" / "node_modules" / "@anthropic-ai" / "claude-code" / "bin" / "claude.exe"))
    for x in c:
        if Path(x).exists():
            return x
    w = shutil.which("claude") or ""
    return "" if w.lower().endswith((".cmd", ".bat", ".ps1")) else w


def situacao() -> dict:
    exe = achar()
    if not exe:
        return {"instalado": False, "login": False}
    try:
        r = subprocess.run([exe, "auth", "status"], capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=25, stdin=subprocess.DEVNULL, creationflags=K.SEM_JANELA)
        return {"instalado": True, "login": r.returncode == 0}
    except (OSError, subprocess.TimeoutExpired):
        return {"instalado": True, "login": False}


def abrir_login() -> None:
    exe = achar()
    if not exe:
        raise ValueError("O Claude Code não está instalado neste computador.")
    if os.name == "nt":
        subprocess.Popen([os.environ.get("COMSPEC", "cmd.exe"), "/k", exe, "auth", "login"], creationflags=0x10)
    else:
        subprocess.Popen([exe, "auth", "login"], start_new_session=True)


def argumentos(pasta: Path, conectores: list[str]) -> list[str]:
    a = ["-p", f"/ono {pasta}", "--output-format", "json", "--permission-mode", "dontAsk",
         "--no-session-persistence", "--tools", "Read,Glob,Grep"]
    if conectores:
        a += ["--allowedTools", ",".join(f"mcp__{s}__{f}" for c in conectores for s in CONECTORES[c][0] for f in CONECTORES[c][1])]
    else:
        a += ["--strict-mcp-config", "--disallowedTools", "mcp__*"]   # lendo os autos, nenhum conector fica ligado
    return a


def chamar(pasta: Path, conectores: list[str]) -> dict:
    """Devolve o bloco JSON que a skill escreveu no fim. Levanta FalhaClaude com a explicação para a tela."""
    return extrair(_rodar(argumentos(pasta, conectores), K.PEDIDOS))


def pesquisar_na_internet(pergunta: str) -> dict:
    """Só pesquisa e leitura de páginas: esta chamada não enxerga arquivo, conector nem processo. A pergunta é do programa, sem dado de cliente."""
    pasta = K.BASE / "avisos"
    pasta.mkdir(parents=True, exist_ok=True)
    return extrair(_rodar(["-p", pergunta, "--output-format", "json", "--permission-mode", "dontAsk", "--no-session-persistence", "--tools", "WebSearch,WebFetch",
                           "--allowedTools", "WebSearch,WebFetch", "--strict-mcp-config"], pasta))


def _rodar(args: list[str], pasta: Path) -> str:
    exe = achar()
    if not exe:
        raise FalhaClaude("O Claude Code não está instalado neste computador. Instale e entre com a sua conta em Configurações.")
    try:
        r = subprocess.run([exe, *args], cwd=str(pasta), stdin=subprocess.DEVNULL, capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=PRAZO_MIN * 60, creationflags=K.SEM_JANELA)
    except subprocess.TimeoutExpired:
        raise FalhaClaude(f"O Claude passou de {PRAZO_MIN} minutos sem terminar.") from None
    except OSError as e:
        raise FalhaClaude(f"Não consegui abrir o Claude: {e}") from None
    try:
        saida = json.loads(r.stdout)
    except ValueError:
        saida = {}
    if isinstance(saida, list):   # algumas versões devolvem a lista de eventos
        saida = next((x for x in reversed(saida) if isinstance(x, dict) and x.get("type") == "result"), {})
    texto = str(saida.get("result") or "")
    if r.returncode != 0 or saida.get("is_error") or not texto:
        tudo = f"{texto} {r.stderr}"
        if re.search(r"not logged in|/login|authentication|oauth", tudo, re.I):
            raise FalhaClaude("O Claude deste computador está sem login. Entre em Configurações, em Claude.")
        if RX_LIMITE.search(tudo):
            raise LimiteClaude("O Claude chegou ao limite de uso da sua conta. Tente de novo mais tarde.")
        K.anotar(f"claude: código {r.returncode}: {tudo.strip()[:300]}")
        raise FalhaClaude("O Claude não conseguiu terminar. " + tudo.strip()[:200])
    return texto


def extrair(texto: str) -> dict:
    blocos = re.findall(r"```(?:json)?\s*\n([\s\S]*?)```", texto)
    candidatos = [blocos[-1]] if blocos else []
    candidatos += [texto[m.start():] for m in re.finditer(r"\{", texto)][:20]
    for c in candidatos:
        try:
            o = json.loads(c.strip())
        except ValueError:
            continue
        if isinstance(o, dict) and o.get("acao"):
            return o
    raise FalhaClaude("O Claude respondeu fora do formato combinado.")


def _t(v, maximo: int) -> str:
    return v.strip()[:maximo] if isinstance(v, str) else ""


def conferir_localizar(o: dict, ident: str, ligados: list[str]) -> dict:
    """'ligados' são os cadastros marcados em Configurações: o que veio só de um desligado não entra."""
    if o.get("id") != ident or o.get("acao") != "localizar":
        raise FalhaClaude("O Claude respondeu sobre outro pedido.")
    vistos, invalidos = {}, 0
    for c in o.get("candidatos") or []:
        ns = K.numeros(str(c.get("processo") or "")) if isinstance(c, dict) else []
        if len(ns) != 1 or not K.cnj_valido(ns[0]):   # o dígito verificador denuncia número digitado errado
            invalidos += 1
            continue
        de = [x for x in (_t(x, 30).lower() for x in c.get("encontrado_em") or []) if x]
        onde = [x for x in de if x in ligados]
        if de and not onde:
            continue
        vistos[ns[0]] = {"processo": ns[0], "cliente": _t(c.get("cliente"), 160), "parte_contraria": _t(c.get("parte_contraria"), 200),
                         "tribunal": _t(c.get("tribunal"), 80), "situacao": _t(c.get("situacao"), 120),
                         "encontrado_em": onde}
    cand, estado = list(vistos.values())[:60], o.get("estado")
    ressalva = _t(o.get("ressalva"), 1500)
    if invalidos:
        ressalva = (ressalva + f" {invalidos} número(s) de processo com dígito inválido foram descartados.").strip()
    ditos = [_t(x, 30).lower() for x in o.get("consultados") or []] if isinstance(o.get("consultados"), list) else None
    faltou = [x for x in ("infinitum", "drive") if x in ligados and ditos and x not in ditos]   # a lista vazia ou ausente não prova nada
    if "infinitum" in faltou:
        ressalva = (ressalva + " Não consegui procurar no Infinitum. Confira se ele está ligado na sua conta do Claude.").strip()
    if "drive" in ligados and "drive" not in [_t(x, 30).lower() for x in o.get("consultados") or []]:   # falha não vira "não tem"
        ressalva = (ressalva + " Não consegui procurar no Drive. Confira se o Google Drive está ligado na sua conta do Claude.").strip()
    if estado == "nao-consegui" and not cand:
        return {"estado": "nao-consegui", "candidatos": [], "faltou": faltou, "ressalva": ressalva, "motivo": _t(o.get("motivo"), 1000)}
    if not cand:
        estado = "nao-encontrado"
    elif estado != "localizado" or len(cand) > 1 or invalidos:
        estado = "escolher"
    return {"estado": estado, "candidatos": cand, "faltou": faltou, "ressalva": ressalva, "motivo": _t(o.get("motivo"), 1000)}


def conferir_resposta(o: dict, ident: str, processos: list[str], pode_pesquisar: bool) -> dict:
    if o.get("id") != ident:
        raise FalhaClaude("O Claude respondeu sobre outro pedido.")
    if o.get("acao") == "pesquisar":
        ordem = o.get("ordem") if isinstance(o.get("ordem"), dict) else {}
        ns = K.numeros(" ".join(str(x) for x in ordem.get("processos") or []))
        if not pode_pesquisar:
            raise FalhaClaude("O Claude pediu mais pesquisas do que o permitido para um pedido.")
        if ordem.get("tipo") not in TIPOS or not ns or any(n not in processos for n in ns):
            raise FalhaClaude("O Claude pediu uma pesquisa que não pertence a este pedido.")
        dias = ordem.get("dias")
        return {"acao": "pesquisar", "tipo": ordem["tipo"], "processos": ns, "motivo": _t(o.get("motivo"), 500),
                "dias": dias if isinstance(dias, int) and 1 <= dias <= 3650 else 120}
    if o.get("acao") != "responder" or o.get("estado") not in ("respondido", "sem-novidade", "nao-consegui"):
        raise FalhaClaude("O Claude respondeu fora do formato combinado.")
    resposta = _t(o.get("resposta"), 30000)
    if o["estado"] != "nao-consegui" and not resposta:
        raise FalhaClaude("O Claude devolveu uma resposta vazia.")
    fontes = [{k: _t(str(f.get(k) or ""), 200) for k in ("processo", "documento", "id", "data", "folha")}
              for f in o.get("fontes") or [] if isinstance(f, dict)][:60]
    secoes = [{"titulo": _t(s.get("titulo"), 80),
               "itens": [{"rotulo": _t(i.get("rotulo"), 80), "texto": _t(i.get("texto"), 2000), "fonte": _t(i.get("fonte"), 200)}
                         for i in s.get("itens") or [] if isinstance(i, dict) and _t(i.get("texto"), 2000)][:40]}
              for s in o.get("secoes") or [] if isinstance(s, dict)][:12]
    ressalva = _t(o.get("ressalva"), 3000)
    if o["estado"] == "respondido" and not fontes:
        ressalva = ("A resposta veio sem citar os documentos: confira no processo. " + ressalva).strip()
    return {"acao": "responder", "formato": "ono-resposta/1", "id": ident, "estado": o["estado"], "resposta": resposta, "fontes": fontes,
            "secoes": [s for s in secoes if s["titulo"] and s["itens"]], "linhas": linha.conferir(o.get("linhas"), processos),
            "documentos_lidos": [_t(str(x), 200) for x in o.get("documentos_lidos") or []][:200], "ressalva": ressalva,
            "motivo": _t(o.get("motivo"), 2000), "revisar_advogado": bool(o.get("revisar_advogado"))}
