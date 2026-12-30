"""Configurações que o robô antigo pedia por script, agora preenchidas na tela.

O CPF e as opções ficam em motor\\config.ini (formato que o motor já lê). Senhas e chaves do
autenticador ficam só no Gerenciador de Credenciais do Windows e nunca voltam para a tela.
"""
from __future__ import annotations

import configparser
import io
import os
import re
import threading
from pathlib import Path

from . import caminhos as K

SIM = ("sim", "s", "1", "true")
TRTS = list(range(1, 25))
PJE2 = ["TJPE", "TRF5"]
# ritmo das consultas: opção -> (valor de fábrica, menor, maior, nome na tela). Os tribunais bloqueiam a credencial que consulta demais.
RITMO = {"pje_juntos": (3, 1, 6, "Navegadores no PJe"), "leituras": (6, 1, 6, "Leituras do Claude"), "limite_tribunal": (1500, 50, 1900, "Consultas por tribunal em 30 dias"),
         "lote_por_noite": (40, 1, 500, "Processos do lote por noite"), "reuso_min": (60, 0, 720, "Minutos de reaproveitamento"),
         "noite_inicio": (20, 0, 23, "Início da noite"), "noite_fim": (7, 0, 23, "Fim da noite")}


def _te():
    import tribunais_eproc
    return tribunais_eproc


def cpf_valido(c: str) -> bool:
    if len(c) != 11 or len(set(c)) == 1:
        return False
    for n in (9, 10):
        soma = sum(int(c[i]) * (n + 1 - i) for i in range(n))
        if (soma * 10 % 11) % 10 != int(c[n]):
            return False
    return True


def _ini(arquivo: Path | None = None) -> configparser.ConfigParser:
    cfg = configparser.ConfigParser(interpolation=None)
    cfg.read(arquivo or K.CONFIG, encoding="utf-8-sig")
    for s in ("pje", "robo", "eproc", "ono"):
        if not cfg.has_section(s):
            cfg.add_section(s)
    return cfg


def _lista(v: str) -> list[str]:
    return [x.strip().upper() for x in (v or "").replace(";", ",").split(",") if x.strip()]


def cpf() -> str:
    c = "".join(ch for ch in _ini().get("pje", "cpf", fallback="") if ch.isdigit())
    return c if cpf_valido(c) else ""


def _inteiro(v: str, padrao: int, menor: int, maior: int) -> int:
    return min(max(int(v), menor), maior) if v.strip().isdigit() else padrao


def ler() -> dict:
    cfg = _ini()
    sim = lambda s, k, p: cfg.get(s, k, fallback=p).strip().lower() in SIM  # noqa: E731
    trts = [int(x) for x in _lista(cfg.get("ono", "trts", fallback="")) if x.isdigit() and int(x) in TRTS]
    return {
        "usuario_eproc": cfg.get("eproc", "usuario", fallback="").strip(),
        "lembrar_dispositivo": sim("eproc", "lembrar_dispositivo", "sim"),
        "trts": trts or TRTS,
        "eproc": [t for t in _lista(cfg.get("eproc", "tribunais_ativos", fallback="")) if t in _te().TRIBUNAIS],
        "pje2": [t for t in _lista(cfg.get("eproc", "tribunais_pje2", fallback="")) if t in PJE2],
        "usar_astrea": sim("ono", "usar_astrea", "sim"),
        "usar_infinitum": sim("ono", "usar_infinitum", "sim"),
        "usar_drive": sim("ono", "usar_drive", "nao"),   # lê o Drive do escritório: só com a escolha da pessoa
        "pesquisar_avisos": sim("ono", "pesquisar_avisos", "sim"),
        "segundo_plano": sim("ono", "segundo_plano", "sim"),   # fechar a janela não para o programa
        **{k: _inteiro(cfg.get("ono", k, fallback=""), *v[:3]) for k, v in RITMO.items()},
        "pasta_processos": cfg.get("robo", "pasta_processos", fallback="").strip().replace("%%", "%") or str(K.PROCESSOS),
        "pasta_pautas": cfg.get("robo", "pasta_saida", fallback="").strip().replace("%%", "%") or str(K.PAUTAS),
    }


def navegador() -> str:
    """O navegador escolhido no Robô PJe (vem na importação). Vazio: o Edge, como no robô."""
    return _ini().get("robo", "navegador", fallback="").strip().lower()


