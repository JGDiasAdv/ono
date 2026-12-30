"""Roda os scripts do motor (navegador e tribunais) em outros processos e acompanha o que eles dizem. São seis navegadores, cada um com o seu perfil."""
from __future__ import annotations

import json
import os
import re
import secrets
import subprocess
import sys
import threading
import time
from multiprocessing import AuthenticationError
from multiprocessing.connection import Listener
from pathlib import Path

from . import caminhos as K
from . import configuracao as C
from .aovivo import Vivo

NAVEGADORES = 6
MESMO_TRT = 2          # navegadores juntos no mesmo TRT
CALMA = 900            # segundos mais devagar no tribunal que pediu menos acessos

# frases do motor que pedem uma pessoa na janela do navegador
RX_PRECISA = re.compile(r"na janela do rob|faça o login manualmente|Faça o login do Astrea|Digite manualmente", re.I)


class Tela:
    """A página do tribunal dentro do ONO. As imagens ficam só na memória, e só enquanto alguém está olhando."""

    def __init__(self):
        self.canal, self.quadro, self.site, self.n = None, b"", "", 0
        self.visto, self.vendo = 0.0, False
        self.novo, self.envio = threading.Condition(), threading.Lock()

    def esperar_motor(self, env: dict) -> Listener:
        """Um canal por execução, só neste computador e com uma chave que só o motor recebe."""
        chave = secrets.token_bytes(32)
        porta = Listener(("127.0.0.1", 0), authkey=chave)
        env.update(ONO_TELA=str(porta.address[1]), ONO_TELA_CHAVE=chave.hex())
        threading.Thread(target=self._receber, args=(porta,), daemon=True).start()
        return porta

    def _receber(self, porta: Listener) -> None:
        while True:   # o motor pode abrir o navegador mais de uma vez na mesma execução
            try:
                canal = porta.accept()
            except AuthenticationError:
                continue
            except (OSError, EOFError):
                return
            self.canal, self.vendo = canal, False
            try:
                while True:
                    site, _, imagem = canal.recv_bytes(20_000_000).partition(b"\n")
                    with self.novo:
                        self.quadro, self.site, self.n = imagem, site.decode("ascii", "ignore"), self.n + 1
                        self.novo.notify_all()
            except (OSError, EOFError):
                self.limpar()

    def limpar(self) -> None:
        with self.novo:
            self.canal, self.quadro, self.site, self.vendo = None, b"", "", False
            self.novo.notify_all()

    def mandar(self, d: dict) -> bool:
        canal = self.canal
        if canal is None:
            return False
        try:
            with self.envio:
                canal.send_bytes(json.dumps(d).encode())
            return True
        except (OSError, ValueError):
            return False

    def ver(self, depois_de: int, espera: float = 5) -> tuple[int, str, bytes]:
        """Devolve o quadro mais novo; espera um pouco se a pessoa já tem o último."""
        self.visto = time.time()
        self.conferir()
        with self.novo:
            self.novo.wait_for(lambda: self.quadro and self.n != depois_de, timeout=espera)
            self.visto = time.time()
            return self.n, self.site, self.quadro

    def conferir(self) -> None:
        """Liga a transmissão quando alguém olha e desliga quando ninguém está olhando."""
        querem = time.time() - self.visto < 8
        if self.canal is not None and querem != self.vendo and self.mandar({"tipo": "ver", "sim": querem}):
            self.vendo = querem
            if not querem:
                self.quadro = b""


class Cancelado(Exception):
    pass


