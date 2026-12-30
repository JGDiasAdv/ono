# -*- coding: utf-8 -*-
"""
Robô do eproc — TJRS, TJSC, TJSE, TJRJ, TJMG, TJBA, TJSP, TRF2, TRF4 e TRF6.

Usa o MESMO usuário e senha do PJe/PDPJ (Gerenciador de Credenciais do Windows) e o código
do autenticador de cada tribunal (guardado pelo "3 - CONFIGURAR AUTENTICADOR (QR CODE).bat").
Se o usuário do eproc for diferente do CPF, ponha no config.ini:
    [eproc]
    usuario = RS012345          (vale para todos)
    usuario_TRF4 = RS012345     (só para um tribunal)

Uso:
  py robo_eproc.py --testar-login TJRS            (ou TJRS-2G, TRF4-JFPR...; "todos" testa todos)
  py robo_eproc.py --testar-login TJRS --ate-senha (para na tela do código, sem preenchê-lo)
"""
import argparse, datetime as dt, json, os, re, sys, time, traceback
from urllib.parse import urlparse
import robo_pauta as rp
import robo_totp
import senhas
import tribunais_eproc as te

DADOS = rp.DADOS


def log(m):
    rp.log("[EPROC] " + m)


class SenhaRecusada(Exception):
    """A mensagem diz por que nenhuma senha vai: "senha recusada" ou o aviso do site."""


class ForaDoAr(Exception):
    pass


def usuario_eproc(cfg, cpf, tribunal):
    if cfg.has_section("eproc"):
        for k in (f"usuario_{tribunal}", f"usuario_{tribunal.lower()}", "usuario"):
            v = cfg.get("eproc", k, fallback="").strip()
            if v:
                return v
    return cpf


SERVICO_SENHA_EPROC = "robo-pje-eproc-senha"   # senha própria de um tribunal (usuário = "<cpf>:<TRIB>")


def senha_do_tribunal(cpf, tribunal, padrao=None):
    """Senha específica do eproc daquele tribunal (Gerenciador de Credenciais); senão, a do PDPJ."""
    try:
        import keyring
        s = keyring.get_password(SERVICO_SENHA_EPROC, f"{cpf}:{tribunal}")
        if s:
            return s
    except Exception:
        pass
    return padrao


def guardar_senha_tribunal(cpf, tribunal, senha):
    import keyring
    keyring.set_password(SERVICO_SENHA_EPROC, f"{cpf}:{tribunal}", senha)


def apagar_senha_tribunal(cpf, tribunal):
    import keyring
    if keyring.get_password(SERVICO_SENHA_EPROC, f"{cpf}:{tribunal}"):
        keyring.delete_password(SERVICO_SENHA_EPROC, f"{cpf}:{tribunal}")


def apagar_senhas_tribunais(cpf):
    import keyring
    for t in te.TRIBUNAIS:
        try:
            keyring.delete_password(SERVICO_SENHA_EPROC, f"{cpf}:{t}")
        except Exception:
            pass


def metodo_login(cfg, tribunal):
    """'certificado', 'senha' ou 'certificado,senha' — [eproc] login_<TRIB> tem prioridade sobre [eproc] login."""
    if cfg.has_section("eproc"):
        for k in (f"login_{tribunal}", f"login_{tribunal.lower()}", "login"):
            v = cfg.get("eproc", k, fallback="").strip().lower()
            if v:
                return v
    return "senha"   # sem token físico desde 19/11/2026