def salvar(novo: dict) -> None:
    """Confere tudo antes de gravar. Erro sai como ValueError com a frase que aparece na tela."""
    cfg = _ini()
    te = _te()
    if novo.get("cpf"):
        c = "".join(ch for ch in str(novo["cpf"]) if ch.isdigit())
        if not cpf_valido(c):
            raise ValueError("Esse CPF não é válido. Confira os números.")
        cfg.set("pje", "cpf", f"{c[:3]}.{c[3:6]}.{c[6:9]}-{c[9:]}")
    if "usuario_eproc" in novo:
        u = str(novo["usuario_eproc"]).strip().upper().replace(" ", "")
        if u and not u.isalnum():
            raise ValueError("O usuário do eproc tem só letras e números, como PE012345.")
        if u != cfg.get("eproc", "usuario", fallback="").strip():
            _liberar_eproc()   # com outro usuário, a recusa anterior não quer dizer nada
        cfg.set("eproc", "usuario", u)
    if "trts" in novo:
        ts = sorted({int(t) for t in novo["trts"]})
        if not ts or any(t not in TRTS for t in ts):
            raise ValueError("Escolha pelo menos um TRT.")
        cfg.set("ono", "trts", ",".join(map(str, ts)))
    if "eproc" in novo:
        if any(t not in te.TRIBUNAIS for t in novo["eproc"]):
            raise ValueError("Tribunal do eproc desconhecido.")
        cfg.set("eproc", "tribunais_ativos", ", ".join(novo["eproc"]))
    if "pje2" in novo:
        if any(t not in PJE2 for t in novo["pje2"]):
            raise ValueError("Tribunal desconhecido.")
        cfg.set("eproc", "tribunais_pje2", ", ".join(novo["pje2"]))
    for chave, opcao in (("pasta_processos", "pasta_processos"), ("pasta_pautas", "pasta_saida")):
        if chave in novo:
            p = Path(os.path.expandvars(os.path.expanduser(str(novo[chave]).strip().strip('"'))))
            if not p.is_absolute():
                raise ValueError("Informe o caminho completo da pasta, como C:\\Processos.")
            try:
                p.mkdir(parents=True, exist_ok=True)
            except OSError:
                raise ValueError(f"Não consegui criar ou abrir a pasta {p}.") from None
            cfg.set("robo", opcao, str(p))
    for k, (_, menor, maior, nome) in RITMO.items():
        if k in novo:
            v = str(novo[k]).strip()
            if not v.isdigit() or not menor <= int(v) <= maior:
                raise ValueError(f"{nome}: escreva um número de {menor} a {maior}.")
            cfg.set("ono", k, str(int(v)))
    for s, k in (("eproc", "lembrar_dispositivo"), ("ono", "usar_astrea"), ("ono", "usar_infinitum"), ("ono", "usar_drive"), ("ono", "pesquisar_avisos"), ("ono", "segundo_plano")):
        if k in novo:
            cfg.set(s, k, "sim" if novo[k] else "nao")
    _gravar(cfg)


_gravando = threading.Lock()


def _gravar(cfg: configparser.ConfigParser) -> None:
    # o motor lê com o ConfigParser comum: % precisa estar dobrado
    for s in cfg.sections():
        for k, v in cfg.items(s):
            cfg.set(s, k, v.replace("%%", "%").replace("%", "%%"))
    K.CONFIG.parent.mkdir(parents=True, exist_ok=True)
    with _gravando:   # a tela e a fila podem gravar ao mesmo tempo
        tmp = K.CONFIG.with_suffix(".tmp")
        f = io.StringIO()
        f.write("; Configuração do ONO neste computador. NÃO envie este arquivo a ninguém.\n; As senhas não ficam aqui.\n\n")
        cfg.write(f)
        try:
            if K.CONFIG.read_text(encoding="utf-8") == f.getvalue():   # nada mudou: não mexe no arquivo que outro navegador pode estar lendo
                return
        except (OSError, ValueError):
            pass
        tmp.write_text(f.getvalue(), encoding="utf-8")
        K.trocar(tmp, K.CONFIG)


# ------------------------------------------------------------------ trazer do robô antigo
def robo_antigo() -> Path | None:
    casa = Path(os.environ.get("USERPROFILE") or Path.home())
    for p in ("OneDrive/Documentos/Robo-PJe", "Documents/Robo-PJe", "OneDrive/Documents/Robo-PJe",
              "OneDrive/Documentos 1/Robo-PJe - KIT DE INSTALACAO/Robo-PJe"):
        if (casa / p / "config.ini").exists():
            return casa / p
    return None


