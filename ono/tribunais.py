"""Quais tribunais estão em manutenção ou fora do ar. Confere ao abrir, antes de cada pesquisa e, nos que caíram, a cada poucos minutos.

Primeiro uma consulta simples à página de entrada; se ela não basta, o navegador do ONO olha a mesma página. Nenhuma das duas faz login.
Tribunal que recusa a conferência (erro 403) não é tratado como fora do ar: o ONO tenta a pesquisa normalmente.
Só segura pesquisa o tribunal que o navegador viu parado duas vezes, em todas as entradas. E a pessoa tem a última palavra: se o site abre para
ela, o ONO tenta por uma hora, mesmo que a conferência diga o contrário.
"""
from __future__ import annotations

import datetime as dt
import http.cookiejar
import json
import os
import ssl
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from email.utils import parsedate_to_datetime
from concurrent.futures import ThreadPoolExecutor

from . import __version__
from . import caminhos as K
from .diagnostico import frase_relogio
from .motor_exec import Motor

FORA = ("manutencao", "fora")
VALE, VALE_FORA = 600, 120              # segundos em que a última conferência ainda serve para começar uma pesquisa
DE_NOVO, TODOS = 300, 3600              # de quanto em quanto tempo voltar aos que caíram e a todos
LIBERADO = 3600                         # por quanto tempo vale o "para mim está abrindo" da pessoa
NAVEGADOR_DE_NOVO = 6 * 3600            # quem recusa a consulta simples só é olhado pelo navegador de vez em quando
TESTEMUNHAS = ("PDPJ", "TRF4-2G", "TJRS-1G", "TJSC-1G")   # se nenhum destes responde, o problema é a internet daqui


def sites() -> dict[str, dict]:
    import tribunais_eproc as te
    s = {"PDPJ": {"nome": "Login nacional do PJe", "enderecos": ["https://sso.cloud.pje.jus.br/auth/realms/pje"]}}
    for n in range(1, 25):
        s[f"TRT{n}"] = {"nome": f"TRT-{n}", "enderecos": [f"https://pje.trt{n}.jus.br/primeirograu/login.seam", f"https://pje.trt{n}.jus.br/pjekz/"]}
    s["TST"] = {"nome": "TST", "enderecos": ["https://pje.tst.jus.br/tst/login.seam"]}
    s["TJPE"] = {"nome": "TJPE", "enderecos": ["https://pje.cloud.tjpe.jus.br/1g/login.seam"]}
    s["TRF5"] = {"nome": "TRF5", "enderecos": ["https://pje1g.trf5.jus.br/pje/login.seam"]}
    s["JUSBR"] = {"nome": "Jus.br, portal nacional", "enderecos": ["https://portaldeservicos.pdpj.jus.br/consulta"]}
    for i in te.INSTANCIAS:
        s[i[0]] = {"nome": i[2], "enderecos": [i[3]]}
    return s


def do_processo(numero: str) -> list[str]:
    """Os sites sem os quais não dá para consultar este processo."""
    import tribunais_eproc as te
    m = K.RX_CNJ.fullmatch(numero)
    if not m:
        return []
    if m[4] == "5" and 1 <= int(m[5]) <= 24:
        return ["PDPJ", f"TRT{int(m[5])}"]
    if (m[4], m[5]) == ("8", "17"):
        return ["PDPJ", "TJPE"]
    r = [i["id"] for i in te.instancias_do_numero(numero)[:1]]
    if r:
        return r
    import consulta_esaj
    return [] if consulta_esaj.tribunal_do_numero(numero) else ["PDPJ", "JUSBR"]


RELOGIO: dict[str, float] = {}   # quanto falta ao relógio daqui para chegar ao dos tribunais, e quando isso foi visto


def _acertar(cabecalhos) -> None:
    """Todo site diz que horas são. Resposta guardada no caminho traz a idade dela em Age."""
    try:
        RELOGIO.update(desvio=parsedate_to_datetime(cabecalhos["Date"]).timestamp() + int(cabecalhos.get("Age") or 0) - time.time(), em=time.time())
    except (KeyError, TypeError, ValueError):
        pass


def olhar(enderecos: list[str]) -> tuple[str, str, bool]:
    """Consulta simples: (estado, o que o site diz, se houve alguma resposta)."""
    import ver_tribunais as V
    achados, respondeu = [], False
    for e in enderecos:
        abridor = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        abridor.addheaders = [("User-Agent", f"ONO/{__version__}"), ("Accept", "text/html,application/json"), ("Accept-Language", "pt-BR")]
        try:
            try:
                with abridor.open(e, timeout=15) as r:
                    _acertar(r.headers)
                    achado = V.ler(r.status, r.url, r.read(400_000).decode("utf-8", "replace"), r.headers)
            except urllib.error.HTTPError as r:
                _acertar(r.headers)
                achado = V.ler(r.code, r.url or e, r.read(400_000).decode("utf-8", "replace"), r.headers)
            respondeu = True
        except Exception as x:   # noqa: BLE001 - qualquer falha de rede é resposta aqui
            motivo = getattr(x, "reason", x)
            if isinstance(motivo, ssl.SSLError):   # respondeu, mas não dá para conferir por aqui
                achado, respondeu = ("sem-conferir", "o certificado do site não pôde ser conferido"), True
            else:
                achado = ("fora", "o site não respondeu")
        achados.append(achado)
        if "erro 404" not in achado[1]:   # o segundo endereço só serve se o primeiro não existir mais
            break
    return (*V.melhor(achados), respondeu)


