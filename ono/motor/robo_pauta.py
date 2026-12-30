# -*- coding: utf-8 -*-
"""
Robô da Pauta de Audiências — 24 TRTs (PJe "Minha Pauta")
Kit de instalação para escritórios de advocacia. Cada escritório usa as PRÓPRIAS
credenciais: nada aqui vem preenchido e nada é enviado a terceiros.

O que faz:
  1. Abre o PJe de cada TRT (1 ao 24) no navegador do ONO (navegador.py).
  2. Se o TRT pedir login, entra pelo PDPJ com o CPF do config.ini e a senha guardada
     no Gerenciador de Credenciais do Windows (nunca em texto puro).
  3. Consulta a "Minha Pauta" (audiências DESIGNADAS) no período.
  4. Gera uma planilha única + aba de conferência (quantas por TRT e se algum falhou).

Período padrão: da próxima segunda-feira até a sexta da semana seguinte
(rodando numa quinta 08/10 -> 12/10 a 23/10). Para outro período:
    python robo_pauta.py --inicio 2026-10-12 --fim 2026-10-23
Para rodar só alguns TRTs:
    python robo_pauta.py --trts 2,15
Todas as situações (realizadas, canceladas, redesignadas), para períodos passados:
    python robo_pauta.py --inicio 2026-09-01 --fim 2026-09-30 --todas-situacoes
Testar o login (sem consultar nada):
    python robo_pauta.py --testar-login 2
"""
import argparse
import configparser
import datetime as dt
import functools
import getpass
import json
import os
import re
import sys
import time
import traceback
from urllib.parse import urlparse, parse_qs

SISTEMA = os.path.dirname(os.path.abspath(__file__))
PASTA = os.environ.get("ONO_MOTOR") or os.path.dirname(SISTEMA)                      # pasta principal do kit (onde ficam os .bat)
DADOS = os.path.join(PASTA, "dados_locais")           # perfil do navegador, log, status: NUNCA compartilhar
os.makedirs(DADOS, exist_ok=True)
SERVICO_SENHA = "robo-pauta-pje"
SERVICO_TOTP = "robo-pauta-pje-totp"
SSO_HOST = "sso.cloud.pje.jus.br"
NAV = os.environ.get("ONO_NAV") or "1"          # qual dos navegadores do ONO é este
SUFIXO = "" if NAV == "1" else f"-{NAV}"         # cada navegador tem o seu perfil e os seus arquivos de resultado
AVISO_BLOQUEIO = os.path.join(DADOS, "PDPJ_SENHA_BLOQUEADA.txt")   # enquanto existir, o robô não envia a senha do PDPJ

TODAS_SITUACOES = False
DIAS = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]

JS_PAUTA = """
async ([ini, fim]) => {
  let out = [], p = 1, total = null;
  for (let tent = 0; tent < 200; tent++) {
    const url = `/pje-comum-api/api/pauta-usuarios-externos?dataFim=${fim}&dataInicio=${ini}` +
                `&codigoSituacao=M&numeroPagina=${p}&tamanhoPagina=100&ordenacao=asc`;
    const r = await fetch(url, {credentials: 'include'});
    if (!r.ok) return {erro: 'HTTP ' + r.status};
    const j = await r.json();
    total = j.totalRegistros ?? 0;
    out.push(...(j.resultado || []));
    if (!j.qtdPaginas || p >= j.qtdPaginas) break;
    p++;
  }
  return {total, itens: out};
}
"""

JS_LOGADO = """
async () => {
  try {
    const r = await fetch('/pje-seguranca/api/token/perfis', {credentials: 'include'});
    return r.status;
  } catch (e) { return 0; }
}
"""


# ----------------------------------------------------------------- utilidades
def log(msg):
    linha = f"[{dt.datetime.now():%H:%M:%S}] {msg}"
    print(linha, flush=True)
    with open(os.path.join(DADOS, "robo.log"), "a", encoding="utf-8") as f:
        f.write(linha + "\n")


def periodo_padrao(hoje=None):
    hoje = hoje or dt.date.today()
    dias_ate_segunda = (7 - hoje.weekday()) % 7 or 7
    seg = hoje + dt.timedelta(days=dias_ate_segunda)
    return seg, seg + dt.timedelta(days=11)


def ler_config():
    cfg = configparser.ConfigParser()
    caminho = os.path.join(PASTA, "config.ini")
    if not os.path.exists(caminho):
        sys.exit("Falta configurar o acesso. Abra a aba Acessos do ONO.")
    cfg.read(caminho, encoding="utf-8")
    return cfg


def obter_senha(cpf):
    import keyring
    return keyring.get_password(SERVICO_SENHA, cpf)


SERVICO_SENHA_PJE = "robo-pje-pje-senha"   # senha só de um PJe (usuário = "<cpf>:TRT6"); sem ela, vale a geral
PJES = [f"TRT{n}" for n in range(1, 25)] + ["TST", "TJPE", "TRF5"]


def senha_do_pje(cpf, tribunal, padrao=None):
    try:
        import keyring
        return keyring.get_password(SERVICO_SENHA_PJE, f"{cpf}:{tribunal}") or padrao
    except Exception:
        return padrao


def guardar_senha_pje(cpf, tribunal, senha):
    import keyring
    keyring.set_password(SERVICO_SENHA_PJE, f"{cpf}:{tribunal}", senha)


