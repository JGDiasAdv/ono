"""Os andamentos que o tribunal mostrou em cada processo do pedido, para a tela. Vão à parte do estado, que é lido o tempo todo e precisa ser leve."""
from __future__ import annotations

import re
import unicodedata

from . import caminhos as K

CAMPOS = ("data", "grau", "titulo", "id_unico", "documento", "evento", "assinou")
# documento que o próprio juízo faz: pode sair no mesmo segundo que outro sem ser anexo dele
DO_JUIZO = re.compile(r"(intima[cç][aã]o|notifica[cç][aã]o|certid[aã]o|despacho|decis[aã]o|senten[cç]a|ac[oó]rd[aã]o|ata da audi[eê]ncia|edital|mandado|e-?carta)\b[^\d]{0,40}$", re.I)


def _anexos(movs: list[dict]) -> set[int]:
    """Anexo é prova que veio com uma petição: a sentença de outro processo, juntada como prova, não pode aparecer como a deste.
    Pedido guardado antes da 1.13.0 não diz o que é anexo; ali vale o que o PJe faz: petição e anexos entram no mesmo segundo."""
    if any(m.get("anexo_de") for m in movs):
        return {i for i, m in enumerate(movs) if m.get("anexo_de")}
    fora, vistos = set(), set()
    for i, m in enumerate(movs):
        if m.get("documento"):
            chave = m.get("grau"), m.get("data")
            if chave in vistos and len(str(m.get("data"))) > 16 and not DO_JUIZO.match(str(m.get("titulo") or "").strip()):
                fora.add(i)
            vistos.add(chave)
    return fora


# de quem é a peça que só um lado pode apresentar, quando o tribunal não diz quem juntou
PELO_TIPO = ((re.compile(r"(peticao inicial|(emenda|aditamento) a (peticao )?inicial|replica)\b"), "ativo"), (re.compile(r"(contestacao|reconvencao)\b"), "passivo"),
             (re.compile(r"(apresentacao de )?(laudo pericial|esclarecimentos (ao laudo|peric|do perito)|proposta de honorarios periciais)"), "Perito"))


def _lim(t) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFD", str(t or "")).encode("ascii", "ignore").decode().lower()).strip()


def _lado(m: dict) -> str:
    """O que o tribunal informou. No 2º grau e no TST, polo ativo é quem recorreu, que pode ser a empresa: ali só vale o papel escrito."""
    papel, polo = _lim(m.get("papel")), _lim(m.get("polo"))
    for texto in (papel, polo):
        for rx, lado in ((r"perit", "Perito"), (r"ministerio publico|procurador do trabalho|\bmpt\b", "Ministério Público"), (r"servidor|magistrad|\bjuiz|desembargador|diretor|assessor|oficial|movimento", "juizo"),
                         (r"reclamante|exequente|requerente|\bautora?\b", "ativo"), (r"reclamad|executad|requerid|\breu\b|\bre\b", "passivo"), (r"terceir", "Terceiro")):
            if re.search(rx, texto):
                return lado
    if polo in ("ativo", "passivo"):
        return polo if m.get("grau") == "1º grau" else {"ativo": "Recorrente", "passivo": "Recorrido"}[polo]
    return ""


def _partes(movs: list[dict], numero: str) -> dict[int, tuple[str, bool]]:
    """{posição: (quem juntou, se foi deduzido pelo tipo da peça)}. O que não dá para saber fica de fora: a tela diz que o tribunal não informou."""
    nomes = {"ativo": "Reclamante", "passivo": "Reclamada"} if re.search(r"\.5\.\d\d\.", numero) else {"ativo": "Autor", "passivo": "Réu"}
    lados = {i: _lado(m) for i, m in enumerate(movs)}
    de_quem: dict[str, set] = {}
    for i, m in enumerate(movs):   # o mesmo advogado, no 1º grau, diz de que lado está quem recorre
        if m.get("assinou") and lados[i] in nomes:
            de_quem.setdefault(_lim(m["assinou"]), set()).add(lados[i])
    fora = {}
    for i, m in enumerate(movs):
        lado, conhecido = lados[i], de_quem.get(_lim(m.get("assinou")), set())
        if lado in ("", "Recorrente", "Recorrido") and len(conhecido) == 1:
            lado = next(iter(conhecido))
        if lado and lado != "juizo":
            fora[i] = nomes.get(lado, lado), False
        elif not lado:
            t = re.sub(r"^juntada a peticao de ", "", _lim(m.get("titulo")))
            achou = next((q for rx, q in PELO_TIPO if rx.match(t)), "") if m.get("documento") or t != _lim(m.get("titulo")) else ""
            if achou:
                fora[i] = nomes.get(achou, achou), True
    return fora