JS_ESTADO = r"""() => {
  const vis = e => !!(e && (e.offsetWidth || e.offsetHeight || e.getClientRects().length));
  const q = s => [...document.querySelectorAll(s)].filter(vis);
  const corpo = (document.body ? document.body.innerText : '').slice(0, 4000);
  const links = [...document.querySelectorAll('a[href*="acao="]')].map(a => a.href);
  return {
    url: location.href, titulo: document.title, corpo,
    usuario: q('#txtUsuario, #username, input[name=username], input[name=txtUsuario]').length,
    senha: q('input[type=password], #pwdSenha, #password').length,
    otp: q('#otp, input[name=otp], #txtAcessoCodigo, input[name=txtAcessoCodigo], input[autocomplete="one-time-code"], #txtCodigo, input[name*="odigo" i], input[id*="odigo" i], input[name*="token" i]:not([type=hidden])').length,
    sair: q('a[href*="acao=sair"], a[href*="logout"], #lnkSairSistema, a[title*="Sair" i]').length + links.filter(h => /acao=sair/.test(h)).length,
    nlinks: links.length,
    cert: q('#kc-login-certificate, input[type=button], input[type=submit], button, a').filter(e => /certificado digital/i.test((e.innerText||e.value||'').trim()) && !/como obter|problema/i.test(e.innerText||'')).length,
    captcha: q('img[src*="captcha" i], img[id*="captcha" i], input[name*="captcha" i], input[id*="captcha" i], .g-recaptcha, .h-captcha, iframe[src*="captcha" i]').length,
  };
}"""