OLHANDO: set[subprocess.Popen] = set()


def largar() -> None:
    """O ONO está fechando: a conferência em andamento fecha junto, com o navegador dela."""
    for p in list(OLHANDO):
        Motor._matar(p)


def pelo_navegador(quais: dict[str, list[str]]) -> dict[str, tuple[str, str, str]]:
    """Segunda opinião, com o navegador que faz as pesquisas. Se ele não abrir, vale a primeira."""
    exe = sys.executable
    if os.name == "nt" and exe.lower().endswith("pythonw.exe"):
        exe = exe[:-5] + ".exe"
    env = {**os.environ, "PYTHONUTF8": "1", "PLAYWRIGHT_BROWSERS_PATH": str(K.NAVEGADOR)}
    try:
        p = subprocess.Popen([exe, str(K.CODIGO_MOTOR / "ver_tribunais.py")], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="utf-8",
                             cwd=str(K.CODIGO_MOTOR), env=env, creationflags=K.SEM_JANELA)
        OLHANDO.add(p)
        try:
            fala, _ = p.communicate(json.dumps(quais), timeout=70 + 100 * len(quais))
        finally:
            OLHANDO.discard(p)
            if p.poll() is None:
                Motor._matar(p)
        return {k: tuple(v) for k, v in json.loads(fala.strip().splitlines()[-1]).items()}
    except (OSError, ValueError, IndexError, subprocess.TimeoutExpired) as x:
        K.anotar(f"tribunais: o navegador não conferiu ({type(x).__name__})")
        return {}