def apagar_senha_pje(cpf, tribunal):
    import keyring
    if keyring.get_password(SERVICO_SENHA_PJE, f"{cpf}:{tribunal}"):
        keyring.delete_password(SERVICO_SENHA_PJE, f"{cpf}:{tribunal}")


def pasta_saida(cfg, chave, padrao):
    p = cfg.get("robo", chave, fallback="").strip() if cfg.has_section("robo") else ""
    p = os.path.expandvars(os.path.expanduser(p)) if p else os.path.join(PASTA, padrao)
    os.makedirs(p, exist_ok=True)
    return p


def cpf_do_config(cfg):
    cpf = "".join(ch for ch in cfg.get("pje", "cpf", fallback="") if ch.isdigit())
    if len(cpf) != 11 or cpf == "0" * 11:
        sys.exit("CPF não configurado. Abra a aba Acessos do ONO.")
    return cpf


def abrir_contexto(pw, cfg, visivel=None, **extra):
    """Abre o navegador como o Robô PJe abre, com um perfil próprio (dados_locais\\perfil_tribunal).
    O perfil_ono, das versões até a 1.9.0, era de outro navegador e não serve para este."""
    import navegador
    return navegador.abrir_tribunal(pw, os.path.join(DADOS, "perfil_tribunal" + SUFIXO), qual_navegador(cfg), **extra)


def qual_navegador(cfg):
    return (cfg.get("robo", "navegador", fallback="") or "").strip().lower() if cfg is not None else ""


def abrir_impressor(pw):
    import navegador
    return navegador.abrir_impressor(pw)


def apagar_credenciais(cpf):
    """Remove deste computador a senha, a chave do autenticador e o perfil do navegador do robô."""
    import keyring, shutil
    for serv in (SERVICO_SENHA, SERVICO_TOTP):
        try:
            keyring.delete_password(serv, cpf)
            print(f"  apagado do Gerenciador de Credenciais: {serv}")
        except Exception:
            print(f"  (nada guardado em {serv})")
    for t in PJES:
        try:
            apagar_senha_pje(cpf, t)
        except Exception:
            pass
    try:
        import robo_totp
        robo_totp.apagar_contas(cpf)  # autenticadores do eproc/Projudi
    except Exception:
        pass
    import senhas
    senhas.apagar_tudo(cpf)  # Senha 2, Senha 3 e o que já aconteceu em cada login
    try:
        import robo_eproc
        robo_eproc.apagar_senhas_tribunais(cpf)  # senhas próprias de cada eproc
    except Exception:
        pass
    for perfil in (os.path.join(DADOS, p) for p in ("perfil_tribunal", *(f"perfil_tribunal-{n}" for n in range(2, 10)), "perfil_ono", "perfil_ono-2", "perfil_ono-3", "perfil_navegador")):
        if not os.path.exists(perfil):
            continue
        shutil.rmtree(perfil, ignore_errors=True)
        print("  perfil do navegador do robô apagado (sessões e cookies do PJe)")
    print("Pronto. Para usar de novo, abra a aba Acessos do ONO.")


def configurar_senha(cpf):
    import keyring
    print(f"Digite a senha do PJe/PDPJ do CPF {cpf[:3]}.***.***-{cpf[-2:]} (não aparece na tela):")
    s1 = getpass.getpass("Senha: ")
    s2 = getpass.getpass("Repita a senha: ")
    if not s1 or s1 != s2:
        sys.exit("As senhas não conferem. Rode de novo.")
    keyring.set_password(SERVICO_SENHA, cpf, s1)
    print("Senha guardada no Gerenciador de Credenciais do Windows.")


# ----------------------------------------------------------------- login
class Vez:
    """Um navegador por vez na tela de senha do PDPJ. Assim uma senha errada é enviada uma vez só, e não três,
    e o mesmo código do autenticador não vai duas vezes. O Windows solta a trava sozinho se o processo cair."""
    def __init__(self):
        self.arq, self.enviou, self.login = None, False, None
        self.nota = os.path.join(DADOS, "ultimo_login.json")

    def _tentar(self):
        f = open(os.path.join(DADOS, "vez_do_login.lock"), "a+")
        try:
            if os.name == "nt":
                import msvcrt
                f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return f
        except OSError:
            f.close()
            return None

    def pegar(self, page, login, ate_s=330):
        """True quando é a vez deste navegador. O tempo de espera não conta no prazo do login."""
        self.login = login
        if self.arq:
            return True
        inicio = time.time(); avisei = False
        while time.time() - inicio < ate_s:
            self.arq = self._tentar()
            if self.arq:
                login.folga += time.time() - inicio
                return True
            if not avisei:
                log("  esperando outro navegador do ONO terminar o login"); avisei = True
            page.wait_for_timeout(500)
        login.folga += time.time() - inicio
        return False

    def outro_nao_entrou(self):
        """Outro navegador enviou a senha há pouco e o PDPJ não deixou entrar: não mandar de novo daqui."""
        try:
            with open(self.nota, encoding="utf-8") as f:
                d = json.load(f)
            return d.get("nav") != NAV and time.time() - d.get("em", 0) < 600
        except Exception:
            return False

    def soltar(self, entrou):
        try:
            if entrou and self.enviou and os.path.exists(self.nota):
                os.remove(self.nota)
            elif self.enviou and not entrou:
                with open(self.nota, "w", encoding="utf-8") as f:
                    json.dump({"nav": NAV, "em": time.time()}, f)
        except OSError:
            pass
        if entrou and self.login is not None:
            self.login.senha_aceita()
        self.enviou, self.login = False, None
        if self.arq:
            self.arq.close(); self.arq = None


