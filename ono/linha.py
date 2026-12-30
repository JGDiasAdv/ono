"""Linha do tempo do processo trabalhista: confere o que o Claude leu nos autos antes de ir para a tela.

As 34 situações, os textos e a ordem das etapas vêm do protótipo do escritório (22/12/2026); os textos ficam em interface/linha.js.
"""
from __future__ import annotations

import datetime as dt
import re

SITUACOES = {
    "prot": "Aguardando a empresa ser notificada",
    "emenda": "Juiz pediu complemento da petição",
    "audm": "Audiência marcada",
    "conc": "Audiência de conciliação marcada",
    "audp": "Prazo para responder à defesa e aos documentos",
    "perm": "Perícia marcada",
    "laudoa": "Aguardando o laudo do perito",
    "laudo": "Laudo entregue, em análise",
    "escl": "Esclarecimentos pedidos ao perito",
    "instm": "Audiência de instrução marcada",
    "concl": "Aguardando a sentença",
    "sdat": "Sentença com data marcada",
    "sent": "Sentença publicada",
    "ed": "Pedido de esclarecimento da sentença",
    "rotrt": "Recurso aguardando julgamento no TRT",
    "pauta": "Julgamento marcado no TRT",
    "acord": "Decisão do TRT publicada",
    "rr": "Recurso de revista em análise",
    "tst": "Aguardando decisão no TST",
    "trans": "De volta à Vara para os cálculos",
    "calc": "Cálculos em elaboração ou discussão",
    "homol": "Cálculos aprovados pelo juiz",
    "exec": "Cobrança em andamento",
    "emb": "Empresa discute a cobrança",
    "rpv": "Aguardando RPV ou precatório",
    "acordo": "Acordo homologado, pagamento em curso",
    "arqp": "Arquivado provisoriamente",
    "alv": "Valor depositado, aguardando liberação",
    "cert": "Certidão de crédito em emissão",
    "certok": "Certidão de crédito emitida",
    "hab": "Crédito apresentado na recuperação judicial",
    "rjpag": "Crédito aceito, aguardando pagamento",
    "fim": "Processo encerrado",
    "arq": "Arquivado sem julgamento do pedido",
}
AUDIENCIA = ("indef", "una", "frac", "conv")
MOMENTO = ("indef", "antes", "depois")
RECUPERACAO = ("nao", "sim", "parte", "conferir")
PERICIAS = ("med", "erg", "ins", "pic")
_TRABALHISTA = re.compile(r"\.5\.\d\d\.")


def _dia(v) -> str:
    try:
        return dt.date.fromisoformat(str(v or "")[:10]).isoformat()
    except ValueError:
        return ""


def _marcada(v) -> str:
    """Dia e hora, quando houver. Sem hora no documento, fica só o dia: a tela não inventa horário."""
    v = str(v or "").strip()
    if not _dia(v):
        return ""
    try:
        return dt.datetime.fromisoformat(v).strftime("%Y-%m-%dT%H:%M") if len(v) > 10 else v
    except ValueError:
        return _dia(v)


def conferir(linhas, processos: list[str]) -> list[dict]:
    """Só entra o que tem situação conhecida, data possível e número deste pedido. O resto é descartado, nunca adivinhado."""
    boas, hoje = {}, dt.date.today().isoformat()
    for x in linhas if isinstance(linhas, list) else []:
        if not isinstance(x, dict) or x.get("processo") not in processos or not _TRABALHISTA.search(x["processo"]):
            continue
        h = [{"data": _dia(e.get("data")), "situacao": e.get("situacao"), "marcada": _marcada(e.get("marcada")), "documento": str(e.get("documento") or "")[:160]}
             for e in x.get("historico") or [] if isinstance(e, dict) and e.get("situacao") in SITUACOES]
        h = sorted((e for e in h if e["data"] and e["data"] <= hoje), key=lambda e: e["data"])[-40:]
        if not h:
            continue
        per = x.get("pericia")
        boas[x["processo"]] = {
            "processo": x["processo"], "historico": h, "empresa": str(x.get("empresa") or "").strip()[:160], "suspenso": x.get("suspenso") is True,
            "audiencia": x.get("audiencia") if x.get("audiencia") in AUDIENCIA else "indef", "momento": x.get("momento") if x.get("momento") in MOMENTO else "indef",
            "recuperacao": x.get("recuperacao") if x.get("recuperacao") in RECUPERACAO else "nao",
            "pericia": [p for p in PERICIAS if p in per] if isinstance(per, list) else None}
    return [boas[n] for n in processos if n in boas]


def corrigir(linhas: list[dict], processo: str, situacao: str) -> None:
    """A pessoa confirma ou corrige a etapa que o Claude leu. O histórico anterior fica."""
    x = next((x for x in linhas if x["processo"] == processo), None)
    if x is None or situacao not in SITUACOES:
        raise ValueError("Escolha a situação da lista.")
    u = x["historico"][-1]
    if u["situacao"] != situacao:
        u.update(situacao=situacao, marcada="", documento="Corrigido por uma pessoa no ONO")
    x["confirmada"] = dt.datetime.now().isoformat(timespec="seconds")
