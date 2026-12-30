# -*- coding: utf-8 -*-
"""Gera o código de 6 dígitos (TOTP, RFC 6238) a partir da URI otpauth guardada no Windows.

PDPJ: serviço "robo-pauta-pje-totp" (como sempre).
eproc/Projudi: uma entrada por tribunal, serviço "robo-pje-totp:<CHAVE>" (ex.: robo-pje-totp:TJRS,
ou robo-pje-totp:TJMG-2G quando o 2º grau tem autenticador próprio), mais um índice com as
chaves guardadas em "robo-pje-totp-indice". Nada disso fica em arquivo.
"""
import base64, hashlib, hmac, json, struct, time
from urllib.parse import urlparse, parse_qs

SERVICO_TOTP = "robo-pauta-pje-totp"
PREFIXO = "robo-pje-totp:"
INDICE = "robo-pje-totp-indice"


def codigo_atual(uri, quando=None):
    q = parse_qs(urlparse(uri).query)
    segredo = (q.get("secret") or [""])[0].replace(" ", "").upper()
    digitos = int((q.get("digits") or ["6"])[0]); periodo = int((q.get("period") or ["30"])[0])
    alg = (q.get("algorithm") or ["SHA1"])[0].upper()
    h = {"SHA1": hashlib.sha1, "SHA256": hashlib.sha256, "SHA512": hashlib.sha512}.get(alg, hashlib.sha1)
    chave = base64.b32decode(segredo + "=" * (-len(segredo) % 8))
    cont = int((quando or time.time()) // periodo)
    d = hmac.new(chave, struct.pack(">Q", cont), h).digest()
    o = d[-1] & 0x0F
    n = (struct.unpack(">I", d[o:o + 4])[0] & 0x7FFFFFFF) % (10 ** digitos)
    return str(n).zfill(digitos)


def codigo_novo(uri, esperar):
    """O código da vez, nunca um que já foi enviado: o tribunal recusa código repetido, e os navegadores usam o mesmo autenticador.
    'esperar' recebe milissegundos. O arquivo guarda só a hora do último uso."""
    import os
    periodo = int((parse_qs(urlparse(uri).query).get("period") or ["30"])[0])
    arq = os.path.join(os.environ.get("ONO_MOTOR") or ".", "dados_locais", "codigos_usados.json")
    marca = hashlib.sha256(b"ono" + uri.encode()).hexdigest()[:16]
    def usados():
        try:
            with open(arq, encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    for _ in range(80):
        if int(time.time() // periodo) > usados().get(marca, 0):
            break
        esperar(500)
    agora = time.time()
    try:
        with open(arq, "w", encoding="utf-8") as f:
            json.dump({**usados(), marca: int(agora // periodo)}, f)
    except OSError:
        pass
    return codigo_atual(uri, agora)


def uri_guardada(cpf):
    """Autenticador do PDPJ."""
    try:
        import keyring
        return keyring.get_password(SERVICO_TOTP, cpf)
    except Exception:
        return None


# ------------------------------------------------------------ eproc / Projudi
def chaves_guardadas(cpf):
    try:
        import keyring
        return json.loads(keyring.get_password(INDICE, cpf) or "[]")
    except Exception:
        return []


def guardar_conta(cpf, chave, uri):
    import keyring
    keyring.set_password(PREFIXO + chave, cpf, uri)
    ch = chaves_guardadas(cpf)
    if chave not in ch:
        ch.append(chave)
        keyring.set_password(INDICE, cpf, json.dumps(sorted(ch)))


def uri_do_tribunal(cpf, instancia_id, tribunal):
    """Procura primeiro o autenticador próprio da instância (ex.: TJMG-2G), depois o do tribunal (TJMG)."""
    try:
        import keyring
        for chave in (instancia_id, tribunal):
            if chave:
                u = keyring.get_password(PREFIXO + chave, cpf)
                if u:
                    return u
    except Exception:
        pass
    return None


def apagar_do_tribunal(cpf, tribunal):
    """Autenticadores de um tribunal só, inclusive o próprio do 2º grau (TJMG e TJMG-2G)."""
    import keyring
    todas = chaves_guardadas(cpf)
    saem = [k for k in todas if k == tribunal or k.startswith(tribunal + "-")]
    for k in saem:
        if keyring.get_password(PREFIXO + k, cpf):
            keyring.delete_password(PREFIXO + k, cpf)
    if saem:
        keyring.set_password(INDICE, cpf, json.dumps([k for k in todas if k not in saem]))


def apagar_contas(cpf):
    import keyring
    for chave in chaves_guardadas(cpf):
        try:
            keyring.delete_password(PREFIXO + chave, cpf)
            print(f"  apagado do Gerenciador de Credenciais: autenticador {chave}")
        except Exception:
            pass
    try:
        keyring.delete_password(INDICE, cpf)
    except Exception:
        pass