VEZ = Vez()


def com_vez(entrar):
    """Quem entra num tribunal devolve a vez no fim, tenha entrado ou não."""
    @functools.wraps(entrar)
    def fazer(*a, **k):
        entrou = False
        try:
            entrou = entrar(*a, **k)
            return entrou
        finally:
            VEZ.soltar(entrou)
    return fazer


class AcessoRecusado(Exception):
    """O site do tribunal respondeu 403 antes da tela de login. O ONO não disfarça quem é nem insiste: avisa e segue."""


def site_recusou(page, resp):
    if not resp or resp.status != 403:
        return False
    try:
        return page.locator("input:visible, #btnSsoPdpj").count() == 0
    except Exception:
        return False


class ForaDoAr(Exception):
    pass


def assentar(page, pronto, ate_ms, minimo_ms=300):
    """Espera a página ficar pronta para o próximo passo, no máximo ate_ms. Substitui a espera fixa: site rápido não paga por site lento."""
    fim = time.time() + ate_ms / 1000
    page.wait_for_timeout(minimo_ms)
    while time.time() < fim:
        try:
            if pronto():
                return True
        except Exception:   # a página está trocando
            if page.is_closed():
                raise
        page.wait_for_timeout(200)
    return False


def clicar_e_esperar(page, botao, ate_ms=4000):
    """Clica e espera o site responder com outra página."""
    antes = page.url
    botao.click()
    if assentar(page, lambda: page.url != antes, ate_ms):
        try:
            page.wait_for_load_state("domcontentloaded", timeout=10000)
        except Exception:
            pass


def esquecer_grau(page, host):
    """O PJe guarda um grau por vez nos cookies do tribunal: sem apagar, a consulta seguinte lê o grau anterior.
    O login do PDPJ (SSO) fica, então a senha não vai de novo."""
    dominio = re.escape(host.removeprefix("pje."))
    page.context.clear_cookies(domain=re.compile(rf"(^|\.){dominio}$"))


def limpar_site(page, host, login=None):
    """Tribunal recusou ou deu erro: apaga os cookies e os dados guardados deste site e o cache do navegador do ONO.
    Uma vez por site em cada execução (devolve False na segunda). O ONO continua se identificando como é, e nenhuma senha é reenviada por causa disto."""
    dominio = ".".join(host.split(".")[-3:])
    if login is not None:
        login.limpos = getattr(login, "limpos", set())
        if dominio in login.limpos:
            return False
        login.limpos.add(dominio)
    try:
        page.context.clear_cookies(domain=re.compile(rf"(^|\.){re.escape(dominio)}$"))
        cdp = page.context.new_cdp_session(page)
        cdp.send("Network.clearBrowserCache")
        cdp.send("Storage.clearDataForOrigin", {"origin": f"https://{host}", "storageTypes": "local_storage,indexeddb,service_workers,cache_storage"})
        cdp.detach()
    except Exception as e:
        log(f"  (limpeza de {dominio}: {e.__class__.__name__})")
    log(f"Apaguei os cookies e o cache de {dominio}")
    return True


