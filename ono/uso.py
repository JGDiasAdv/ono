"""Quantas consultas o ONO fez em cada tribunal. Os TRTs bloqueiam a credencial que passa de um limite no mês, e o login é o do escritório.

Uma consulta aqui é uma ida ao tribunal por causa de um processo. Os tribunais não publicam como contam, então o limite do ONO fica abaixo do deles.
O arquivo guarda só o tribunal, o dia e a quantidade."""
from __future__ import annotations

import datetime as dt
import threading

from . import caminhos as K

JANELA = 30          # dias somados
PARTE_DO_LOTE = .8   # o lote para aqui; o que sobra é da Liz e de quem está na tela


class Uso:
    def __init__(self, arq=None):
        self.arq, self.trava = arq or K.BASE / "consultas_feitas.json", threading.Lock()
        d = K.ler_json(self.arq, {}) or {}
        self.dias: dict[str, dict[str, int]] = {t: {x: n for x, n in v.items() if isinstance(n, int)} for t, v in (d.get("tribunais") or {}).items() if isinstance(v, dict)}
        self.noites: dict[str, int] = {k: n for k, n in (d.get("noites") or {}).items() if isinstance(n, int)}

    def _gravar(self) -> None:
        velho = (dt.date.today() - dt.timedelta(days=62)).isoformat()
        self.dias = {t: {x: n for x, n in v.items() if x >= velho} for t, v in self.dias.items()}
        self.noites = {k: n for k, n in self.noites.items() if k >= velho}
        K.gravar_json(self.arq, {"tribunais": self.dias, "noites": self.noites})

    def somar(self, tribunal: str, n: int = 1) -> None:
        with self.trava:
            v, hoje = self.dias.setdefault(tribunal, {}), dt.date.today().isoformat()
            v[hoje] = v.get(hoje, 0) + n
            self._gravar()

    def mes(self, tribunal: str) -> int:
        desde = (dt.date.today() - dt.timedelta(days=JANELA - 1)).isoformat()
        with self.trava:
            return sum(n for x, n in self.dias.get(tribunal, {}).items() if x >= desde)

    def somar_noite(self, noite: str) -> None:
        with self.trava:
            self.noites[noite] = self.noites.get(noite, 0) + 1
            self._gravar()

    def ver(self, limite: int) -> dict:
        l = [{"id": t, "total": self.mes(t)} for t in list(self.dias)]
        return {"limite": limite, "dias": JANELA, "lista": sorted((x for x in l if x["total"]), key=lambda x: -x["total"])}


def noite_de(agora: dt.datetime, inicio: int, fim: int) -> str:
    """A noite a que este momento pertence, pelo dia em que ela começou. Vazio: é dia, e o lote da noite não começa processo novo."""
    h = agora.hour
    if inicio <= fim:   # janela dentro do mesmo dia
        return agora.date().isoformat() if inicio <= h < fim else ""
    return agora.date().isoformat() if h >= inicio else (agora.date() - dt.timedelta(days=1)).isoformat() if h < fim else ""