def no_onedrive(pasta: str) -> bool:
    p = os.path.expandvars(os.path.expanduser(pasta)).replace("\\", "/").lower()
    raizes = [os.environ.get(v, "").replace("\\", "/").lower().rstrip("/") for v in ("OneDrive", "OneDriveCommercial", "OneDriveConsumer")]
    return any(x.startswith("onedrive") for x in p.split("/")) or any(r and (p + "/").startswith(r + "/") for r in raizes)


def importar() -> None:
    """Copia CPF, usuário do eproc, tribunais e pastas do robô antigo. Não altera nada nele.

    Pasta do OneDrive não vem junto: o ONO trabalha no disco do computador."""
    origem = robo_antigo()
    if not origem:
        raise ValueError("Não achei o Robô PJe configurado neste computador.")
    velho, novo = _ini(origem / "config.ini"), _ini()
    for s in ("pje", "robo", "eproc"):
        for k, v in velho.items(s):
            if k in ("pasta_processos", "pasta_saida") and no_onedrive(v):
                continue
            if v.strip() and not (s == "pje" and "000.000.000-00" in v):
                novo.set(s, k, v)
    _gravar(novo)


# ------------------------------------------------------------------ senhas (Gerenciador de Credenciais)
def _cpf_ou_erro() -> str:
    c = cpf()
    if not c:
        raise ValueError("Guarde primeiro o CPF.")
    return c


def guardar_senha(senha: str) -> None:
    import keyring
    import robo_pauta as rp
    if not senha:
        raise ValueError("Digite a senha.")
    c = _cpf_ou_erro()
    keyring.set_password(rp.SERVICO_SENHA, c, senha)
    _senha_nova(c, senha)


def guardar_senha_eproc(tribunal: str, senha: str) -> None:
    import robo_eproc
    if tribunal not in _te().TRIBUNAIS:
        raise ValueError("Tribunal desconhecido.")
    if not senha:
        raise ValueError("Digite a senha.")
    import senhas
    c = _cpf_ou_erro()
    robo_eproc.guardar_senha_tribunal(c, tribunal, senha)
    senhas.esquecer(c, senha)
    _sem_parada(tribunal)


# ------------------------------------------------------------------ Senha 2 e Senha 3
def _senha_nova(c: str, senha: str) -> None:
    """Senha guardada agora vale uma tentativa nova em cada login. As que já foram recusadas continuam sem ir."""
    import senhas
    senhas.esquecer(c, senha)
    _soltar_trava()


def _soltar_trava() -> None:
    for f in (K.BLOQUEIO, K.DADOS_MOTOR / "alerta_bloqueio.json"):
        f.unlink(missing_ok=True)


def _sem_parada(conta: str) -> None:
    """A pessoa guardou a senha deste tribunal: o aviso do site que parou tudo foi resolvido, mas as recusadas não voltam."""
    import senhas
    d = senhas.ler(conta)
    if d.pop("parada", None):
        senhas._gravar(conta, d)


def _liberar_eproc() -> None:
    import senhas
    for t in _te().TRIBUNAIS:
        senhas.liberar(t)


def guardar_extra(n: int, senha: str) -> None:
    import robo_pauta as rp
    import senhas
    if n not in senhas.NUMEROS:
        raise ValueError("Só há lugar para três senhas.")
    if not senha:
        raise ValueError("Digite a senha.")
    c = _cpf_ou_erro()
    iguais = [k for k, s in [(1, rp.obter_senha(c))] + [(k, senhas.extra(c, k)) for k in senhas.NUMEROS if k != n] if s == senha]
    if iguais:
        raise ValueError(f"Essa é igual à Senha {iguais[0]}. Guarde uma diferente.")
    senhas.guardar(c, n, senha)
    if K.BLOQUEIO.exists() and not re.search(r"BLOQUEADA|tentativas|captcha", K.BLOQUEIO.read_text(encoding="utf-8", errors="replace")):
        _soltar_trava()   # parou porque as outras não serviram: esta ainda não foi. Aviso do próprio site só a pessoa libera
    senhas.esquecer(c, senha)


def apagar_extra(n: int) -> None:
    import senhas
    if n not in senhas.NUMEROS:
        raise ValueError("Só há lugar para três senhas.")
    senhas.apagar(_cpf_ou_erro(), n)


