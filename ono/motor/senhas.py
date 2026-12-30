# -*- coding: utf-8 -*-
"""
Até três senhas para o mesmo login: a de Acessos (Senha 1) e as duas da aba Senhas (2 e 3).

  1. Cada senha vai uma vez só em cada login. A que entrou passa a ser a primeira.
  2. Senha recusada não vai de novo, nem em outra execução, até a pessoa guardar outra ou mandar tentar de novo.
  3. Site que avisa bloqueio, poucas tentativas ou captcha para tudo na hora, mesmo sobrando senha.
As senhas ficam no Gerenciador de Credenciais. O arquivo de cada login guarda só marcas, feitas com uma chave
que também fica no cofre: por ele não dá para descobrir nem conferir senha.
"""
import datetime as dt, hashlib, hmac, json, os, re, secrets, time

import robo_pauta as rp

SERVICO = "robo-pje-senhas-extras"    # usuário = "<cpf>:2" e "<cpf>:3"
SERVICO_CHAVE = "robo-pje-senhas-marca"
NUMEROS = (2, 3)
PASTA = os.path.join(rp.DADOS, "senhas")
PDPJ = "PDPJ"                          # uma conta só para todo PJe; no eproc, cada tribunal tem a sua


# ------------------------------------------------------------------ cofre
def extra(cpf, n):
    try:
        import keyring
        return keyring.get_password(SERVICO, f"{cpf}:{n}")
    except Exception:
        return None


def guardar(cpf, n, senha):
    import keyring
    keyring.set_password(SERVICO, f"{cpf}:{n}", senha)


def apagar(cpf, n):
    import keyring
    if keyring.get_password(SERVICO, f"{cpf}:{n}"):
        keyring.delete_password(SERVICO, f"{cpf}:{n}")


def apagar_tudo(cpf):
    import keyring, shutil
    for serv, usuario in [(SERVICO, f"{cpf}:{n}") for n in NUMEROS] + [(SERVICO_CHAVE, cpf)]:
        try:
            keyring.delete_password(serv, usuario)
        except Exception:
            pass
    shutil.rmtree(PASTA, ignore_errors=True)


def candidatas(cpf, atual):
    """[(número, senha)], sem repetir a mesma senha. A 1 é a de Acessos: a do tribunal ou, sem ela, a geral."""
    lista = []
    for n, s in [(1, atual)] + [(n, extra(cpf, n)) for n in NUMEROS]:
        if s and s not in [x for _, x in lista]:
            lista.append((n, s))
    return lista


def _marca(conta, cpf, senha):
    import keyring
    chave = keyring.get_password(SERVICO_CHAVE, cpf)
    if not chave:
        chave = secrets.token_hex(32)
        keyring.set_password(SERVICO_CHAVE, cpf, chave)
    return hmac.new(chave.encode(), f"{conta}\0{senha}".encode("utf-8"), hashlib.sha256).hexdigest()[:20]


# ------------------------------------------------------------------ o que já aconteceu em cada login
def _arquivo(conta):
    return os.path.join(PASTA, re.sub(r"\W", "", conta) + ".json")


