"""Leva os acessos para o ONO de outro computador, num arquivo que só abre com a senha que a pessoa escolheu na hora.

Vão o CPF, os usuários, as senhas, as chaves do autenticador e os tribunais marcados. Não vão processos, pastas, sessões abertas nem o login do Claude e do Astrea.
O arquivo inteiro é cifrado (AES-256-GCM, chave por scrypt). A senha dele não fica guardada em lugar nenhum: sem ela, o arquivo não serve.
"""
from __future__ import annotations

import base64
import binascii
import datetime as dt
import json
import os
from pathlib import Path

from . import caminhos as K
from . import configuracao as C

MARCA = b"ONO-ACESSOS-1\n"     # também entra na conferência da cifra: trocar um byte daqui invalida o arquivo
SAL, NONCE = 16, 12
N, R, P = 2 ** 17, 8, 1        # 128 MB de memória por tentativa: descobrir a senha testando fica caro
MINIMO, MAXIMO = 10, 1_000_000
ERRADO = "Não abriu. A senha do arquivo está errada ou o arquivo foi alterado."


def _chave(senha: str, sal: bytes) -> bytes:
    from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
    return Scrypt(salt=sal, length=32, n=N, r=R, p=P).derive(senha.encode("utf-8"))


def fechar(dados: dict, senha: str) -> bytes:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    sal, nonce = os.urandom(SAL), os.urandom(NONCE)
    return MARCA + sal + nonce + AESGCM(_chave(senha, sal)).encrypt(nonce, json.dumps(dados, ensure_ascii=False).encode("utf-8"), MARCA)


def abrir(corpo: bytes, senha: str) -> dict:
    from cryptography.exceptions import InvalidTag
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    if not corpo.startswith(MARCA) or len(corpo) > MAXIMO:
        raise ValueError("Esse não é um arquivo de acessos do ONO. Ele termina em .ono.")
    i = len(MARCA)
    sal, nonce, resto = corpo[i:i + SAL], corpo[i + SAL:i + SAL + NONCE], corpo[i + SAL + NONCE:]
    try:
        d = json.loads(AESGCM(_chave(senha, sal)).decrypt(nonce, resto, MARCA))
    except (InvalidTag, ValueError):
        raise ValueError(ERRADO) from None
    return d


# ------------------------------------------------------------------ juntar o que está guardado
def _todas(senhas_: dict) -> list[str]:
    """Todas as senhas, sem repetir, sempre na mesma ordem: a marca de "entrou" e "recusada" viaja pela posição."""
    return list(dict.fromkeys(s for s in [senhas_["geral"], *senhas_["pje"].values(), *senhas_["eproc"].values(), *senhas_["extras"].values()] if s))


def _juntar() -> dict:
    import robo_eproc
    import robo_pauta as rp
    import robo_totp
    import senhas
    import tribunais_eproc as te
    c, cfg = C._cpf_ou_erro(), C._ini()
    try:
        s = {"geral": rp.obter_senha(c) or "",
             "pje": {t: v for t in rp.PJES if (v := rp.senha_do_pje(c, t))},
             "eproc": {t: v for t in te.TRIBUNAIS if (v := robo_eproc.senha_do_tribunal(c, t))},
             "extras": {str(n): v for n in senhas.NUMEROS if (v := senhas.extra(c, n))}}
    except Exception:   # noqa: BLE001 - cofre do sistema indisponível
        raise ValueError("Não consegui abrir as senhas guardadas no Windows.") from None
    todas = _todas(s)
    if not todas:
        raise ValueError("Ainda não há senha guardada neste computador.")
    totp = {k: u for k in robo_totp.chaves_guardadas(c) if (u := robo_totp.uri_do_tribunal(c, k, None))}
    logins = {}
    for conta in senhas.contas():   # sem isto, o outro computador gastaria de novo as senhas que o site já recusou
        if conta != senhas.PDPJ and conta not in te.TRIBUNAIS:
            continue
        d, marcas = senhas.ler(conta), [senhas._marca(conta, c, x) for x in todas]
        logins[conta] = {"boa": marcas.index(d["boa"]) if d.get("boa") in marcas else None,
                         "recusadas": [marcas.index(m) for m in d.get("recusadas", []) if m in marcas], "parada": d.get("parada") or ""}
    cf = C.ler()
    return {"cpf": c, "senhas": s, "autenticador": {"PDPJ": robo_totp.uri_guardada(c) or "", "tribunais": totp}, "logins": logins,
            "usuario_eproc": cf["usuario_eproc"], "usuarios": {t: u for t in te.TRIBUNAIS if (u := cfg.get("eproc", f"usuario_{t}", fallback="").strip())},
            "config": {k: cf[k] for k in ("trts", "eproc", "pje2", "lembrar_dispositivo")}}