class Login:
    folga = 0.0   # segundos esperando a vez entre os navegadores; entram no prazo do login

    def __init__(self, cpf, senha, visivel):
        self.cpf = cpf
        self.senha = senha
        self.visivel = visivel
        self.tribunal = ""           # o PJe em que está entrando: decide qual senha vai
        self.senha_recusada = False  # nenhuma senha guardada serve mais: não envia nada (evita bloqueio)
        self.enviada = None          # (número, senha) que está esperando a resposta do PDPJ
        self.ja_foram = []           # senhas recusadas nesta execução desde o último login que entrou: nunca repete
        self._erro_antes = False     # a tela já mostrava erro quando a última senha foi enviada

    def senha_aceita(self):
        """Entrou, ou o PDPJ já pediu o código do autenticador: esta senha é a certa e passa a ser a primeira."""
        if self.enviada:
            import senhas
            senhas.aceitou(senhas.PDPJ, self.cpf, self.enviada[1])
            self.enviada, self.ja_foram = None, []

    def sem_resposta(self):
        """O site não disse se a senha serve: não vale como recusa nem como acerto, e nenhuma outra vai no lugar dela."""
        if self.enviada:
            self.ja_foram.remove(self.enviada[1])
        self.enviada = None

    def esgotou(self, atual, velha):
        """Não sobrou senha para enviar. Só o que vale para todo PJe trava os outros tribunais."""
        import senhas
        if velha or not senhas.proxima(senhas.PDPJ, self.cpf, self.senha):
            return self.suspender(senhas.recusaram(self.cpf, atual, "o PDPJ"))
        self.senha_recusada = True
        log(f"  ! as senhas guardadas para o {self.tribunal} já foram recusadas. Não enviei nenhuma: guarde outra em Acessos.")

    def suspender(self, motivo, page=None):
        """Trava o login do PDPJ para todas as execuções, até a pessoa resolver."""
        self.senha_recusada, self.enviada = True, None
        open(AVISO_BLOQUEIO, "w", encoding="utf-8").write(f"{dt.datetime.now():%d/%m/%Y %H:%M} — {motivo}")
        log(f"  ! {motivo}. Não vou tentar de novo (nem nas próximas execuções) para não piorar o bloqueio.")
        if "BLOQUEADA" in motivo and page is not None:
            try:   # alerta na tela (uma vez por bloqueio)
                import alerta
                cid = parse_qs(urlparse(page.url).query).get("client_id", [""])[0]
                alerta.alertar_bloqueio_pdpj(f"{dt.datetime.now():%d/%m/%Y %H:%M}", cid.replace("-cloud", ""))
            except Exception as e:
                log(f"  (alerta na tela falhou: {e.__class__.__name__})")

    def logado(self, page, host):
        if urlparse(page.url).netloc != host:
            return False
        try:
            return page.evaluate(JS_LOGADO) == 200
        except Exception:
            return False

    def preencher_2fa(self, page):
        """Preenche o código do autenticador (chave do "3 - CONFIGURAR AUTENTICADOR"), como o baixar_processo.py.
        Se o PDPJ recusar uma vez, não tenta de novo e cai no login manual."""
        if getattr(self, "_2fa_recusado", False):
            return False
        try:
            import robo_totp
            uri = robo_totp.uri_guardada(self.cpf)
        except Exception:
            return False
        if not uri:
            return False
        corpo = (page.locator("body").inner_text(timeout=3000) or "").lower()
        if not ("aplicativo de autentica" in corpo or "código apresentado" in corpo):
            return False
        self.senha_aceita()   # só pede o código a quem acertou a senha
        enviado = getattr(self, "_2fa_enviado", 0)
        if enviado and time.time() - enviado < 40 and ("inválid" in corpo or "invalid" in corpo or "incorret" in corpo):
            self._2fa_recusado = True
            log("  ! O PDPJ recusou o código automático. Digite manualmente e confira o autenticador na aba Acessos do ONO.")
            return False
        if enviado and time.time() - enviado < 35:
            return True
        if not VEZ.pegar(page, self):
            return True
        if 30 - (time.time() % 30) < 4:
            page.wait_for_timeout(5000)
        campo = page.locator("input#otp:visible, input[name=otp]:visible, input[autocomplete='one-time-code']:visible, input[type=text]:visible, input[type=number]:visible").first
        if campo.count() == 0:
            return False
        campo.fill(robo_totp.codigo_novo(uri, page.wait_for_timeout))
        self._2fa_enviado = time.time()
        clicar_e_esperar(page, page.locator("#kc-login:visible, button:has-text('VALIDAR'):visible, input[type=submit]:visible").first)
        log("  código do autenticador preenchido automaticamente")
        return True

    def preencher_sso(self, page):
        if self.preencher_2fa(page):
            return
        import senhas
        atual = senha_do_pje(self.cpf, self.tribunal, self.senha)
        if self.senha_recusada or not senhas.candidatas(self.cpf, atual):
            return
        # TRAVA: senha bloqueada/recusada antes -> não envia de novo até alguém apagar o aviso
        if os.path.exists(AVISO_BLOQUEIO):
            self.senha_recusada = True
            log(f"  ! Login do PDPJ suspenso: {open(AVISO_BLOQUEIO, encoding='utf-8').read().strip()} "
                "(resolva na aba Precisa de você do ONO).")
            return
        campo_senha = page.locator("input[type=password]:visible")
        if campo_senha.count() == 0:
            return
        try:
            corpo = (page.locator("body").inner_text(timeout=3000) or "").lower()
        except Exception:
            corpo = ""
        if time.time() < getattr(self, "_sem_reenvio_ate", 0):
            return   # já enviei neste TRT e o formulário voltou: não reenvio aqui (aguarda login manual)
        erro_explicito = "bloquead" in corpo or page.locator("text=/inválid|incorret/i").count() > 0
        if self.enviada and self._erro_antes and senhas.mesma_pagina(page):
            erro_explicito = False
        if self.enviada and (self._erro_antes or not erro_explicito) and senhas.mesma_pagina(page) and time.time() - self._senha_enviada < 30:
            return   # a página ainda é a de antes do envio (e o erro nela, se houver, é da senha anterior): o PDPJ não respondeu sobre esta
        if not erro_explicito and (self.enviada or time.time() - getattr(self, "_senha_enviada", 0) < 60):
            # o formulário voltou SEM mensagem de erro (falha do PDPJ, não senha errada): não trava tudo,
            # só deixa de reenviar neste TRT; o próximo TRT tenta normalmente
            self._sem_reenvio_ate = time.time() + 90
            self.sem_resposta()
            log(f"  ! o PDPJ devolveu a tela de senha sem erro ({' '.join(corpo.split())[:120]}); não reenvio neste TRT.")
            return
        velha = self.enviada
        if erro_explicito:
            # esta senha NUNCA vai de novo. A próxima só vai se o site não avisou bloqueio, poucas tentativas nem captcha
            anotou = bool(velha) and senhas.recusou(senhas.PDPJ, self.cpf, velha[1])
            motivo = ("senha BLOQUEADA no PDPJ" if "bloquead" in corpo else "o PDPJ avisou que restam poucas tentativas" if senhas.poucas(corpo)
                      else "o PDPJ pediu captcha depois de recusar a senha" if senhas.captcha(page) else "" if anotou else "o PDPJ recusou a senha")
            if motivo:
                return self.suspender(motivo, page)
        if not senhas.proxima(senhas.PDPJ, self.cpf, atual, self.ja_foram):
            return self.esgotou(atual, velha)
        if not VEZ.pegar(page, self):
            return
        if os.path.exists(AVISO_BLOQUEIO):   # recusaram a senha a outro navegador enquanto este esperava
            self.senha_recusada = True
            return
        if VEZ.outro_nao_entrou():
            self._sem_reenvio_ate = time.time() + 300
            log("  ! outro navegador do ONO enviou a senha há pouco e não entrou; não vou enviar de novo por enquanto.")
            return
        proxima = senhas.proxima(senhas.PDPJ, self.cpf, atual, self.ja_foram)   # lê de novo: outro navegador pode ter descoberto a certa enquanto este esperava
        if not proxima:
            return self.esgotou(atual, velha)
        if velha:
            log(f"  a Senha {velha[0]} não serviu no PJe; tentando a Senha {proxima[0]}")
            self.folga += 20
        elif proxima[0] != 1:
            log(f"  entrando no PJe com a Senha {proxima[0]}")
        senha = proxima[1]
        self.enviada, self._erro_antes = proxima, erro_explicito
        self.ja_foram.append(senha)
        VEZ.enviou = True
        self._senha_enviada = time.time()
        senhas.marcar_pagina(page)
        usuario = page.locator("#username:visible, input[name=username]:visible").first
        usuario.fill(self.cpf)
        campo_senha.first.fill(senha)
        botao = page.locator("#kc-login:visible, button[type=submit]:visible, input[type=submit]:visible").first
        clicar_e_esperar(page, botao)

    @com_vez
    def garantir(self, page, n):
        self.tribunal = f"TRT{n}"
        host = f"pje.trt{n}.jus.br"
        base = f"https://{host}"
        login_url = base + "/primeirograu/login.seam"
        painel_url = base + "/pjekz/painel/usuario-externo"
        while True:
            fora = recusou = 0
            for teste in (base + "/pjekz/", login_url):
                try:
                    resp = page.goto(teste, wait_until="domcontentloaded", timeout=45000)
                    st = resp.status if resp else 0
                except Exception as e:
                    if page.is_closed():
                        raise
                    st = 0
                if st in (0, 404, 500, 502, 503, 504):
                    fora += 1
                elif site_recusou(page, resp):
                    recusou += 1
                else:
                    break
            if fora + recusou < 2 or not limpar_site(page, host, self):
                break
            log(f"TRT-{n}: tentando mais uma vez")
        if recusou and fora + recusou == 2:
            raise AcessoRecusado(f"O site do TRT-{n} recusou o acesso do ONO antes da tela de login (erro 403), mesmo depois de apagar os cookies e o cache")
        if fora == 2:
            raise ForaDoAr(f"O PJe do TRT-{n} está fora do ar")
        inicio_pjekz = time.time()
        ultimo_clique = 0
        limite = time.time() + 90 - self.folga
        def pronta():
            u = page.url
            if urlparse(u).netloc == SSO_HOST:
                return page.locator("input:visible").count() > 0
            if "login.seam" in u:
                return time.time() - ultimo_clique > 8 and page.locator("#btnSsoPdpj").count() > 0
            return self.logado(page, host) or "/primeirograu/" in u
        while time.time() < limite + self.folga:
            assentar(page, pronta, 2000)
            if self.logado(page, host):
                self._senha_enviada = 0   # entrou: o próximo formulário de senha é de outro TRT, não recusa
                return True
            url = page.url
            netloc = urlparse(url).netloc
            if url != getattr(self, '_ult_url', None):
                self._ult_url = url
                try:
                    _t = (page.locator("body").inner_text(timeout=2000) or "")[:160].replace("\n", " ")
                except Exception:
                    _t = "?"
                log(f"  [login] url={url[:140]} | {_t}")
            try:
                if netloc == SSO_HOST:
                    self.preencher_sso(page)
                    continue
                if netloc != host:
                    continue
                corpo = (page.locator("body").inner_text(timeout=3000) or "")[:300].lower()
                if "default backend" in corpo or "404" in corpo[:40] or "acesso-negado" in url:
                    page.goto(login_url, wait_until="domcontentloaded", timeout=60000)
                elif "login.seam" in url:
                    btn = page.locator("#btnSsoPdpj")
                    if btn.count() and time.time() - ultimo_clique > 8:
                        btn.first.click()
                        ultimo_clique = time.time()
                elif "/primeirograu/" in url:
                    # logou pelo sistema antigo: abre o painel novo para gerar o token
                    page.goto(painel_url, wait_until="domcontentloaded", timeout=60000)
                    inicio_pjekz = time.time()
                elif "/pjekz" in url and time.time() - inicio_pjekz > 12:
                    page.goto(login_url, wait_until="domcontentloaded", timeout=60000)
                    inicio_pjekz = time.time()
            except Exception as e:
                if page.is_closed():
                    raise
                log(f"  (aviso no login: {e.__class__.__name__})")
        # último recurso: login manual na janela aberta
        if self.visivel:
            log(f"  >>> TRT-{n}: faça o login manualmente na janela do robô (aguardo até 3 minutos)...")
            limite = time.time() + 180
            while time.time() < limite:
                page.wait_for_timeout(3000)
                if self.logado(page, host):
                    return True
                if netloc_eh(page.url, host) and "/primeirograu/" in page.url and "login.seam" not in page.url:
                    page.goto(painel_url, wait_until="domcontentloaded")
        return False