def _por_processo(resultado) -> dict[str, dict]:
    """De cada processo, a consulta com a lista mais completa: uma pesquisa extra só de decisões pode trazer menos."""
    fora: dict[str, dict] = {}
    for c in (resultado or {}).get("consultas") or []:
        if c.get("situacao") != "falhou" and c.get("movimentos") and len(c["movimentos"]) >= len(fora.get(c["processo"], {}).get("movimentos") or []):
            fora[c["processo"]] = {**c, "movimentos": [{**m, "grau": {1: "1º grau", 2: "2º grau"}.get(m.get("grau"), m.get("grau") or "")} for m in c["movimentos"]]}   # pedido antigo guardou só o número do grau
    return fora


def _chave(m: dict) -> tuple:
    return m.get("grau") or "", str(m.get("data") or "")[:10], re.sub(r"\s+", " ", str(m.get("titulo") or "")).strip().lower()


def _novas(movs: list[dict], antes: list[dict]) -> set[int]:
    """Nova é a que não estava na consulta anterior e não é mais velha que a última vista naquele grau. Grau que não tinha sido lido não conta."""
    vistas, ate = {_chave(m) for m in antes}, {}
    for g, dia, _ in vistas:
        ate[g] = max(ate.get(g, ""), dia)
    return {i for i, m in enumerate(movs) if _chave(m) not in vistas and _chave(m)[0] in ate and _chave(m)[1] >= ate[_chave(m)[0]]}


def do_pedido(ident: str, pedidos: dict[str, dict]) -> dict:
    """{processo: {andamentos, comparado_com}}. A comparação usa a consulta anterior do mesmo processo, de qualquer pedido, inclusive da Liz."""
    if ident not in pedidos:
        raise ValueError("Esse pedido não existe mais.")
    fora = {}
    for numero, c in (_por_processo(K.ler_json(K.PEDIDOS / ident / "resultado.json")) or _por_processo(K.ler_json(K.PEDIDOS / ident / "adiantado.json"))).items():
        em, antes = str(c.get("consultado_em") or ""), None
        for i, e in pedidos.items():
            if i == ident or numero not in (e.get("processos") or []):
                continue
            o = _por_processo(K.ler_json(K.PEDIDOS / i / "resultado.json")).get(numero)
            # portal diferente escreve o mesmo andamento com outras palavras: comparar daria "nova" falsa
            if o and o.get("onde") == c.get("onde") and str(o.get("consultado_em") or "") < em and (not antes or o["consultado_em"] > antes["consultado_em"]):
                antes = o
        novas = _novas(c["movimentos"], antes["movimentos"]) if antes else set()
        anexos, partes = _anexos(c["movimentos"]), _partes(c["movimentos"], numero)
        fora[numero] = {"comparado_com": antes["consultado_em"] if antes else "",
                        "andamentos": [{**{k: m[k] for k in CAMPOS if m.get(k)}, **({"nova": True} if i in novas else {}), **({"anexo": True} if i in anexos else {}),
                                         **({"parte": partes[i][0], **({"pelo_tipo": True} if partes[i][1] else {})} if i in partes and i not in anexos else {})} for i, m in enumerate(c["movimentos"]) if m.get("data") and m.get("titulo")]}
    return fora