class LoginEproc:
    """Uma instância por execução. Guarda o que falhou para não insistir (evita bloqueio da conta)."""

    def __init__(self, cfg, cpf, senha, visivel=True, ate_senha=False):
        self.cfg, self.cpf, self.senha, self.visivel, self.ate_senha = cfg, cpf, senha, visivel, ate_senha
        self.recusados = set()        # tribunais em que nenhuma senha vai mais nesta execução
        self.porque = {}              # tribunal -> o motivo, para a pessoa
        self.enviada = {}             # instância -> (número, senha, hora) que está esperando a resposta
        self.ja_foram = {}            # tribunal -> senhas já enviadas nesta execução desde o último login que entrou
        self.otp_recusado = set()     # tribunais em que o código automático foi recusado
        self.logadas = set()          # instâncias já logadas nesta execução
        # [eproc] login = certificado        -> só token (padrão; não gasta tentativas de senha)
        #                 certificado,senha  -> token e, se não entrar, usuário/senha
        #                 senha              -> só usuário/senha
        #   login_TJRS = senha                 -> vale só para aquele tribunal
        self.forcar_metodo = None     # --metodo na linha de comando
        self.cert_tentado = {}        # instância -> hora do clique em "Certificado Digital"

    def metodo(self, trib):
        return self.forcar_metodo or metodo_login(self.cfg, trib)

    def usa_cert(self, trib):
        return "certificado" in self.metodo(trib)

    def usa_senha(self, trib):
        return "senha" in self.metodo(trib)

    @property
    def usar_cert(self):
        return "certificado" in (self.forcar_metodo or "") or any(self.usa_cert(t) for t in te.TRIBUNAIS)

    # ------------------------------------------------------------------ estado
    def estado(self, page):
        try:
            return page.evaluate(JS_ESTADO)
        except Exception:
            return {"url": page.url, "corpo": "", "usuario": 0, "senha": 0, "otp": 0, "sair": 0, "nlinks": 0}

    @staticmethod
    def tela_perfil(st):
        c = st["corpo"]
        return "Seleção de perfil" in c or "Selecione o usuário/lotação" in c

    @staticmethod
    def logado(st, base):
        host = urlparse(base).netloc
        return (urlparse(st["url"]).netloc == host and "controlador.php" in st["url"] and st["sair"] > 0
                and st["senha"] == 0 and not LoginEproc.tela_perfil(st))

    def escolher_perfil(self, page, inst):
        """Tela 'Seleção de perfil' (ex.: TJSP com PE037219 e PB033998A): escolhe o perfil do
        config.ini ([eproc] perfil_<TRIB> ou perfil; senão o mesmo do usuário), senão o 1º ADVOGADO."""
        trib = inst["tribunal"]
        quer = ""
        if self.cfg.has_section("eproc"):
            for k in (f"perfil_{trib}", "perfil"):
                quer = self.cfg.get("eproc", k, fallback="").strip().upper()
                if quer:
                    break
        quer = quer or usuario_eproc(self.cfg, self.cpf, trib).upper()
        botoes = page.locator("#tblPerfis button[data-descricao]")
        descs = [(b.get_attribute("data-descricao") or "") for b in botoes.all()]
        alvo = next((i for i, d in enumerate(descs) if d.upper().startswith(quer + " ")), None)
        if alvo is None:
            alvo = next((i for i, d in enumerate(descs) if "ADVOGADO" in d.upper()), 0 if descs else None)
        if alvo is None:
            return False
        log(f"  {inst['nome']}: perfil escolhido: {descs[alvo]} (opções: {', '.join(descs)})")
        botoes.nth(alvo).click()
        page.wait_for_timeout(3500)
        return True

    @staticmethod
    def tela_codigo(st):
        c = st["corpo"].lower()
        return st["otp"] > 0 and st["senha"] == 0 and any(k in c for k in ("código", "codigo", "autentica", "dois fatores", "2fa", "token"))

    # ------------------------------------------------------------------ passos
    def preencher_senha(self, page, inst):
        trib = inst["tribunal"]
        if trib in self.recusados:
            raise SenhaRecusada(self.porque.get(trib, "senha recusada"))
        # TRAVA DE SEGURANÇA: cada senha é enviada no máximo UMA vez. Se o formulário voltar depois do envio,
        # a senha conta como recusada. A próxima só vai se o site disser que foi a senha, sem avisar bloqueio,
        # poucas tentativas ou captcha. Recusada não vai de novo nem em outra execução.
        atual, velha = senha_do_tribunal(self.cpf, trib, self.senha), self.enviada.get(inst["id"])
        if velha:
            if senhas.mesma_pagina(page) and time.time() - velha[2] < 30:
                return True   # o tribunal ainda não respondeu
            msg, motivo = self.anotar_recusa(page, inst, self.estado(page))
            if not motivo and senhas.proxima(trib, self.cpf, atual, self.ja_foram[trib]):
                log(f"  {inst['nome']}: a Senha {velha[0]} não serviu; tentando a Senha {senhas.proxima(trib, self.cpf, atual, self.ja_foram[trib])[0]}")
            else:
                log(f"  ! {inst['nome']}: o tribunal não aceitou o usuário/senha{(' (' + msg + ')') if msg else ''}. "
                    f"Não vou tentar de novo para não bloquear a conta.")
                self.desistir(trib, motivo or self.esgotadas(atual))
        if not senhas.candidatas(self.cpf, atual):
            return False
        proxima = senhas.proxima(trib, self.cpf, atual, self.ja_foram.get(trib, ()))
        if not proxima:   # já foram recusadas antes: o site não recebe nenhuma de novo
            motivo = senhas.ler(trib).get("parada")
            log(f"  ! {inst['nome']}: {motivo or self.esgotadas(atual)}. Não enviei nenhuma: resolva na aba Senhas do ONO.")
            self.desistir(trib, motivo or self.esgotadas(atual))
        senha = proxima[1]
        u = page.locator("#txtUsuario:visible, #username:visible, input[name=username]:visible, input[name=txtUsuario]:visible").first
        # no eproc tradicional o campo visível #pwdSenha é de texto (mascarado por script) e o de senha fica escondido
        s = page.locator("#pwdSenha:visible, #password:visible, input[type=password]:visible").first
        if u.count() == 0 or s.count() == 0:
            return False
        u.fill("")
        u.press_sequentially(usuario_eproc(self.cfg, self.cpf, trib), delay=25)
        s.click()
        s.fill("")
        s.press_sequentially(senha, delay=35)
        senhas.marcar_pagina(page)
        self.enviada[inst["id"]] = (*proxima, time.time())   # antes do clique: se algo falhar daqui em diante, esta senha já conta como enviada
        self.ja_foram.setdefault(trib, []).append(senha)
        b = page.locator("#sbmEntrar:visible, #kc-login:visible, button[type=submit]:visible, input[type=submit]:visible, button:has-text('Entrar'):visible").first
        if b.count():
            b.click()
        else:
            s.press("Enter")
        log(f"  {inst['nome']}: usuário e senha enviados" + (f" (Senha {proxima[0]})" if proxima[0] != 1 else ""))
        page.wait_for_timeout(4000)
        return True

    def esgotadas(self, atual):
        n = len(senhas.candidatas(self.cpf, atual))
        return "senha recusada" if n < 2 else f"senha recusada: nenhuma das {n} senhas guardadas entrou"

    def desistir(self, trib, motivo):
        self.recusados.add(trib); self.porque[trib] = motivo
        raise SenhaRecusada(motivo)

    def anotar_recusa(self, page, inst, st):
        """Guarda o que o site respondeu à senha enviada. Devolve (mensagem do site, motivo para parar ou '')."""
        trib, velha = inst["tribunal"], self.enviada.pop(inst["id"], None)
        from urllib.parse import unquote
        msg = unquote(page.url.split("msg=", 1)[1].split("&")[0], encoding="latin-1").replace("+", " ") if "msg=" in page.url else ""
        if not velha:
            return msg, ""
        texto, motivo = f"{msg}. {st['corpo']}", ""
        if senhas.suspensa(texto):
            motivo = "senha recusada: o tribunal avisou que o acesso está bloqueado"
        elif senhas.poucas(texto):
            motivo = "senha recusada: o tribunal avisou que restam poucas tentativas"
        elif st.get("captcha") and senhas.captcha(page):
            motivo = "senha recusada: o tribunal passou a pedir captcha"
        if motivo:
            senhas.recusou(trib, self.cpf, velha[1]); senhas.parar(trib, motivo)
        elif not senhas.recusada(texto):
            motivo = "senha recusada"   # voltou sem dizer por quê: para aqui, sem tentar outra
            senhas.na_duvida(trib, self.cpf, velha[1])
        elif not senhas.recusou(trib, self.cpf, velha[1]):
            motivo = "senha recusada"
        return msg, motivo

    def senha_aceita(self, inst):
        """Entrou, ou o tribunal já pediu o código do autenticador: esta senha é a certa e passa a ser a primeira."""
        velha = self.enviada.pop(inst["id"], None)
        if velha:
            senhas.aceitou(inst["tribunal"], self.cpf, velha[1])
            self.ja_foram.pop(inst["tribunal"], None)

    def preencher_codigo(self, page, inst):
        trib = inst["tribunal"]
        if trib in self.otp_recusado:
            return False
        uri = robo_totp.uri_do_tribunal(self.cpf, inst["id"], trib)
        if not uri:
            return False
        st = self.estado(page)
        corpo = st["corpo"].lower()
        env = getattr(self, "_otp_enviado", {}).get(trib, 0)
        if env and time.time() - env < 40 and any(k in corpo for k in ("inválid", "invalid", "incorret", "expirad")):
            self.otp_recusado.add(trib)
            log(f"  ! {inst['nome']}: o tribunal recusou o código automático. Digite manualmente e confira o autenticador do {trib}.")
            return False
        if env and time.time() - env < 35:
            return True
        if 30 - (time.time() % 30) < 4:
            page.wait_for_timeout(5000)
        campo = page.locator("#otp:visible, input[name=otp]:visible, #txtAcessoCodigo:visible, input[name=txtAcessoCodigo]:visible, "
                             "input[autocomplete='one-time-code']:visible, #txtCodigo:visible, input[name*='odigo' i]:visible, "
                             "input[id*='odigo' i]:visible, input[name*='token' i]:visible").first
        if campo.count() == 0:
            return False
        campo.fill(robo_totp.codigo_novo(uri, page.wait_for_timeout))
        self.lembrar_dispositivo(page)
        self.clicar_validar(page, campo)
        self._otp_enviado = {**getattr(self, "_otp_enviado", {}), trib: time.time()}
        log(f"  {inst['nome']}: código do autenticador preenchido automaticamente")
        page.wait_for_timeout(4000)
        return True

    def clicar_certificado(self, page, inst):
        """Clica em "Certificado Digital" (uma vez por instância). O PIN é digitado pela pessoa, na janela do token."""
        b = page.locator("#kc-login-certificate:visible, input[value='Certificado Digital']:visible, "
                         "button:has-text('Certificado Digital'):visible, a:has-text('Certificado Digital'):visible").first
        if b.count() == 0:
            return False
        self.cert_tentado[inst["id"]] = time.time()
        log(f"  {inst['nome']}: entrando com o CERTIFICADO DIGITAL. Se o programa do token pedir o PIN, digite-o na janela dele.")
        try:
            b.click(no_wait_after=True, timeout=10000)
        except Exception as e:
            log(f"  (clique no certificado: {e.__class__.__name__})")
        page.wait_for_timeout(5000)
        return True

    PROIBIDOS = ("desativar", "cancelar", "esqueci", "excluir", "remover")

    def clicar_validar(self, page, campo):
        """Clica no botão de confirmar o código — NUNCA em 'Desativar 2FA', 'Cancelar dispositivos' etc."""
        for sel in ("button:has-text('Validar'):visible", "input[value='Validar']:visible", "#kc-login:visible",
                    "button:has-text('Confirmar'):visible", "button:has-text('Entrar'):visible",
                    "button[type=submit]:visible", "input[type=submit]:visible"):
            for b in page.locator(sel).all():
                t = ((b.inner_text() if b.evaluate("e => e.tagName") != "INPUT" else b.get_attribute("value")) or "").lower()
                if not any(p in t for p in self.PROIBIDOS):
                    b.click()
                    return
        campo.press("Enter")

    def lembrar_dispositivo(self, page):
        """Marca 'Não usar o 2FA neste dispositivo e navegador' (só no Chrome do robô), se o config permitir."""
        if self.cfg.get("eproc", "lembrar_dispositivo", fallback="sim").strip().lower() not in ("sim", "s", "1", "true"):
            return
        try:
            cb = page.locator("label:has-text('neste dispositivo') input[type=checkbox], "
                              "input[type=checkbox][id*='ispositivo' i], input[type=checkbox][name*='ispositivo' i]").first
            if cb.count() == 0:
                lab = page.locator("label:has-text('neste dispositivo'):visible").first
                if lab.count():
                    alvo = lab.get_attribute("for")
                    cb = page.locator(f"#{alvo}") if alvo else lab
            if cb.count() and not (cb.evaluate("e => e.type === 'checkbox' && e.checked")):
                cb.click()
        except Exception:
            pass

    def tratar_intermediarias(self, page, st):
        """Telas que às vezes aparecem depois do login (avisos, escolha de perfil)."""
        c = st["corpo"].lower()
        # escolha de perfil: prefere ADVOGADO
        if "perfil" in c and ("selecion" in c or "escolh" in c):
            for txt in ("ADVOGADO", "Advogado"):
                alvo = page.locator(f"a:has-text('{txt}'):visible, button:has-text('{txt}'):visible, td:has-text('{txt}'):visible").first
                if alvo.count():
                    alvo.click(); page.wait_for_timeout(3000); return True
        for txt in ("Prosseguir", "Continuar", "Ciente", "Fechar aviso", "Lembrar mais tarde", "Agora não", "Pular"):
            b = page.locator(f"button:has-text('{txt}'):visible, a:has-text('{txt}'):visible, input[value='{txt}']:visible").first
            if b.count():
                try:
                    b.click(); page.wait_for_timeout(2000); return True
                except Exception:
                    pass
        return False

    # ------------------------------------------------------------------ principal
    def garantir(self, page, inst, limite_s=120):
        """Deixa a página logada na instância. True/False. Levanta SenhaRecusada ou ForaDoAr."""
        base = inst["base"]
        self.motivo = "a tela seguinte do login não apareceu a tempo"
        while True:
            try:
                r = page.goto(base, wait_until="domcontentloaded", timeout=60000)
                if r and r.status in (403, 404, 500, 502, 503, 504):
                    page.wait_for_timeout(3000)
                    st = self.estado(page)
                    if st["usuario"] == 0 and st["senha"] == 0 and not self.logado(st, base):
                        raise ForaDoAr(f"HTTP {r.status}")
                break
            except Exception as e:
                if page.is_closed():
                    raise
                if rp.limpar_site(page, urlparse(base).hostname, self):
                    log(f"{inst['nome']}: tentando mais uma vez")
                    continue
                raise e if isinstance(e, ForaDoAr) else ForaDoAr(e.__class__.__name__)
        fim = time.time() + limite_s
        ult_url = None
        clicou_entrar = 0
        aviso_manual = 0
        while time.time() < fim:
            page.wait_for_timeout(1500)
            st = self.estado(page)
            if st["url"] != ult_url:
                ult_url = st["url"]
                log(f"  [login {inst['id']}] {st['url'][:130]} | {st['corpo'][:110]!r}".replace("\\n", " "))
            if self.logado(st, base):
                self.senha_aceita(inst)
                self.logadas.add(inst["id"])
                return True
            if "ERRO 429" in st["corpo"][:500]:
                raise ForaDoAr("ERRO 429 - o tribunal limitou os acessos; tente mais tarde")
            try:
                if self.tela_perfil(st):
                    self.senha_aceita(inst)
                    if self.escolher_perfil(page, inst):
                        continue
                if st.get("captcha") or senhas.suspensa(st["corpo"]):
                    if self.enviada.get(inst["id"]) and st["senha"] > 0 and not senhas.mesma_pagina(page):
                        self.porque[inst["tribunal"]] = self.anotar_recusa(page, inst, st)[1] or "senha recusada"
                    # captcha / conta bloqueada: o robô NÃO tenta resolver nem insistir
                    self.motivo = "o tribunal pediu captcha ou avisou bloqueio, e ninguém respondeu a tempo na aba Ao vivo"
                    if self.visivel and time.time() - aviso_manual > 60:
                        log(f"  >>> {inst['nome']}: o tribunal pediu captcha ou indicou bloqueio. "
                            f"Resolva/entre manualmente na janela do robô (aguardo até 3 min) — o robô não vai digitar a senha de novo.")
                        if not aviso_manual: fim = max(fim, time.time() + 180)   # espera a pessoa uma vez só: não segura a fila
                        aviso_manual = time.time()
                        self.recusados.add(inst["tribunal"])  # garante que a senha não será reenviada
                    if not self.visivel:
                        return False
                    continue
                if self.tela_codigo(st):
                    self.senha_aceita(inst)
                    if self.ate_senha:
                        log(f"  {inst['nome']}: chegou na tela do código do autenticador (parando aqui, como pedido).")
                        try:
                            campos = page.evaluate("""() => [...document.querySelectorAll('input,button,label')].filter(e => e.offsetWidth || e.offsetHeight)
                                .map(e => e.tagName + '#' + e.id + '[' + (e.name||'') + '|' + (e.type||'') + '|' + (e.htmlFor||'') + '] ' + (e.innerText||e.value||'').trim().slice(0,40))""")
                            log(f"    campos da tela do código: {campos}")
                        except Exception:
                            pass
                        return "codigo"
                    if self.preencher_codigo(page, inst):
                        self.motivo = "o tribunal não aceitou o código do autenticador"
                        continue
                    self.motivo = ("o tribunal não aceitou o código do autenticador" if robo_totp.uri_do_tribunal(self.cpf, inst["id"], inst["tribunal"])
                                   else f"o {inst['tribunal']} pediu o código do autenticador, e o ONO não tem o QR code dele. Envie em Acessos")
                    if self.visivel:
                        if time.time() - aviso_manual > 60:
                            log(f"  >>> {inst['nome']}: digite o código do autenticador na janela do robô (aguardo até 3 min)")
                            if not aviso_manual: fim = max(fim, time.time() + 180)
                            aviso_manual = time.time()
                        continue
                    return False
                trib = inst["tribunal"]
                if self.usa_cert(trib) and st.get("cert"):
                    t0 = self.cert_tentado.get(inst["id"])
                    if not t0:
                        self.clicar_certificado(page, inst)
                        fim = max(fim, time.time() + 240)  # tempo para digitar o PIN
                        continue
                    if time.time() - t0 < 20:
                        continue
                    if not self.usa_senha(trib):
                        log(f"  ! {inst['nome']}: o login com certificado não entrou (PIN não digitado, certificado não cadastrado "
                            f"no tribunal ou Chrome sem a configuração do '6 - CONFIGURAR CERTIFICADO DIGITAL.bat').")
                        return False
                    log(f"  {inst['nome']}: certificado não entrou; tentando usuário/senha (uma vez).")
                if st["senha"] > 0:
                    if not self.usa_senha(trib):
                        continue
                    if inst["tribunal"] in self.recusados and self.visivel:
                        continue  # aguardando login manual (captcha/bloqueio); nunca reenvia a senha
                    if self.preencher_senha(page, inst):
                        self.motivo = "a senha foi enviada, mas a tela seguinte não apareceu a tempo"
                    else:
                        self.motivo = f"não consegui preencher usuário e senha. Confira se a senha do {inst['tribunal']} está guardada em Acessos"
                    continue
                if st["usuario"] == 0 and st["senha"] == 0 and time.time() - clicou_entrar > 10:
                    # página inicial sem formulário: clica em "Entrar no Sistema"
                    a = page.locator("a:has-text('Entrar no Sistema'):visible").first
                    if a.count():
                        a.click(); clicou_entrar = time.time(); continue
                self.tratar_intermediarias(page, st)
            except SenhaRecusada:
                raise
            except Exception as e:
                if page.is_closed():
                    raise
                log(f"  (aviso no login {inst['id']}: {e.__class__.__name__}: {str(e)[:100]})")
        rp.limpar_site(page, urlparse(base).hostname, self)   # a próxima pesquisa começa do zero; aqui não se tenta de novo, para não repetir a senha
        return False