def testar_login(cfg, cpf, n):
    from playwright.sync_api import sync_playwright
    senha = senha_do_pje(cpf, f"TRT{n}", obter_senha(cpf))
    if not senha:
        print("Nenhuma senha guardada. Abra a aba Acessos do ONO.")
    try:
        import robo_totp
        tem_2fa = bool(robo_totp.uri_guardada(cpf))
    except Exception:
        tem_2fa = False
    log(f"=== Teste de login no TRT-{n} (senha guardada: {'sim' if senha else 'não'}; autenticador: {'sim' if tem_2fa else 'não'})")
    with sync_playwright() as pw:
        ctx, page = abrir_contexto(pw, cfg, True)
        ok = Login(cpf, senha, True).garantir(page, n)
        perfis = None
        if ok:
            try:
                perfis = page.evaluate("""async () => { const r = await fetch('/pje-seguranca/api/token/perfis', {credentials:'include'});
                                          try { return (await r.json()).map(p => p.papel || p.nome || p.descricao || '').filter(Boolean) } catch(e) { return null } }""")
            except Exception:
                perfis = None
        log(f"=== {'LOGIN OK' if ok else 'NÃO CONSEGUI LOGAR'} no TRT-{n}" + (f" • perfis: {', '.join(map(str, perfis))}" if perfis else ""))
        print()
        print("Tudo certo! O robô já consegue entrar no PJe com as suas credenciais." if ok else
              "Não entrou. Confira a senha e o autenticador.")
        page.wait_for_timeout(4000)
        ctx.close()