def ler(conta):
    try:
        with open(_arquivo(conta), encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _gravar(conta, d):
    os.makedirs(PASTA, exist_ok=True)
    tmp = f"{_arquivo(conta)}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False)
    for tentativa in range(30):   # no Windows, antivírus ou leitura no mesmo instante nega por um momento
        try:
            os.replace(tmp, _arquivo(conta))
            return
        except PermissionError:
            if tentativa == 29:
                raise
            time.sleep(0.1)


def contas():
    try:
        return sorted(a[:-5] for a in os.listdir(PASTA) if a.endswith(".json"))
    except OSError:
        return []


def proxima(conta, cpf, atual, ja_foram=()):
    """(número, senha) da próxima a enviar, ou None quando não sobra nenhuma que possa ir."""
    d = ler(conta)
    if d.get("parada"):
        return None
    lista = candidatas(cpf, atual)
    try:
        marcas = {n: _marca(conta, cpf, s) for n, s in lista}
    except Exception:   # sem o cofre não dá para lembrar o que já foi recusado: vai só a de sempre
        lista, marcas = lista[:1], {}
    lista = [(n, s) for n, s in lista if marcas.get(n) not in d.get("recusadas", []) and s not in ja_foram]
    lista.sort(key=lambda x: marcas.get(x[0]) != d.get("boa") if d.get("boa") else 0)
    return lista[0] if lista else None


def recusou(conta, cpf, senha):
    """Anota a recusa. False quando não deu para anotar: aí nenhuma outra senha pode ir."""
    try:
        d, m = ler(conta), _marca(conta, cpf, senha)
        d["recusadas"] = [x for x in d.get("recusadas", []) if x != m][-9:] + [m]
        d.pop("duvida", None)
        if d.get("boa") == m:
            d.pop("boa")
        _gravar(conta, {**d, "em": dt.datetime.now().isoformat(timespec="seconds")})
        return True
    except Exception as e:
        rp.log(f"  (não consegui anotar a senha recusada: {e.__class__.__name__})")
        return False


def na_duvida(conta, cpf, senha):
    """A tela de senha voltou sem dizer por quê. Uma vez pode ser falha do site; na segunda, conta como recusa."""
    try:
        d, m = ler(conta), _marca(conta, cpf, senha)
        if d.get("duvida") == m:
            recusou(conta, cpf, senha)
        else:
            _gravar(conta, {**d, "duvida": m})
    except Exception as e:
        rp.log(f"  (não consegui anotar a resposta do site: {e.__class__.__name__})")


def aceitou(conta, cpf, senha):
    try:
        _gravar(conta, {"boa": _marca(conta, cpf, senha), "em": dt.datetime.now().isoformat(timespec="seconds")})
    except Exception as e:
        rp.log(f"  (não consegui anotar a senha que entrou: {e.__class__.__name__})")


def parar(conta, motivo):
    try:
        _gravar(conta, {**ler(conta), "parada": motivo, "em": dt.datetime.now().isoformat(timespec="seconds")})
    except OSError as e:
        rp.log(f"  (não consegui anotar a parada: {e.__class__.__name__})")


def liberar(conta):
    """A pessoa resolveu no site e mandou tentar de novo: cada senha volta a ter uma tentativa."""
    d = ler(conta)
    if d:
        _gravar(conta, {k: d[k] for k in ("boa", "em") if k in d})


def esquecer(cpf, senha):
    """A pessoa guardou esta senha agora: ela volta a ter uma tentativa em cada login. As outras recusadas continuam recusadas."""
    for conta in contas():
        d = ler(conta)
        m = _marca(conta, cpf, senha)
        if m in d.get("recusadas", []):
            d["recusadas"].remove(m)
            _gravar(conta, d)


def numero(conta, cpf, atual, marca):
    """Qual das senhas de hoje é a dessa marca. None quando ela já foi trocada."""
    return next((n for n, s in candidatas(cpf, atual) if _marca(conta, cpf, s) == marca), None)


# ------------------------------------------------------------------ o que o site respondeu
_QUEM = r"(?:conta|usuári\w*|acesso|login|cadastro|senha)"
_NUMERO = {"uma": 1, "duas": 2, "três": 3, "última": 1, "ultima": 1}


def suspensa(texto):
    """Aviso de conta ou acesso bloqueado. "Prazos suspensos", comum no recesso, não é isso."""
    t = " ".join((texto or "").lower().split())
    return "bloquead" in t or bool(re.search(rf"{_QUEM}[^.]{{0,40}}suspens|suspens[^.]{{0,25}}{_QUEM}", t))


def poucas(texto):
    """O site disse que faltam uma ou duas tentativas, ou que elas acabaram."""
    t = " ".join((texto or "").lower().split())
    achados = re.findall(r"(\d+|uma|duas|três|última|ultima)\s+tentativas?", t) + re.findall(r"tentativas?\s+restantes?\D{0,5}(\d+)", t)
    return any(_NUMERO.get(x, int(x) if x.isdigit() else 9) <= 2 for x in achados) or bool(re.search(r"tentativas?[^.]{0,25}(esgotad|excedid)|(excedeu|excesso|limite|número máximo)[^.]{0,25}tentativas?", t))


def recusada(texto):
    return bool(re.search(r"inválid|invalid|incorret|não conferem?|não coincid|não autenticad|senha errada", (texto or "").lower()))


JS_CAPTCHA = """() => [...document.querySelectorAll('.g-recaptcha, .h-captcha, img[src*="captcha" i], img[id*="captcha" i], input[name*="captcha" i]:not([type=hidden]), input[id*="captcha" i]:not([type=hidden]), iframe[src*="captcha" i]')]
  .some(e => { const r = e.getBoundingClientRect(); return r.width > 40 && r.height > 20 && !e.closest('.grecaptcha-badge') && getComputedStyle(e).visibility !== 'hidden'; })"""


def captcha(page):
    try:
        return bool(page.evaluate(JS_CAPTCHA))
    except Exception:
        return False


def marcar_pagina(page):
    """Deixa um sinal na página antes de enviar: enquanto ele estiver lá, o site ainda não respondeu."""
    try:
        page.evaluate("() => { document.documentElement.dataset.ono = '1'; }")
    except Exception:
        pass


def mesma_pagina(page):
    try:
        return bool(page.evaluate("() => document.documentElement.dataset.ono === '1'"))
    except Exception:
        return False


def recusaram(cpf, atual, quem):
    n = len(candidatas(cpf, atual))
    return f"{quem} recusou a senha" if n < 2 else f"{quem} recusou as {n} senhas"
