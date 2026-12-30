"""1.8.0: recusa ou erro do tribunal: limpar cookies e cache, tentar uma vez, conferir relógio e DNS, dizer o motivo."""
exec(open('/tmp/ono/n/p20.py').read().split("R, B =")[0])
O = '/tmp/ono_v1/ono/'
open(O + 'diagnostico.py', 'w', encoding='utf-8').write('''"""O que conferir neste computador quando um tribunal recusa ou falha: endereço (DNS) e relógio. Só olha; o relógio quem acerta é a pessoa."""
from __future__ import annotations

import os
import socket
import subprocess
import time
from urllib.parse import urlparse

from . import caminhos as K

TOLERA = 20   # segundos: o código do autenticador vale 30


def acha_endereco(host: str) -> bool:
    """O DNS encontra o site? Se não, limpa o cache do DNS do Windows e pergunta de novo."""
    for vez in (1, 2):
        try:
            return bool(socket.getaddrinfo(host, 443))
        except OSError:
            if vez == 1 and os.name == "nt":
                try:
                    subprocess.run(["ipconfig", "/flushdns"], capture_output=True, timeout=15, creationflags=K.SEM_JANELA)
                except (OSError, subprocess.TimeoutExpired):
                    pass
    return False


def frase_relogio(desvio: float | None) -> str:
    if desvio is None or abs(desvio) <= TOLERA:
        return ""
    quanto = f"{abs(desvio):.0f} segundos" if abs(desvio) < 120 else f"{abs(desvio) / 60:.0f} minutos"
    return f"O relógio do Windows está {quanto} {'atrasado' if desvio > 0 else 'adiantado'}. Acerte em Configurações do Windows, Hora e idioma: o código do autenticador depende disso."


def conferir(ids: list[str], tribunais) -> str:
    """Uma frase para juntar ao motivo da falha."""
    hosts = list(dict.fromkeys(urlparse(e).hostname for i in ids for e in tribunais.sites[i]["enderecos"]))
    perdidos = [h for h in hosts if not acha_endereco(h)]
    desvio = tribunais.desvio()
    ruins = [frase_relogio(desvio), f"O DNS deste computador não encontrou {', '.join(perdidos)}." if perdidos else ""]
    K.anotar(f"  diagnóstico: DNS {'falhou' if perdidos else 'ok'}, relógio {'sem referência' if desvio is None else f'{desvio:+.0f}s'}")
    if any(ruins):
        return " ".join(r for r in ruins if r)
    return "Conferi neste computador: DNS certo" + (", data e hora certas." if desvio is not None else ".")
''')

sub(O + 'tribunais.py', [
('import urllib.request\n', 'import urllib.request\nfrom email.utils import parsedate_to_datetime\n'),
('''def olhar(enderecos''', '''RELOGIO: dict[str, float] = {}   # quanto falta ao relógio daqui para chegar ao dos tribunais, e quando isso foi visto


def _acertar(cabecalhos) -> None:
    """Todo site diz que horas são. Resposta guardada no caminho traz a idade dela em Age."""
    try:
        RELOGIO.update(desvio=parsedate_to_datetime(cabecalhos["Date"]).timestamp() + int(cabecalhos.get("Age") or 0) - time.time(), em=time.time())
    except (KeyError, TypeError, ValueError):
        pass


def olhar(enderecos'''),
('''                with abridor.open(e, timeout=15) as r:
''', '''                with abridor.open(e, timeout=15) as r:
                    _acertar(r.headers)
'''),
('''            except urllib.error.HTTPError as r:
''', '''            except urllib.error.HTTPError as r:
                _acertar(r.headers)
'''),
('''    def ver(self) -> dict:''', '''    @staticmethod
    def desvio() -> float | None:
        return RELOGIO["desvio"] if time.time() - RELOGIO.get("em", 0) < VALE + 300 else None

    # -------------------------------------------------------------- o que as pesquisas descobriram
    def negou(self, i: str) -> None:
        """O site abre para a consulta simples, mas recusa o navegador que faz as pesquisas: na aba, ele não pode aparecer como funcionando."""
        with self.trava:
            self._marcar(i, "recusa", "o site recusou o navegador do ONO (erro 403)")
            self.estado[i]["navegador"] = True
            self.navegou[i] = time.time()
            K.gravar_json(self.arq, self.estado)

    def abriu(self, i: str) -> None:
        with self.trava:
            if self.estado.get(i, {}).get("navegador"):
                self._marcar(i, "ok", "")
                K.gravar_json(self.arq, self.estado)

    def ver(self) -> dict:'''),
('"sem_internet": self.sem_internet,\n', '"sem_internet": self.sem_internet, "relogio": frase_relogio(self.desvio()),\n'),
('from . import caminhos as K\n', 'from . import caminhos as K\nfrom .diagnostico import frase_relogio\n'),
('''            duvida = {i: self.sites[i]["enderecos"] for i in ids if r[i][0] != "ok" and i != "PDPJ"
                      and (forcar or r[i][0] in FORA or''', '''            negam = {i for i in ids if self.estado.get(i, {}).get("navegador")}
            duvida = {i: self.sites[i]["enderecos"] for i in ids if (r[i][0] != "ok" or i in negam) and i != "PDPJ"
                      and (forcar or r[i][0] in FORA or'''),
('''                self._marcar(i, est, diz)
            self.ultima''', '''                if i in negam and i not in vistos and est == "ok":
                    est, diz = "recusa", self.estado[i]["diz"]
                self._marcar(i, est, diz)
                if i in negam and est != "ok":
                    self.estado[i]["navegador"] = True
            self.ultima'''),
])