def netloc_eh(url, host):
    return urlparse(url).netloc == host


# ----------------------------------------------------------------- coleta
def coletar(page, n, ini, fim):
    ultimo_erro = None
    for tentativa in range(3):
        try:
            r = page.evaluate(JS_PAUTA, [ini, fim])
            if "erro" in r:
                ultimo_erro = r["erro"]
            else:
                if r["total"] != len(r["itens"]):
                    ultimo_erro = f"veio {len(r['itens'])} de {r['total']}"
                else:
                    return r["itens"], None
        except Exception as e:
            ultimo_erro = str(e)[:120]
        page.wait_for_timeout(2500)
    return [], ultimo_erro


# Estado (UF) de cada TRT. Os TRTs que abrangem dois estados aparecem com as duas siglas.
UF_TRT = {1: "RJ", 2: "SP", 3: "MG", 4: "RS", 5: "BA", 6: "PE", 7: "CE", 8: "PA/AP", 9: "PR",
          10: "DF/TO", 11: "AM/RR", 12: "SC", 13: "PB", 14: "RO/AC", 15: "SP", 16: "MA",
          17: "ES", 18: "GO", 19: "AL", 20: "SE", 21: "RN", 22: "PI", 23: "MT", 24: "MS"}


def linha(n, a):
    proc = a.get("processo") or {}
    ini = dt.datetime.fromisoformat(a["dataInicio"])
    return {
        "Advogado": "",  # preenchido depois, à mão
        "Data e hora": ini.replace(tzinfo=None),
        "Processo": a.get("nrProcesso") or proc.get("numero"),
        "Partes": " x ".join(p for p in (
            ((a.get("poloAtivo") or {}).get("nome") or "").strip(),
            ((a.get("poloPassivo") or {}).get("nome") or "").strip(),
        ) if p),
        "Tipo de audiência": (a.get("tipo") or {}).get("descricao", "") +
                             (" (2º grau)" if a.get("_grau") == 2 else "") +
                             (f" | {a.get('statusDescricao') or a.get('status') or ''}" if TODAS_SITUACOES else ""),
        "UF": UF_TRT.get(n, f"TRT-{n}"),
        "TRT": n,
    }