def tentar_de_novo(conta: str) -> None:
    """A pessoa resolveu no site: cada senha volta a ter uma tentativa neste login."""
    import senhas
    if conta == senhas.PDPJ:
        liberar_login()
    elif conta in _te().TRIBUNAIS:
        senhas.liberar(conta)
    else:
        raise ValueError("Tribunal desconhecido.")


def ver_senhas() -> dict:
    """Para a aba Senhas: o que está guardado e qual delas entrou em cada login. Nunca o conteúdo."""
    import robo_eproc
    import robo_pauta as rp
    import senhas
    c = cpf()
    try:
        geral = rp.obter_senha(c) if c else None
        extras = {str(n): bool(c and senhas.extra(c, n)) for n in senhas.NUMEROS}
        lista = []
        for conta in senhas.contas() if c else []:
            if conta != senhas.PDPJ and conta not in _te().TRIBUNAIS:
                continue
            d = senhas.ler(conta)
            atual = geral if conta == senhas.PDPJ else robo_eproc.senha_do_tribunal(c, conta, geral)
            tem = senhas.candidatas(c, atual)
            marcas = {senhas._marca(conta, c, s): n for n, s in tem}
            ruins = sorted(marcas[m] for m in d.get("recusadas", []) if m in marcas)
            aviso = d.get("parada", "").removeprefix("senha recusada: ")
            parado = K.BLOQUEIO.exists() if conta == senhas.PDPJ else bool(aviso or (ruins and len(ruins) == len(tem)))
            if d.get("boa") or ruins or parado:
                lista.append({"id": conta, "em": d.get("em"), "boa": marcas.get(d.get("boa")), "entrou": bool(d.get("boa")), "ruins": ruins,
                              "parado": parado, "aviso": aviso})
        return {"extras": extras, "logins": sorted(lista, key=lambda x: (not x["parado"], x["id"] != senhas.PDPJ, x["id"]))}
    except Exception:   # noqa: BLE001 - cofre do sistema indisponível
        return {"extras": {}, "logins": []}


def pjes() -> list[str]:
    import robo_pauta as rp
    return rp.PJES


def acessos() -> list[dict]:
    """Um item por login que existe de verdade. Diz só se a senha e o código estão guardados, nunca o conteúdo."""
    import keyring
    import robo_eproc
    import robo_pauta as rp
    import robo_totp
    cfg, c = _ini(), cpf()
    mascara = lambda u: f"{u[:3]}.***.***-{u[-2:]}" if len(u) == 11 and u.isdigit() else u  # noqa: E731
    try:
        senha, codigos = bool(c and keyring.get_password(rp.SERVICO_SENHA, c)), robo_totp.chaves_guardadas(c) if c else []
    except Exception:   # noqa: BLE001 - cofre do sistema indisponível
        return []
    lista = [{"id": "PDPJ", "usuario": mascara(c), "senha": senha, "codigo": bool(c and robo_totp.uri_guardada(c)), "proprio": bool(c)}]
    for t in rp.PJES:   # a conta e o autenticador são os do PJe; só a senha pode ser própria
        s = bool(c and rp.senha_do_pje(c, t))
        lista.append({"id": t, "usuario": mascara(c), "senha": s, "codigo": lista[0]["codigo"], "proprio": s})
    for t in _te().TRIBUNAIS:
        proprio = cfg.get("eproc", f"usuario_{t}", fallback="").strip()
        s, k = bool(c and robo_eproc.senha_do_tribunal(c, t)), any(x == t or x.startswith(t + "-") for x in codigos)
        lista.append({"id": t, "usuario": mascara(proprio or cfg.get("eproc", "usuario", fallback="").strip() or c),
                      "senha": s, "codigo": k, "proprio": bool(proprio or s or k)})
    if "PROJUDI" in codigos:
        lista.append({"id": "PROJUDI", "usuario": "", "senha": False, "codigo": True, "proprio": True})
    return lista