sub(O + 'pedidos.py', [
('from . import tribunais as T\n', 'from . import diagnostico\nfrom . import tribunais as T\n'),
('''                consultas.append(self._insistir(ident, n, e, pasta, falar))
''', '''                consultas.append(self._insistir(ident, n, e, pasta, falar))
                if self.tribunais:
                    for s in T.do_processo(n)[-1:]:
                        self.tribunais.abriu(s)
'''),
('''                # com vários''', '''                if self.tribunais and x.acao == "repetir":
                    if "recusou o acesso" in str(x):
                        self.tribunais.negou(T.do_processo(n)[-1])
                    falar("Conferindo a data, a hora e o DNS deste computador")
                    x = Falha(f"{str(x).rstrip('. ')}. {diagnostico.conferir(T.do_processo(n), self.tribunais)}", x.acao)
                # com vários'''),
('''                if len(e["processos"]) == 1 or x.acao == "acessos":
                    raise
''', '''                if len(e["processos"]) == 1 or x.acao == "acessos":
                    raise x from None
'''),
])

sub(O + 'rotinas.py', [
('from . import tribunais as T\n', 'from . import diagnostico\nfrom . import tribunais as T\n'),
('''            r.update(estado="pronta" if bom''', '''            if self.tribunais and r["nome"] == "pauta":
                for t in set(re.findall(r"TRT-(\\d+): o site recusou o acesso", fim)) & set(partes):
                    self.tribunais.negou(f"TRT{t}")
                for t in set(re.findall(r"TRT-(\\d+): \\d+ audiência", fim)) & set(partes):
                    self.tribunais.abriu(f"TRT{t}")
            if partes and not bom and not K.BLOQUEIO.exists():
                texto = f"{texto.rstrip('. ')}. {diagnostico.conferir(list(dict.fromkeys(s for v in partes.values() for s in v)), self.tribunais)}"
            r.update(estado="pronta" if bom'''),
])