# ----------------------------------------------------------------- planilha
def gerar_planilha(caminho, linhas, conferencia, ini, fim):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill, Border, Side
    from openpyxl.utils import get_column_letter

    azul = "1F4E79"
    cab_font = Font(bold=True, color="FFFFFF", name="Calibri")
    cab_fill = PatternFill("solid", fgColor=azul)
    fina = Side(style="thin", color="D9D9D9")
    borda = Border(bottom=fina)

    wb = Workbook()
    ws = wb.active
    ws.title = "Audiências"
    ws["A1"] = f"Pauta de audiências designadas — {ini:%d/%m/%Y} a {fim:%d/%m/%Y}"
    ws["A1"].font = Font(bold=True, size=14, color=azul)
    ws["A2"] = f"Gerada em {dt.datetime.now():%d/%m/%Y %H:%M} • {len(linhas)} audiências • fonte: PJe \"Minha Pauta\" de cada TRT"
    ws["A2"].font = Font(italic=True, color="666666")

    # Modelo da pauta impressa: Advogado (em branco) | Data e hora | Processo | Partes | Tipo | UF
    colunas = ["Advogado", "Data e hora", "Processo", "Partes", "Tipo de audiência", "UF"]
    larguras = [16, 14, 29, 42, 24, 9]
    grade = Side(style="thin", color="000000")
    borda = Border(left=grade, right=grade, top=grade, bottom=grade)
    centro = Alignment(horizontal="center", vertical="center", wrap_text=True)
    for i, c in enumerate(colunas, 1):
        cel = ws.cell(row=4, column=i, value=c)
        cel.font, cel.fill = cab_font, cab_fill
        cel.alignment, cel.border = centro, borda
        ws.column_dimensions[get_column_letter(i)].width = larguras[i - 1]

    for r, l in enumerate(sorted(linhas, key=lambda x: (x["Data e hora"], x["TRT"])), 5):
        for i, c in enumerate(colunas, 1):
            v = l[c]
            if c == "Data e hora":
                # data em cima e hora embaixo, como no modelo impresso
                v = v.strftime("%d/%m/%Y\n%H:%M:%S")
            cel = ws.cell(row=r, column=i, value=v if v != "" else None)
            cel.border, cel.alignment = borda, centro
        ws.row_dimensions[r].height = 15 * max(2, -(-len(l["Partes"]) // 38))
    ws.freeze_panes = "A5"
    if linhas:
        ws.auto_filter.ref = f"A4:{get_column_letter(len(colunas))}{4 + len(linhas)}"

    # impressão: paisagem, cabe na largura da folha, cabeçalho repetido em cada página
    ws.page_setup.orientation = "landscape"
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_title_rows = "4:4"
    ws.print_options.horizontalCentered = True

    wc = wb.create_sheet("Conferência")
    wc["A1"] = "Conferência por tribunal"
    wc["A1"].font = Font(bold=True, size=14, color=azul)
    for i, c in enumerate(["Tribunal", "Situação", "Audiências", "Observação"], 1):
        cel = wc.cell(row=3, column=i, value=c)
        cel.font, cel.fill = cab_font, cab_fill
    for col, w in zip("ABCD", [10, 16, 12, 70]):
        wc.column_dimensions[col].width = w
    vermelho = PatternFill("solid", fgColor="F8CBAD")
    for r, c in enumerate(conferencia, 4):
        wc.cell(row=r, column=1, value=c["trt"])
        wc.cell(row=r, column=2, value=c["situacao"])
        wc.cell(row=r, column=3, value=c["qtd"])
        wc.cell(row=r, column=4, value=c["obs"])
        if c["situacao"] != "OK":
            for i in range(1, 5):
                wc.cell(row=r, column=i).fill = vermelho
    ok = sum(1 for c in conferencia if c["situacao"] == "OK")
    wc.cell(row=5 + len(conferencia), column=1,
            value=f"{ok} de {len(conferencia)} tribunais consultados com sucesso. Linhas em vermelho precisam ser conferidas à mão.").font = Font(bold=True)
    wb.save(caminho)


# ----------------------------------------------------------------- principal
SEGUNDO_GRAU = {2}   # TRTs em que a pauta do 2º grau também é puxada


def trocar_grau(page, login, n):
    """Apaga só os cookies do PJe deste TRT (o SSO do PDPJ fica). O PJe guarda um grau por vez nesses
    cookies: sem apagar, a consulta seguinte lê o grau anterior."""
    page.context.clear_cookies(domain=re.compile(rf"(^|\.)trt{n}\.jus\.br$"))
    login._senha_enviada = 0      # login novo, de outro sistema: não é reenvio
    login._sem_reenvio_ate = 0


def coletar_segundo_grau(page, login, n, ini, fim, brutos, linhas, conferencia):
    import baixar_processo as bp
    nome = f"TRT-{n} 2º grau"
    log(f"{nome}: entrando...")
    try:
        trocar_grau(page, login, n)
        if not bp.entrar_grau(page, login, f"https://pje.trt{n}.jus.br", "segundograu"):
            conferencia.append({"trt": nome, "situacao": "FALHOU LOGIN", "qtd": None,
                                "obs": "Não consegui entrar no 2º grau. Consulte a pauta manualmente."})
            log(f"{nome}: NÃO conseguiu logar.")
            return
        itens, erro = coletar(page, n, ini.isoformat(), fim.isoformat())
        if erro:
            conferencia.append({"trt": nome, "situacao": "ERRO", "qtd": None,
                                "obs": f"Consulta falhou ({erro}). Conferir manualmente."})
            log(f"{nome}: erro na consulta: {erro}")
            return
        for a in itens:
            a["_grau"] = 2
        brutos[n] = brutos.get(n, []) + itens   # mesma chave do TRT: quem lê o JSON usa int(chave)
        linhas += [linha(n, a) for a in itens]
        conferencia.append({"trt": nome, "situacao": "OK", "qtd": len(itens), "obs": ""})
        log(f"{nome}: {len(itens)} audiência(s).")
    except Exception as e:
        conferencia.append({"trt": nome, "situacao": "ERRO", "qtd": None, "obs": f"{e.__class__.__name__}: {str(e)[:150]}"})
        log(f"{nome}: erro inesperado\n{traceback.format_exc()}")
    finally:
        # volta ao 1º grau: é ele que a próxima rodada (e o baixar_processo) espera encontrar
        try:
            trocar_grau(page, login, n)
            if not login.garantir(page, n):
                log(f"  ! {nome}: não voltei ao 1º grau (os cookies do TRT-{n} foram apagados; a próxima rodada faz login de novo).")
        except Exception as e:
            log(f"  ! {nome}: volta ao 1º grau falhou ({e.__class__.__name__}); a próxima rodada faz login de novo.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--inicio")
    ap.add_argument("--fim")
    ap.add_argument("--trts", help="ex.: 2,15 (padrão: 1 a 24)")
    ap.add_argument("--fora-do-ar", default="", help="TRTs que o ONO vai buscar depois: entram só na aba de conferência")
    ap.add_argument("--complemento", action="store_true", help="grava em arquivo próprio, com os TRTs no nome, para não trocar a pauta principal")
    ap.add_argument("--configurar-senha", action="store_true")
    ap.add_argument("--todas-situacoes", action="store_true",
                    help="traz também realizadas, canceladas e redesignadas (útil para períodos passados)")
    ap.add_argument("--testar-login", type=int, metavar="TRT", help="só testa o login no TRT informado")
    ap.add_argument("--apagar-credenciais", action="store_true")
    args = ap.parse_args()

    cfg = ler_config()
    cpf = cpf_do_config(cfg)
    if args.configurar_senha:
        configurar_senha(cpf)
        return
    if args.apagar_credenciais:
        apagar_credenciais(cpf)
        return
    if args.testar_login:
        testar_login(cfg, cpf, args.testar_login)
        return
    global JS_PAUTA, TODAS_SITUACOES
    if args.todas_situacoes:
        JS_PAUTA = JS_PAUTA.replace("&codigoSituacao=M", "")
        TODAS_SITUACOES = True

    senha = obter_senha(cpf)
    if not senha:
        log("Nenhuma senha guardada — abra a aba Acessos do ONO. Vou seguir e pedir login manual quando precisar.")

    visivel = True   # a pessoa entra pela tela do ONO, se precisar
    saida = pasta_saida(cfg, "pasta_saida", "Pautas")

    if args.inicio and args.fim:
        ini, fim = dt.date.fromisoformat(args.inicio), dt.date.fromisoformat(args.fim)
    else:
        ini, fim = periodo_padrao()
    trts = [int(x) for x in args.trts.split(",")] if args.trts else list(range(1, 25))

    log(f"=== Pauta de {ini:%d/%m/%Y} a {fim:%d/%m/%Y} • TRTs: {', '.join(map(str, trts))}")

    from playwright.sync_api import sync_playwright
    login = Login(cpf, senha, visivel)
    linhas, conferencia, brutos = [], [], {}

    with sync_playwright() as pw:
        def abrir():
            return abrir_contexto(pw, cfg, visivel)

        ctx, page = abrir()

        for n in trts:
            log(f"TRT-{n}: entrando...")
            if page.is_closed():
                log("  A janela do robô foi fechada — abrindo de novo.")
                try:
                    page = ctx.new_page()
                except Exception:
                    ctx, page = abrir()
            try:
                try:
                    entrou = login.garantir(page, n)
                except AcessoRecusado as e:
                    conferencia.append({"trt": f"TRT-{n}", "situacao": "ACESSO RECUSADO", "qtd": None, "obs": f"{e}. Consulte a pauta deste TRT manualmente."})
                    log(f"TRT-{n}: o site recusou o acesso (403), pulando.")
                    continue
                except ForaDoAr:
                    conferencia.append({"trt": f"TRT-{n}", "situacao": "TRT FORA DO AR", "qtd": None,
                                        "obs": "O PJe deste TRT não respondeu (erro 404/indisponível). Rode a pauta de novo mais tarde só para o TRT " + str(n)})
                    log(f"TRT-{n}: PJe fora do ar agora — pulando.")
                    continue
                if not entrou:
                    conferencia.append({"trt": f"TRT-{n}", "situacao": "FALHOU LOGIN", "qtd": None,
                                        "obs": "Não consegui entrar. Consulte a pauta deste TRT manualmente."})
                    log(f"TRT-{n}: NÃO conseguiu logar.")
                    continue
                itens, erro = coletar(page, n, ini.isoformat(), fim.isoformat())
                if erro:
                    conferencia.append({"trt": f"TRT-{n}", "situacao": "ERRO", "qtd": None,
                                        "obs": f"Consulta falhou ({erro}). Conferir manualmente."})
                    log(f"TRT-{n}: erro na consulta: {erro}")
                    continue
                brutos[n] = itens
                linhas += [linha(n, a) for a in itens]
                conferencia.append({"trt": f"TRT-{n}", "situacao": "OK", "qtd": len(itens), "obs": ""})
                log(f"TRT-{n}: {len(itens)} audiência(s).")
                if n in SEGUNDO_GRAU:
                    coletar_segundo_grau(page, login, n, ini, fim, brutos, linhas, conferencia)
            except Exception as e:
                conferencia.append({"trt": f"TRT-{n}", "situacao": "ERRO", "qtd": None,
                                    "obs": f"{e.__class__.__name__}: {str(e)[:150]}"})
                log(f"TRT-{n}: erro inesperado\n{traceback.format_exc()}")
        try:
            ctx.close()
        except Exception:
            pass

    falhas = [c["trt"] for c in conferencia if c["situacao"] != "OK"]
    for n in [x for x in args.fora_do_ar.split(",") if x]:
        conferencia.append({"trt": f"TRT-{n}", "situacao": "TRT FORA DO AR", "qtd": None, "obs": "Em manutenção ou fora do ar. O ONO busca quando voltar e grava em outra planilha."})
    so = f" (complemento TRT {', '.join(map(str, trts))})" if args.complemento else ""
    nome = f"Pauta TRTs {ini:%Y-%m-%d} a {fim:%Y-%m-%d}{' (todas as situações)' if args.todas_situacoes else ''}{so}.xlsx"
    caminho = os.path.join(saida, nome)
    gerar_planilha(caminho, linhas, conferencia, ini, fim)
    with open(os.path.join(saida, nome.replace(".xlsx", ".json")), "w", encoding="utf-8") as f:
        json.dump({str(k): v for k, v in brutos.items()}, f, ensure_ascii=False, indent=1, default=str)

    log(f"=== Pronto: {len(linhas)} audiências. Planilha: {caminho}")
    if falhas:
        log(f"=== ATENÇÃO, conferir à mão: {', '.join(falhas)}")
    if os.name == "nt" and not os.environ.get("ROBO_NAO_ABRIR") and \
            cfg.get("robo", "abrir_planilha_no_fim", fallback="sim").lower().startswith("s"):
        os.startfile(caminho)


if __name__ == "__main__":
    main()
