"""Lê a imagem do QR code do autenticador e guarda a chave no Gerenciador de Credenciais do Windows.

A imagem fica só na memória. As chaves nunca voltam para a tela: aparece apenas o código do momento,
para a pessoa comparar com o aplicativo.
"""
from __future__ import annotations

import base64
import binascii
import io
import secrets
import time
from urllib.parse import parse_qs, quote, urlparse

from . import configuracao as C

_pendentes: dict[str, tuple[float, str, str]] = {}   # contas que ainda precisam do tribunal: id -> (hora, rótulo, uri)


def _codigo(uri: str) -> str:
    import robo_totp
    return robo_totp.codigo_atual(uri)


def _textos(imagem: bytes) -> list[str]:
    import configurar_2fa as F
    import cv2
    import numpy as np
    from PIL import Image
    try:
        img = Image.open(io.BytesIO(imagem))
        img.load()
    except Exception:
        raise ValueError("Esse arquivo não é uma imagem que eu consiga abrir. Envie um print em PNG ou JPG.") from None
    if img.width * img.height > 40_000_000:
        raise ValueError("A imagem é grande demais. Recorte só o QR code.")
    if img.mode in ("RGBA", "LA", "P"):   # fundo transparente vira branco
        rgba = img.convert("RGBA")
        fundo = Image.new("RGBA", rgba.size, "white")
        img = Image.alpha_composite(fundo, rgba)
    rgb = np.array(img.convert("RGB"))
    textos = F._ler_com_pyzbar(rgb)
    if textos:
        return textos
    textos, detectou = F._ler_com_cv2(cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY))
    if not textos:
        raise ValueError("Achei o QR code, mas ele tem contas demais. No aplicativo, exporte 3 ou 4 contas por vez."
                         if detectou else "Não achei um QR code legível. Tente um print maior, com uma folga branca em volta.")
    return textos


def _guardar(cpf: str, chave: str, uri: str) -> None:
    import keyring
    import robo_totp
    if chave == "PDPJ":
        keyring.set_password(robo_totp.SERVICO_TOTP, cpf, uri)
    else:
        robo_totp.guardar_conta(cpf, chave, uri)


def destinos() -> list[str]:
    import tribunais_eproc as te
    return ["PDPJ", *te.TRIBUNAIS, *[i[0] for i in te.INSTANCIAS if i[4] == 2], "PROJUDI"]


def receber_imagem(imagem: bytes) -> dict:
    import configurar_2fa as F
    import tribunais_eproc as te
    cpf = C._cpf_ou_erro()
    contas = []
    for t in dict.fromkeys(_textos(imagem)):
        try:
            if t.startswith("otpauth-migration://"):
                contas += F.de_migracao(t)
            elif t.startswith("otpauth://"):
                contas.append(F.de_otpauth(t))
        except Exception:   # noqa: BLE001
            raise ValueError("Li o QR code, mas o conteúdo dele não está num formato que eu conheça.") from None
    if not contas:
        raise ValueError("Esse QR code não é de autenticador.")
    guardadas, perguntas, ignoradas, usadas = [], [], 0, set()
    for emissor, nome, uri in contas:
        rotulo = f"{emissor or '-'} / {nome or '-'}"
        try:
            codigo = _codigo(uri)
            if not (parse_qs(urlparse(uri).query).get("secret") or [""])[0]:
                raise ValueError
        except Exception:   # noqa: BLE001 - conta sem chave ou de outro tipo
            ignoradas += 1
            continue
        chave = "PDPJ" if F.eh_pdpj(rotulo) else te.tribunal_pelo_rotulo(rotulo)
        if not chave and not F.parece_tribunal(rotulo) and len(contas) > 1:
            ignoradas += 1   # e-mail, banco etc. dentro de uma exportação com várias contas
            continue
        if chave and chave not in usadas:
            _guardar(cpf, chave, uri)
            usadas.add(chave)
            guardadas.append({"tribunal": chave, "codigo": codigo})
        else:
            ident = secrets.token_hex(8)
            _pendentes[ident] = (time.time(), rotulo, uri)
            perguntas.append({"id": ident, "rotulo": rotulo, "codigo": codigo})
    return {"guardadas": guardadas, "perguntas": perguntas, "ignoradas": ignoradas}


def atribuir(ident: str, chave: str) -> dict:
    agora = time.time()
    for k in [k for k, v in _pendentes.items() if agora - v[0] > 900]:
        del _pendentes[k]
    if chave not in destinos():
        raise ValueError("Escolha o tribunal da lista.")
    if ident not in _pendentes:
        raise ValueError("Essa leitura expirou. Envie o QR code de novo.")
    uri = _pendentes[ident][2]
    _guardar(C._cpf_ou_erro(), chave, uri)
    del _pendentes[ident]
    return {"guardadas": [{"tribunal": chave, "codigo": _codigo(uri)}]}


def receber_chave(texto: str, chave: str) -> dict:
    """Alternativa ao QR code: a chave em texto que o site mostra como "não consigo ler o QR code"."""
    if chave not in destinos():
        raise ValueError("Escolha o tribunal da lista.")
    s = "".join(str(texto).split()).replace("-", "").upper().rstrip("=")
    try:
        if len(base64.b32decode(s + "=" * (-len(s) % 8))) < 8:
            raise ValueError
    except (binascii.Error, ValueError):
        raise ValueError("Essa chave não parece completa. Ela tem só letras de A a Z e números de 2 a 7.") from None
    uri = f"otpauth://totp/{quote(chave)}?secret={s}&issuer={quote(chave)}"
    _guardar(C._cpf_ou_erro(), chave, uri)
    return {"guardadas": [{"tribunal": chave, "codigo": _codigo(uri)}]}


def codigos() -> list[dict]:
    """Códigos deste momento, para conferir com o aplicativo."""
    import robo_totp
    cpf = C._cpf_ou_erro()
    pares = [("PDPJ", robo_totp.uri_guardada(cpf))] + [(k, robo_totp.uri_do_tribunal(cpf, k, None)) for k in robo_totp.chaves_guardadas(cpf)]
    return [{"tribunal": k, "codigo": _codigo(u)} for k, u in pares if u]