def exportar(senha: str, outra: str) -> Path:
    """Grava o arquivo em Downloads, sem trocar nenhum que já esteja lá."""
    if len(senha) < MINIMO:
        raise ValueError(f"Crie uma senha de pelo menos {MINIMO} letras ou números para o arquivo.")
    if senha != outra:
        raise ValueError("As duas senhas do arquivo estão diferentes.")
    if K.BLOQUEIO.exists():
        raise ValueError("O login está suspenso neste computador. Resolva em Precisa de você antes, para não levar o problema para o outro.")
    dados = _juntar()
    if senha in _todas(dados["senhas"]):
        raise ValueError("Essa é uma senha de tribunal. Crie outra, só para o arquivo.")
    corpo, pasta = fechar(dados, senha), K.downloads()
    pasta.mkdir(parents=True, exist_ok=True)
    base, n = f"Acessos do ONO {dt.date.today():%d-%m-%Y}", 1
    while True:
        destino = pasta / (f"{base}.ono" if n == 1 else f"{base} ({n}).ono")
        try:
            with open(destino, "xb") as f:
                f.write(corpo)
            return destino
        except FileExistsError:
            n += 1


# ------------------------------------------------------------------ receber no outro computador
def _conferir(d: dict) -> None:
    """Tudo é conferido antes de guardar a primeira senha: ou entra inteiro, ou não entra nada."""
    import robo_pauta as rp
    import robo_totp
    import senhas
    import tribunais_eproc as te
    from . import autenticador as A
    try:
        s, a = d["senhas"], d["autenticador"]
        textos = [s["geral"], *s["pje"].values(), *s["eproc"].values(), *s["extras"].values(), d["usuario_eproc"], *d["usuarios"].values()]
        ok = (C.cpf_valido(d["cpf"]) and all(isinstance(x, str) for x in textos) and _todas(s)
              and set(s["pje"]) <= set(rp.PJES) and set(s["eproc"]) | set(d["usuarios"]) <= set(te.TRIBUNAIS) and set(s["extras"]) <= {str(n) for n in senhas.NUMEROS}
              and all(not u or u.isalnum() for u in [d["usuario_eproc"], *d["usuarios"].values()])
              and set(a["tribunais"]) <= set(A.destinos()) - {"PDPJ"} and set(d["logins"]) <= {senhas.PDPJ, *te.TRIBUNAIS})
        for uri in [a["PDPJ"], *a["tribunais"].values()]:
            if uri:
                robo_totp.codigo_atual(uri)
        for x in d["logins"].values():
            for i in [x["boa"], *x["recusadas"]]:
                ok = ok and (i is None or 0 <= i < len(_todas(s)))
    except Exception:   # noqa: BLE001 - formato de outra versão
        ok = False
    if not ok:
        raise ValueError("O arquivo abriu, mas este ONO não entende o que está nele. Use a mesma versão do ONO nos dois computadores.")


def importar(arquivo: str, senha: str) -> dict:
    """Devolve só a contagem do que entrou, nunca o conteúdo."""
    import keyring
    import robo_eproc
    import robo_pauta as rp
    import senhas
    from . import autenticador as A
    if not arquivo:
        raise ValueError("Escolha o arquivo de acessos.")
    if not senha:
        raise ValueError("Digite a senha do arquivo.")
    try:
        corpo = base64.b64decode(arquivo.split(",")[-1], validate=True)
    except (binascii.Error, ValueError):
        raise ValueError("Não consegui receber o arquivo.") from None
    d = abrir(corpo, senha)
    _conferir(d)
    c, s = d["cpf"], d["senhas"]
    if C.cpf() and C.cpf() != c:
        raise ValueError("Este ONO já tem o acesso de outro CPF. Para trocar, use antes Remover acesso, em Configurações.")
    C.salvar({"cpf": c, **({"usuario_eproc": d["usuario_eproc"]} if d["usuario_eproc"] else {}), **d["config"]})
    cfg = C._ini()
    for t, u in d["usuarios"].items():
        cfg.set("eproc", f"usuario_{t}", u)
    C._gravar(cfg)
    if s["geral"]:
        keyring.set_password(rp.SERVICO_SENHA, c, s["geral"])
    for t, v in s["pje"].items():
        rp.guardar_senha_pje(c, t, v)
    for t, v in s["eproc"].items():
        robo_eproc.guardar_senha_tribunal(c, t, v)
    for n, v in s["extras"].items():
        senhas.guardar(c, int(n), v)
    a = {**({"PDPJ": d["autenticador"]["PDPJ"]} if d["autenticador"]["PDPJ"] else {}), **d["autenticador"]["tribunais"]}
    for chave, uri in a.items():
        A._guardar(c, chave, uri)
    todas = _todas(s)
    for v in todas:
        senhas.esquecer(c, v)
    for conta, x in d["logins"].items():
        marca = lambda i, conta=conta: senhas._marca(conta, c, todas[i])   # noqa: E731
        novo = {**({"boa": marca(x["boa"])} if x["boa"] is not None else {}), "recusadas": [marca(i) for i in x["recusadas"]],
                "em": dt.datetime.now().isoformat(timespec="seconds"), **({"parada": x["parada"]} if x["parada"] else {})}
        senhas._gravar(conta, novo)
    C._soltar_trava()
    return {"senhas": sum(map(len, (s["pje"], s["eproc"], s["extras"]))) + bool(s["geral"]), "codigos": len(a)}
