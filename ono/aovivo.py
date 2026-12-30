"""O que o ONO está fazendo agora, em frases que qualquer pessoa entende. Fica só na memória: some ao fechar o programa."""
from __future__ import annotations

import datetime as dt
import re
import threading
from collections import deque

GRAU = {"1g": "1º grau", "2g": "2º grau", "tst": "TST"}
# recado de programador: continua no registro do robô, mas não vai para a tela
_TECNICO = re.compile(r"HTTP \d|^\S+: (1g|2g|tst): (ids|timeline|resposta|fallback)|^\S*goto|^\(|\[login|^aviso |campos da tela|instalando|Traceback|Error\b|Exception|Call log|^[-~^]|^\w+\.\w+[.(]|[{}]|^Chrome com|\x22, line \d+")
_PARTE = re.compile(r"(?<![\d/.-])(\d+)\s*(?:de|/)\s*(\d+)(?![\d/.-])")
_FALHA = re.compile(r"ERRO|recus|suspenso|não conseg|não entrei|não concluído|sem acesso|fora do ar|falhou|ATENÇÃO", re.I)


def traduzir(linha: str) -> tuple[str, str] | None:
    """Devolve (frase, cena) ou None quando a linha é só técnica."""
    t = re.sub(r"^[\s=>!]+|[\s=]+$", "", linha)
    if not t or _TECNICO.search(t):
        return None
    t = re.sub(r"\s*(->|Planilha:).*$", "", t)                      # caminho do disco não interessa aqui
    t = re.sub(r"\b(1g|2g)\b", lambda m: GRAU[m[1]], t)
    t = t.replace("na janela do robô", "na tela do site, aqui no ONO").replace("PRONTO —", "pronto,").replace(" — ", ": ")
    t = re.sub(r": ERRO$", ": deu erro nesta parte", t).replace("...", "").strip()
    if not t:
        return None
    b = t.lower()
    cena = ("docs" if re.search(r"baixa|documento|folhas|montando o pdf", b) or _PARTE.search(t) else
            "planilha" if re.search(r"audiência\(s\)|^pronto|planilha|relação de processos", b) else
            "entrar" if re.search(r"entrando|login|código|senha|perfil", b) else "ler")
    return (t[:1].upper() + t[1:])[:200], cena


def parte(texto: str) -> float | None:
    m = _PARTE.search(texto)
    a, b = (int(m[1]), int(m[2])) if m else (0, 0)
    return round(a / b, 3) if b > 1 and a <= b else None


class Vivo:
    """Uma tarefa em andamento por trabalhador (navegador, navegador2, claude...) e as últimas coisas que aconteceram."""

    def __init__(self):
        self.trava, self.n = threading.Lock(), 0
        self.ativas: dict[str, dict] = {}
        self.recentes: deque = deque(maxlen=60)
        self.assunto: dict[str, str] = {}

    def _novo(self, quem, texto, cena, falha=False) -> dict:
        self.n += 1
        return {"id": self.n, "quem": quem, "texto": texto, "cena": cena, "sobre": self.assunto.get(quem, ""), "falha": falha,
                "parte": parte(texto), "quando": dt.datetime.now().isoformat(timespec="seconds")}

    def dizer(self, quem: str, texto: str, cena: str = "ler") -> None:
        with self.trava:
            velha, nova = self.ativas.get(quem), self._novo(quem, texto, cena, bool(_FALHA.search(texto)))
            if velha:
                so = lambda x: re.sub(r"\d+", "", x)  # noqa: E731
                if so(velha["texto"]) == so(texto) and nova["parte"] is not None:   # só o contador andou: a mesma linha
                    nova["id"], nova["quando"] = velha["id"], velha["quando"]
                elif velha["texto"] == texto:
                    return
                else:
                    self.recentes.append(velha)
            self.ativas[quem] = nova

    def motor(self, linha: str, quem: str = "navegador") -> str:
        r = traduzir(linha)
        if r:
            self.dizer(quem, *r)
        return r[0] if r else ""

    def acabou(self, quem: str) -> None:
        with self.trava:
            velha = self.ativas.pop(quem, None)
            if velha:
                self.recentes.append(velha)

    def fato(self, quem: str, texto: str, falha: bool = False) -> None:
        with self.trava:
            self.recentes.append(self._novo(quem, texto, "", falha))

    def ver(self) -> dict:
        with self.trava:
            return {"ativas": sorted(self.ativas.values(), key=lambda a: a["id"]), "recentes": list(self.recentes)}