class Motor:
    """Um navegador. Roda só um script por vez; quem divide o trabalho entre eles é a classe Motores."""

    def __init__(self, n: int = 1, vivo: Vivo | None = None):
        self.n, self.nome = n, "navegador" if n == 1 else f"navegador{n}"
        self.trava = threading.Lock()
        self.proc: subprocess.Popen | None = None
        self.cancelar = False
        self.precisa = ""      # o que a pessoa precisa fazer agora na página do tribunal
        self.linha = ""
        self.tela = Tela()
        self.vivo = vivo or Vivo()     # o que aparece na aba Ao vivo

    def comando(self, script: str, args: list[str]) -> list[str]:
        exe = sys.executable
        if os.name == "nt" and exe.lower().endswith("pythonw.exe"):
            exe = exe[:-5] + ".exe"
        return [exe, "-u", str(K.CODIGO_MOTOR / script), *args]

    def rodar(self, script: str, args: list[str], prazo_min: float, ao_falar=lambda t: None) -> tuple[int, str]:
        """Devolve (código de saída, últimas linhas). Levanta Cancelado se a pessoa cancelar."""
        cfg = C.ler()
        for k in ("pasta_processos", "pasta_pautas"):
            Path(cfg[k]).mkdir(parents=True, exist_ok=True)
        C.salvar({"pasta_processos": cfg["pasta_processos"], "pasta_pautas": cfg["pasta_pautas"]})
        env = {**os.environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8", "PLAYWRIGHT_BROWSERS_PATH": str(K.NAVEGADOR), "ONO_NAV": str(self.n)}
        with self.trava:
            self.cancelar, self.precisa, self.linha = False, "", ""
            self.vivo.dizer(self.nome, "Abrindo o navegador", "entrar")
            K.anotar(f"motor {self.n}: {script} ({len(args)} argumento(s))")
            porta = self.tela.esperar_motor(env)
            self.proc = subprocess.Popen(self.comando(script, args), cwd=str(K.CODIGO_MOTOR), env=env, stdin=subprocess.DEVNULL,
                                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                                         errors="replace", creationflags=K.SEM_JANELA)
            p, vencido = self.proc, threading.Event()

            def vigiar():
                fim = time.time() + prazo_min * 60
                while p.poll() is None:
                    if self.cancelar or time.time() > fim:
                        if not self.cancelar:
                            vencido.set()
                        self._matar(p)
                        return
                    self.tela.conferir()
                    time.sleep(0.5)
            threading.Thread(target=vigiar, daemon=True).start()
            ultimas: list[str] = []
            inicio = time.time()
            for bruta in p.stdout:
                t = bruta.rstrip()
                if not t:
                    continue
                if "tempos: " in t:   # quanto levou cada etapa, sem número nem nome: fica no registro para achar lentidão
                    K.anotar("  " + t[t.index("tempos: "):][:600])
                    continue
                ultimas = (ultimas + [t])[-60:]
                if RX_PRECISA.search(t):
                    self.precisa = re.sub(r"^(\[[\d:]+\]\s*)?(\[[A-ZÁ-Ú0-9]+\])?\s*>*\s*", "", t).strip()
                    self.precisa = self.precisa.replace("na janela do robô", "na tela do site, aqui no ONO")
                    self.precisa = self.precisa[:1].upper() + self.precisa[1:]
                    self.vivo.dizer(self.nome, self.precisa, "entrar")
                elif "[login]" not in t:
                    self.precisa = ""
                if "[login]" not in t and not t.startswith(("Traceback", "  File", "    ")):
                    self.linha = re.sub(r"^\[[\d:]+\]\s*(\[[A-ZÁ-Ú0-9]+\]\s*)?", "", t).strip()[:220]
                    frase = self.precisa or self.vivo.motor(self.linha, self.nome)
                    if frase:
                        ao_falar(frase)
            codigo = p.wait()
            K.anotar(f"motor {self.n}: {script} terminou em {time.time() - inicio:.0f}s (código {codigo})")
            porta.close()
            self.tela.limpar()
            self.vivo.acabou(self.nome)
            self.proc, self.precisa, self.linha = None, "", ""
        if self.cancelar:
            self.cancelar = False
            raise Cancelado()
        if vencido.is_set():
            return -1, "passou do tempo máximo"
        return codigo, "\n".join(ultimas)

    @staticmethod
    def _matar(p: subprocess.Popen) -> None:
        """Encerra o script e o navegador que ele abriu (só os processos que este programa iniciou)."""
        try:
            if os.name == "nt":
                subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"], capture_output=True, creationflags=K.SEM_JANELA)
            else:
                p.terminate()
        except OSError:
            pass

    def parar(self) -> bool:
        if self.proc is None:
            return False
        self.cancelar = True
        return True


def conflito(a: set, b: set, pje_junto: bool) -> bool:
    """O que não pode correr ao mesmo tempo: o mesmo processo, o mesmo tribunal do eproc (ele bloqueia por excesso de acessos), o TJPE e,
    se o PJe não aceitar, dois navegadores no PJe."""
    comum = {g for g in a & b if not g.startswith("trt:")} - ({"pdpj"} if pje_junto else set())   # quantos cabem no mesmo TRT é conta de Motores.reservar
    um_eproc = lambda x, y: "eproc:*" in x and any(g.startswith("eproc:") for g in y)  # noqa: E731
    return bool(comum) or um_eproc(a, b) or um_eproc(b, a)


class Motores:
    """Os navegadores e a regra de quem pode trabalhar junto com quem."""

    def __init__(self, quantos: int = NAVEGADORES):
        self.vivo = Vivo()
        self.lista = [Motor(n, self.vivo) for n in range(1, quantos + 1)]
        self.trava = threading.RLock()
        self.em_uso: dict[int, set] = {}
        self.companhia: set[int] = set()      # navegadores que estiveram no PJe junto com outro
        self.esperando: list[set] = []        # rotinas na fila: passam na frente de quem disputaria com elas
        self.pje_junto = True
        self.pje_max = C.ler()["pje_juntos"]
        self.calma: dict[str, float] = {}     # tribunal que pediu menos acessos: até quando ir devagar

    def pedir_calma(self, grupos: set) -> None:
        with self.trava:
            self.calma.update({g: time.time() + CALMA for g in grupos if g.startswith(("trt:", "eproc:")) or g == "tjpe"})

    def _cabe(self, n: int, grupos: set, lote: bool, de_dia: bool) -> bool:
        """O PJe usa os primeiros navegadores, que já têm a entrada feita; os outros ficam para quem não depende dele."""
        devagar = {g for g in grupos if self.calma.get(g, 0) > time.time()}
        if lote and devagar:
            return False
        if any(sum(g in u for u in self.em_uso.values()) >= (1 if g in devagar else MESMO_TRT) for g in grupos if g.startswith("trt:")):
            return False
        if "pdpj" not in grupos:
            return n > self.pje_max or not any(k not in self.em_uso for k in range(self.pje_max + 1, len(self.lista) + 1))
        if n > self.pje_max:
            return False
        return not (lote and de_dia and self.pje_max > 1 and sum("pdpj" in u for u in self.em_uso.values()) >= self.pje_max - 1)   # de dia, uma vaga no PJe é da Liz e da tela

    def reservar(self, n: int, grupos: set, rotina: bool = False, lote: bool = False, de_dia: bool = True, cliente: bool = False) -> bool:
        """cliente: alguém espera a resposta, na tela ou na Liz. Passa na frente até da rotina que está na fila."""
        with self.trava:
            if n in self.em_uso or not self._cabe(n, grupos, lote, de_dia) or any(conflito(grupos, g, self.pje_junto) for g in self.em_uso.values()):
                return False
            na_fila = [] if rotina or cliente else self.esperando
            if "pdpj" in grupos and any("pdpj" in g for g in na_fila) and sum("pdpj" in u for u in self.em_uso.values()) >= self.pje_max - 1:
                return False   # a próxima vaga no PJe é da rotina que está esperando
            if na_fila and (len(self.em_uso) >= len(self.lista) - 1 or any(conflito(grupos, g, self.pje_junto) for g in na_fila)):
                return False
            self.companhia.discard(n)
            if "pdpj" in grupos:
                juntos = [k for k, g in self.em_uso.items() if "pdpj" in g]
                if juntos:
                    self.companhia.update(juntos, [n])
            self.em_uso[n] = set(grupos)
            return True

    def soltar(self, n: int) -> None:
        with self.trava:
            self.em_uso.pop(n, None)

    def rodando(self) -> bool:
        return any(m.proc is not None for m in self.lista)

    def estado(self, agora: dict) -> dict:
        """O que a tela precisa saber. Quem espera a pessoa vem primeiro."""
        chama = next((m for m in self.lista if m.precisa), None)
        nav = [{"n": m.n, "quem": m.nome, "precisa": m.precisa, "rodando": m.proc is not None, "tela": m.tela.canal is not None, "usando": m.n in self.em_uso} for m in self.lista]
        return {"navegadores": nav, "precisa": chama.precisa if chama else "", "rodando": self.rodando(), "tela": any(x["tela"] for x in nav),
                "pedidos": [i for i in agora.values() if i], "navegador": next((v for k, v in agora.items() if v and k.startswith("navegador")), ""),
                "claude": next((v for k, v in agora.items() if v and k.startswith("claude")), ""), "pje_junto": self.pje_junto}