class Tribunais:
    def __init__(self, vivo=None):
        self.vivo, self.sites = vivo, sites()
        self.arq = K.BASE / "tribunais.json"
        guardado = K.ler_json(self.arq, {}) or {}
        self.estado: dict[str, dict] = {k: v for k, v in guardado.items() if k in self.sites and isinstance(v, dict)}
        self.hora: dict[str, float] = {}         # só o que foi conferido desde que o programa abriu
        self.navegou: dict[str, float] = {}
        self.liberado: dict[str, float] = {}     # a pessoa disse que o site abre: até quando
        self.trava, self.uma = threading.RLock(), threading.Lock()
        self.conferindo, self.sem_internet, self.ultima = False, False, ""
        self.ao_mudar = []                       # quem espera um tribunal voltar
        self.parando = False

    # -------------------------------------------------------------- perguntas
    def nome(self, i: str) -> str:
        return self.sites[i]["nome"]

    def caidos(self, ids) -> list[str]:
        with self.trava:
            return [i for i in ids if self.estado.get(i, {}).get("estado") in FORA]

    def fora(self, ids) -> list[str]:
        """Os que seguram pesquisa: caídos, menos os que a pessoa mandou tentar."""
        return [i for i in self.caidos(ids) if self.liberado.get(i, 0) < time.time()]

    def liberar(self, i: str) -> None:
        """A pessoa abriu o site e ele funciona para ela: por uma hora, o ONO tenta as pesquisas sem esperar."""
        with self.trava:
            if not self.caidos([i]):
                raise ValueError("Esse tribunal não está segurando pesquisa.")
            self.liberado[i] = time.time() + LIBERADO
        if self.vivo:
            self.vivo.fato("tribunais", f"{self.nome(i)}: você disse que o site abre. O ONO vai tentar por uma hora")
        self._avisar()

    def endereco(self, i: str) -> str:
        if i not in self.sites:
            raise ValueError("Tribunal desconhecido.")
        return self.sites[i]["enderecos"][0]

    def livre(self, ids) -> bool:
        """Todos conferidos desde a abertura do programa e nenhum fora do ar."""
        with self.trava:
            return all(i in self.hora for i in ids) and not self.fora(ids)

    def frase(self, ids) -> str:
        partes = []
        for i in ids:
            e = self.estado.get(i, {})
            partes.append(f"{self.nome(i)} {'em manutenção' if e.get('estado') == 'manutencao' else 'fora do ar'}")
        return ", ".join(partes)

    @staticmethod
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

    def ver(self) -> dict:
        with self.trava:
            return {"em": self.ultima, "conferindo": self.conferindo, "sem_internet": self.sem_internet, "relogio": frase_relogio(self.desvio()),
                    "lista": [{"id": i, "nome": s["nome"], **{k: self.estado.get(i, {}).get(k, "") for k in ("estado", "diz", "como", "desde", "em")}, "novo": i in self.hora,
                               "liberado": dt.datetime.fromtimestamp(self.liberado[i]).isoformat(timespec="seconds") if self.liberado.get(i, 0) > time.time() else ""}
                              for i, s in self.sites.items()]}

    # -------------------------------------------------------------- conferência
    def conferir(self, ids, forcar: bool = False) -> list[str]:
        """Confere o que estiver velho e devolve os que não dá para usar agora."""
        ids = [i for i in dict.fromkeys(ids) if i in self.sites]
        with self.uma:   # duas pesquisas do mesmo tribunal não o conferem duas vezes
            t = time.time()
            velhos = [i for i in ids if forcar or t - self.hora.get(i, 0) > (VALE_FORA if self.caidos([i]) else VALE)]
            if velhos:
                self._rodada(velhos, forcar)
        return self.fora(ids)

    def _rodada(self, ids: list[str], forcar: bool) -> None:
        self.conferindo = True
        try:
            r = self._varios(ids)
            nada = [i for i in ids if not r[i][2]]
            if nada and len(nada) == len(ids):
                outras = [t for t in TESTEMUNHAS if t not in ids]
                self.sem_internet = not any(x[2] for x in self._varios(outras).values()) if outras else True
                if self.sem_internet:   # culpa daqui, não dos tribunais: o que se sabia continua valendo
                    return
            self.sem_internet = False
            if r.get("PDPJ", ("",) * 2)[1].endswith("erro 404"):   # respondeu: o login está no ar, só o endereço da conferência mudou
                r["PDPJ"] = ("ok", "", True)
            ruins = [i for i in ids if r[i][0] == "fora"]
            if ruins:   # uma falha só pode ser soluço
                time.sleep(3)
                r.update(self._varios(ruins))
            t = time.time()
            negam = {i for i in ids if self.estado.get(i, {}).get("navegador")}
            duvida = {i: self.sites[i]["enderecos"] for i in ids if (r[i][0] != "ok" or i in negam) and i != "PDPJ"
                      and (forcar or r[i][0] in FORA or self.caidos([i]) or t - self.navegou.get(i, 0) > NAVEGADOR_DE_NOVO)}
            vistos = pelo_navegador(duvida) if duvida else {}
            for i in vistos:
                self.navegou[i] = t
            for i in ids:
                est, diz, como = (*(vistos.get(i) or r[i][:2]), "")[:3]
                if est in FORA and i not in vistos:
                    como = "Visto só pela consulta simples: o navegador do ONO não conseguiu conferir"
                if i not in vistos and est in ("recusa", "sem-conferir") and i in self.hora:   # a consulta simples não sabe: vale o que o navegador viu
                    est, diz = self.estado[i]["estado"], self.estado[i]["diz"]
                if i in negam and i not in vistos and est == "ok":
                    est, diz = "recusa", self.estado[i]["diz"]
                self._marcar(i, est, diz, como)
                if i in negam and est != "ok":
                    self.estado[i]["navegador"] = True
            self.ultima = dt.datetime.now().isoformat(timespec="seconds")
            with self.trava:
                K.gravar_json(self.arq, self.estado)
        finally:
            self.conferindo = False

    def _varios(self, ids: list[str]) -> dict[str, tuple[str, str, bool]]:
        with ThreadPoolExecutor(8) as ex:
            return dict(zip(ids, ex.map(lambda i: olhar(self.sites[i]["enderecos"]), ids)))

    def _marcar(self, i: str, est: str, diz: str, como: str = "") -> None:
        hora = dt.datetime.now().isoformat(timespec="seconds")
        with self.trava:
            antes = self.estado.get(i, {})
            if est not in FORA:
                self.liberado.pop(i, None)
            self.estado[i] = {"estado": est, "diz": diz, "como": como, "desde": antes.get("desde") if antes.get("estado") == est else hora, "em": hora}
            self.hora[i] = time.time()
        if self.vivo and (antes.get("estado") in FORA) != (est in FORA):
            self.vivo.fato("tribunais", self.frase([i]) + ". O ONO confere de novo a cada 5 minutos" if est in FORA else f"{self.nome(i)} voltou", est in FORA)

    # -------------------------------------------------------------- vigia
    def ligar(self) -> None:
        threading.Thread(target=self._vigiar, daemon=True).start()

    def tudo(self) -> None:
        """Pedido pela pessoa na aba Tribunais."""
        if not self.conferindo:
            threading.Thread(target=self._seguro, args=(list(self.sites),), daemon=True).start()

    def _seguro(self, ids) -> None:
        try:
            if ids:
                with self.uma:
                    self._rodada(ids, False)
            self._avisar()
        except Exception as x:   # noqa: BLE001 - a vigia não pode parar
            K.anotar(f"tribunais: {type(x).__name__}: {x}")

    def _avisar(self) -> None:
        for f in self.ao_mudar:
            f()

    def _vigiar(self) -> None:
        completa = tentou = 0.0
        while not self.parando:
            t = time.time()
            if t - completa >= TODOS or (self.sem_internet and t - tentou >= 60):
                self._seguro(list(self.sites))
                tentou, completa = time.time(), completa if self.sem_internet else time.time()
            else:
                caidos = [i for i in self.caidos(self.sites) if t - self.hora.get(i, 0) >= DE_NOVO]
                if caidos:
                    self._seguro(caidos)
                else:   # uma pesquisa pode ter visto o tribunal voltar antes da vigia
                    self._seguro([])
            time.sleep(5)