# ---------------------------------------------------------------------- teste
def abrir(pw, cfg):
    return rp.abrir_contexto(pw, cfg, True, accept_downloads=True)


def testar_login(cfg, cpf, alvos, ate_senha=False, metodo=None):
    from playwright.sync_api import sync_playwright
    senha = rp.obter_senha(cpf)
    login = LoginEproc(cfg, cpf, senha, True, ate_senha)
    login.forcar_metodo = metodo
    insts = []
    for a in alvos:
        a = a.strip().upper()
        if a == "TODOS":
            vistos = set()
            for i in te.INSTANCIAS:  # um por tribunal (o 1º da lista)
                if i[1] not in vistos:
                    vistos.add(i[1]); insts.append(te.instancia(i[0]))
        elif a in te.TRIBUNAIS:
            insts.append(te.instancias_do_tribunal(a)[0])
        else:
            insts.append(te.instancia(a))
    resultado = []
    with sync_playwright() as pw:
        ctx, page = abrir(pw, cfg)
        if login.usar_cert:
            import certificado
            log("Chrome com escolha automática do certificado: " + ("sim" if certificado.recarregar_politicas(ctx) else
                "NÃO - rode o '6 - CONFIGURAR CERTIFICADO DIGITAL.bat' (senão o Chrome abre uma janela para escolher o certificado)"))
        for inst in insts:
            tem = bool(robo_totp.uri_do_tribunal(cpf, inst["id"], inst["tribunal"]))
            propria = senha_do_tribunal(cpf, inst["tribunal"]) is not None
            log(f"=== Teste de login: {inst['nome']} ({inst['base']}) • método: {login.metodo(inst['tribunal'])} • "
                f"senha própria do tribunal: {'sim' if propria else 'não (usa a do PDPJ)'} • autenticador guardado: {'sim' if tem else 'não'}")
            try:
                ok = login.garantir(page, inst)
                sit = {True: "LOGIN OK", "codigo": "SENHA OK (parou no código)", False: "NÃO ENTROU"}[ok]
            except SenhaRecusada as e:
                sit = str(e).replace("senha recusada", "SENHA RECUSADA", 1)
            except ForaDoAr as e:
                sit = f"FORA DO AR ({e})"
            except Exception as e:
                sit = f"ERRO {e.__class__.__name__}: {str(e)[:120]}"
                log(traceback.format_exc()[-800:])
            try:
                nome = re.sub(r"\W+", "_", inst["id"])
                page.screenshot(path=os.path.join(DADOS, f"eproc_login_{nome}.png"))
            except Exception:
                pass
            log(f"=== {inst['nome']}: {sit}")
            resultado.append((inst["nome"], sit))
        try:
            ctx.close()
        except Exception:
            pass
    print("\n================ RESUMO ================")
    for n, s in resultado:
        print(f"  {n:<28} {s}")
    return resultado


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--testar-login", help="TJRS, TJRS-2G, TRF4-JFPR... ou 'todos' (vários separados por vírgula)")
    ap.add_argument("--ate-senha", action="store_true", help="para na tela do código do autenticador")
    ap.add_argument("--metodo", choices=["certificado", "senha", "certificado,senha"], help="força o método de login")
    a = ap.parse_args()
    cfg = rp.ler_config()
    cpf = rp.cpf_do_config(cfg)
    if a.testar_login:
        testar_login(cfg, cpf, a.testar_login.split(","), a.ate_senha, a.metodo)
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