M = O + 'motor/'
sub(M + 'robo_pauta.py', [
('''class Login:
    folga = 0.0''', '''def limpar_site(page, host, login=None):
    """Tribunal recusou ou deu erro: apaga os cookies e os dados guardados deste site e o cache do navegador do ONO.
    Uma vez por site em cada execução (devolve False na segunda). O ONO continua se identificando como é, e nenhuma senha é reenviada por causa disto."""
    dominio = ".".join(host.split(".")[-3:])
    if login is not None:
        login.limpos = getattr(login, "limpos", set())
        if dominio in login.limpos:
            return False
        login.limpos.add(dominio)
    try:
        page.context.clear_cookies(domain=re.compile(rf"(^|\\.){re.escape(dominio)}$"))
        cdp = page.context.new_cdp_session(page)
        cdp.send("Network.clearBrowserCache")
        cdp.send("Storage.clearDataForOrigin", {"origin": f"https://{host}", "storageTypes": "local_storage,indexeddb,service_workers,cache_storage"})
        cdp.detach()
    except Exception as e:
        log(f"  (limpeza de {dominio}: {e.__class__.__name__})")
    log(f"Apaguei os cookies e o cache de {dominio}")
    return True


class Login:
    folga = 0.0'''),
('''        fora = recusou = 0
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
        if recusou and fora + recusou == 2:
            raise AcessoRecusado(f"O site do TRT-{n} recusou o acesso do ONO antes da tela de login (erro 403)")
''', '''        while True:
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
'''),
])
sub(M + 'baixar_processo.py', [
('''        if rp.site_recusou(page, resp):
''', '''        if rp.site_recusou(page, resp) and rp.limpar_site(page, host, login):
            resp = page.goto(f"{base}/{grau}/login.seam", wait_until="domcontentloaded", timeout=60000)
        if rp.site_recusou(page, resp):
'''),
])
sub(M + 'consulta_pje2.py', [
('''    page.goto(login_url, wait_until="domcontentloaded", timeout=45000)
    for _''', '''    login.motivo = ""
    abrir = lambda: page.goto(login_url, wait_until="domcontentloaded", timeout=45000)
    try:
        resp = abrir()
    except Exception:
        if page.is_closed():
            raise
        resp = None
    if resp is None or resp.status >= 500 or rp.site_recusou(page, resp):
        rp.limpar_site(page, host, login)
        resp = abrir()
        if resp and (resp.status >= 500 or rp.site_recusou(page, resp)):
            login.motivo = f"o site do {login.tribunal} respondeu com o erro {resp.status}, mesmo depois de apagar os cookies e o cache"
            return False
    for _'''),
('sem acesso (login não concluído)")', 'sem acesso (login não concluído{login.motivo and \': \' + login.motivo})")'),
('login não concluído — parei")', 'login não concluído{login.motivo and \': \' + login.motivo} — parei")'),
])
sub(M + 'baixar_tjpe.py', [('log("login não concluído"); return', 'log("login não concluído" + (f": {login.motivo}" if getattr(login, "motivo", "") else "")); return')])
s = open(M + 'consulta_eproc.py', encoding='utf-8').read(); a = 'raise RuntimeError("login não concluído")'; assert s.count(a) == 2
open(M + 'consulta_eproc.py', 'w', encoding='utf-8').write(s.replace(a, 'raise RuntimeError(f"login não concluído: {login.motivo}")'))
sub(M + 'robo_eproc.py', [
('''        base = inst["base"]
        try:
            r = page.goto(base, wait_until="domcontentloaded", timeout=60000)
            if r and r.status in (403, 404, 500, 502, 503, 504):
                page.wait_for_timeout(3000)
                st = self.estado(page)
                if st["usuario"] == 0 and st["senha"] == 0 and not self.logado(st, base):
                    raise ForaDoAr(f"HTTP {r.status}")
        except ForaDoAr:
            raise
        except Exception as e:
            if page.is_closed():
                raise
            raise ForaDoAr(e.__class__.__name__)
''', '''        base = inst["base"]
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
'''),
('''                    # captcha / conta bloqueada: o robô NÃO tenta resolver nem insistir
''', '''                    # captcha / conta bloqueada: o robô NÃO tenta resolver nem insistir
                    self.motivo = "o tribunal pediu captcha ou avisou bloqueio, e ninguém respondeu a tempo na aba Ao vivo"
'''),
('''                    if self.preencher_codigo(page, inst):
                        continue
''', '''                    if self.preencher_codigo(page, inst):
                        self.motivo = "o tribunal não aceitou o código do autenticador"
                        continue
                    self.motivo = ("o tribunal não aceitou o código do autenticador" if robo_totp.uri_do_tribunal(self.cpf, inst["id"], inst["tribunal"])
                                   else f"o {inst['tribunal']} pediu o código do autenticador, e o ONO não tem o QR code dele. Envie em Acessos")
'''),
('''                    self.preencher_senha(page, inst)
                    continue
''', '''                    if not self.preencher_senha(page, inst):
                        self.motivo = f"não consegui preencher usuário e senha. Confira se a senha do {inst['tribunal']} está guardada em Acessos"
                    continue
'''),
('''                log(f"  (aviso no login {inst['id']}: {e.__class__.__name__}: {str(e)[:100]})")
        return False
''', '''                log(f"  (aviso no login {inst['id']}: {e.__class__.__name__}: {str(e)[:100]})")
        rp.limpar_site(page, urlparse(base).hostname, self)   # a próxima pesquisa começa do zero; aqui não se tenta de novo, para não repetir a senha
        return False
'''),
])
sub('/tmp/ono/interface_107/ono.js', [
("  $('#tr-t').textContent = t.sem_internet ?", "  $('#tr-t').textContent = (t.relogio ? t.relogio + ' ' : '') + (t.sem_internet ?"),
("a cada 5 minutos.` : 'Ainda não conferidos.';", "a cada 5 minutos.` : 'Ainda não conferidos.');"),
])
sub(O + 'skill/SKILL.md', [
('\n## Localizar o processo\n', '''
## Quando o tribunal recusa ou dá erro

Quem age é o programa, sozinho e uma vez por site em cada pesquisa: apaga os cookies e os dados daquele tribunal, apaga o cache do navegador do ONO e tenta de novo. Se continuar falhando, confere o DNS e a data e a hora do computador e escreve o que achou no motivo da falha. A skill não apaga nada nem mexe no relógio ou na rede.

- Ler o motivo e repassar em palavras simples: o que o tribunal respondeu, o que o ONO já fez e o que falta a pessoa fazer.
- Não mandar repetir o que já foi feito. Se cookies e cache já foram apagados e a recusa (erro 403) continuou, o bloqueio é do tribunal: indicar a consulta pelo navegador comum.
- Relógio errado: pedir para acertar a hora no Windows. O código do autenticador depende dela.
- DNS que não encontra o tribunal: conferir a internet e a rede do escritório.
- Senha recusada, captcha ou aviso de bloqueio: nunca pedir nova tentativa. A pessoa resolve primeiro no site do tribunal.
- Tribunal em manutenção ou fora do ar: a ordem fica em `espera` no `estado.json`, e o programa busca quando ele voltar. Não gravar outra ordem.

## Localizar o processo
'''),
])