def guardar_acesso(tribunal: str, usuario: str, senha: str) -> None:
    """Guarda o usuário, a senha ou os dois. O que ficar em branco continua como estava."""
    usuario = "".join(usuario.split()).upper()
    import robo_pauta as rp
    if tribunal in rp.PJES:
        if not senha:
            raise ValueError("Digite a senha.")
        rp.guardar_senha_pje(_cpf_ou_erro(), tribunal, senha)
        _senha_nova(_cpf_ou_erro(), senha)
        return
    if tribunal != "PDPJ" and tribunal not in _te().TRIBUNAIS:
        raise ValueError("Escolha o tribunal da lista.")
    if not usuario and not senha:
        raise ValueError("Digite a senha.")
    if tribunal == "PDPJ":
        if usuario:
            antes = cpf()
            salvar({"cpf": usuario})
            if antes and antes != cpf():   # outra pessoa: o que foi recusado ao CPF anterior não vale para este
                liberar_login()
                _liberar_eproc()
        if senha:
            guardar_senha(senha)
        return
    if senha:
        _cpf_ou_erro()
    if usuario:
        u = re.sub(r"[.\-/]", "", usuario)
        if not u.isalnum():
            raise ValueError("O usuário do eproc tem só letras e números, como PE012345.")
        cfg = _ini()
        if u != cfg.get("eproc", f"usuario_{tribunal}", fallback="").strip():
            import senhas
            senhas.liberar(tribunal)   # com outro usuário, a recusa anterior não quer dizer nada
        cfg.set("eproc", f"usuario_{tribunal}", u)
        _gravar(cfg)
    if senha:
        guardar_senha_eproc(tribunal, senha)


def apagar_do_tribunal(tribunal: str) -> None:
    """Tira o que é só daquele tribunal. Ele volta a usar o usuário e a senha gerais."""
    import robo_eproc
    import robo_pauta as rp
    import robo_totp
    if tribunal in rp.PJES:
        rp.apagar_senha_pje(_cpf_ou_erro(), tribunal)
        return
    if tribunal not in _te().TRIBUNAIS:
        raise ValueError("Escolha o tribunal da lista.")
    c = _cpf_ou_erro()
    robo_eproc.apagar_senha_tribunal(c, tribunal)
    robo_totp.apagar_do_tribunal(c, tribunal)
    cfg = _ini()
    cfg.remove_option("eproc", f"usuario_{tribunal}")
    _gravar(cfg)


def liberar_login() -> None:
    """A pessoa resolveu no site do PJe: solta a trava, e cada senha volta a ter uma tentativa."""
    import senhas
    senhas.liberar(senhas.PDPJ)
    _soltar_trava()


def apagar_acesso() -> None:
    import shutil
    import robo_pauta as rp
    c = cpf()
    if c:
        rp.apagar_credenciais(c)
    for perfil in ("perfil_tribunal", *(f"perfil_tribunal-{n}" for n in range(2, 10)), "perfil_ono", "perfil_ono-2", "perfil_ono-3", "perfil_astrea_ono", "perfil_navegador", "perfil_chrome_fixo", "perfil_astrea"):
        shutil.rmtree(K.DADOS_MOTOR / perfil, ignore_errors=True)
        shutil.rmtree(K.DADOS_MOTOR / f"{perfil}-reserva", ignore_errors=True)
    (K.DADOS_MOTOR / "astrea_processos.json").unlink(missing_ok=True)
    liberar_login()
    cfg = _ini()
    cfg.remove_option("pje", "cpf")
    _gravar(cfg)


def situacao() -> dict:
    """O que a tela mostra: só se existe, nunca o conteúdo."""
    import keyring
    import robo_eproc
    import robo_pauta as rp
    import robo_totp
    c = cpf()
    try:
        senha = bool(c and (keyring.get_password(rp.SERVICO_SENHA, c) or any(rp.senha_do_pje(c, t) for t in rp.PJES)))
        cofre = True
    except Exception:   # noqa: BLE001 - cofre do sistema indisponível
        senha, cofre = False, False
    bloqueio = K.BLOQUEIO.read_text(encoding="utf-8", errors="replace").strip() if K.BLOQUEIO.exists() else ""
    return {
        "cpf": f"{c[:3]}.***.***-{c[-2:]}" if c else "",
        "senha": senha, "cofre": cofre, "bloqueio": bloqueio,
        "pdpj_2fa": bool(c and cofre and robo_totp.uri_guardada(c)),
        "eproc_2fa": robo_totp.chaves_guardadas(c) if c and cofre else [],
        "eproc_senhas": [t for t in _te().TRIBUNAIS if c and cofre and robo_eproc.senha_do_tribunal(c, t)],
        "robo_antigo": bool(robo_antigo()),
        "pronto": bool(c and senha),
    }
