# -*- coding: utf-8 -*-
"""Cadastro dos sistemas eproc (e Projudi) que o robô acessa.

Cada INSTÂNCIA é um endereço de eproc com login próprio (1º grau, 2º grau ou seção
judiciária). O tribunal sai do número CNJ do processo (J.TR) e, nos TRFs, a seção
sai do código de origem (OOOO).
"""
import re

# id, tribunal, nome legível, endereço base, grau
INSTANCIAS = [
    ("TJRS-1G", "TJRS", "TJRS 1º grau", "https://eproc1g.tjrs.jus.br/eproc/", 1),
    ("TJRS-2G", "TJRS", "TJRS 2º grau", "https://eproc2g.tjrs.jus.br/eproc/", 2),
    ("TJSC-1G", "TJSC", "TJSC 1º grau", "https://eproc1g.tjsc.jus.br/eproc/", 1),
    ("TJSC-2G", "TJSC", "TJSC 2º grau", "https://eproc2g.tjsc.jus.br/eproc/", 2),
    ("TJSE-1G", "TJSE", "TJSE 1º grau", "https://eproc1g.tjse.jus.br/eproc/", 1),
    ("TJSE-2G", "TJSE", "TJSE 2º grau", "https://eproc2g.tjse.jus.br/eproc/", 2),
    ("TJRJ-1G", "TJRJ", "TJRJ 1º grau", "https://eproc1g.tjrj.jus.br/eproc/", 1),
    ("TJRJ-2G", "TJRJ", "TJRJ 2º grau", "https://eproc2g.tjrj.jus.br/eproc/", 2),
    ("TJMG-1G", "TJMG", "TJMG 1º grau", "https://eproc1g.tjmg.jus.br/eproc/", 1),
    ("TJMG-2G", "TJMG", "TJMG 2º grau", "https://eproc2g.tjmg.jus.br/eproc/", 2),
    ("TJBA-1G", "TJBA", "TJBA 1º grau", "https://eproc1g.tjba.jus.br/eproc/", 1),
    ("TJPR-1G", "TJPR", "TJPR 1º grau", "https://eproc1g.tjpr.jus.br/eproc/", 1),
    ("TJPR-2G", "TJPR", "TJPR 2º grau", "https://eproc2g.tjpr.jus.br/eproc/", 2),
    ("TJTO-1G", "TJTO", "TJTO 1º grau", "https://eproc1.tjto.jus.br/eprocV2_prod_1grau/", 1),
    ("TJTO-2G", "TJTO", "TJTO 2º grau", "https://eproc2.tjto.jus.br/eprocV2_prod_2grau/", 2),
    # em implantação; ainda sem endereço confirmado do 2º grau (22/12/2026)
    ("TJAC-1G", "TJAC", "TJAC 1º grau", "https://eproc1g.tjac.jus.br/eproc/", 1),
    ("TJAL-1G", "TJAL", "TJAL 1º grau", "https://eproc1g.tjal.jus.br/eproc/", 1),
    ("TJMS-1G", "TJMS", "TJMS 1º grau", "https://eproc1g.tjms.jus.br/eproc/", 1),
    # base EF: Execução Fiscal e Fazenda Pública, inclusive JEFAZ
    ("TJSP-1G-EF", "TJSP", "TJSP 1º grau - Fazenda Pública/JEFAZ", "https://eproc1g-ef.tjsp.jus.br/eproc/", 1),
    ("TJSP-1G", "TJSP", "TJSP 1º grau", "https://eproc1g.tjsp.jus.br/eproc/", 1),
    ("TJSP-2G", "TJSP", "TJSP 2º grau", "https://eproc2g.tjsp.jus.br/eproc/", 2),
    ("TRF2-JFRJ", "TRF2", "TRF2 - Justiça Federal RJ", "https://eproc.jfrj.jus.br/eproc/", 1),
    ("TRF2-JFES", "TRF2", "TRF2 - Justiça Federal ES", "https://eproc.jfes.jus.br/eproc/", 1),
    ("TRF2-2G", "TRF2", "TRF2 2º grau", "https://eproc.trf2.jus.br/eproc/", 2),
    ("TRF4-JFRS", "TRF4", "TRF4 - Justiça Federal RS", "https://eproc.jfrs.jus.br/eprocV2/", 1),
    ("TRF4-JFSC", "TRF4", "TRF4 - Justiça Federal SC", "https://eproc.jfsc.jus.br/eprocV2/", 1),
    ("TRF4-JFPR", "TRF4", "TRF4 - Justiça Federal PR", "https://eproc.jfpr.jus.br/eprocV2/", 1),
    ("TRF4-2G", "TRF4", "TRF4 2º grau", "https://eproc.trf4.jus.br/eproc2trf4/", 2),
    ("TRF6-1G", "TRF6", "TRF6 - Justiça Federal MG", "https://eproc1g.trf6.jus.br/eproc/", 1),
    ("TRF6-2G", "TRF6", "TRF6 2º grau", "https://eproc2g.trf6.jus.br/eproc/", 2),
]
PROJUDI = {"PROJUDI-TJBA": ("TJBA", "Projudi TJBA (juizados)", "https://projudi.tjba.jus.br/projudi/")}

TRIBUNAIS = ["TJAC", "TJAL", "TJBA", "TJMG", "TJMS", "TJPR", "TJRJ", "TJRS", "TJSC", "TJSE", "TJSP", "TJTO", "TRF2", "TRF4", "TRF6"]

# palavras que identificam o tribunal no nome da conta do autenticador
PALAVRAS = {
    "TJRS": ("tjrs",), "TJSC": ("tjsc",), "TJSE": ("tjse",), "TJRJ": ("tjrj",), "TJMG": ("tjmg",),
    "TJBA": ("tjba",), "TJSP": ("tjsp",), "TJPR": ("tjpr",), "TRF2": ("trf2", "jfrj", "jfes"),
    "TJTO": ("tjto",), "TJAC": ("tjac",), "TJAL": ("tjal",), "TJMS": ("tjms",),
    "TRF4": ("trf4", "jfrs", "jfsc", "jfpr"), "TRF6": ("trf6", "jfmg"), "PROJUDI": ("projudi",),
}

# J.TR do número CNJ -> tribunal
JTR = {"8.21": "TJRS", "8.24": "TJSC", "8.25": "TJSE", "8.19": "TJRJ", "8.13": "TJMG", "8.05": "TJBA",
       "8.26": "TJSP", "8.27": "TJTO", "8.01": "TJAC", "8.02": "TJAL", "8.12": "TJMS", "8.16": "TJPR", "4.02": "TRF2", "4.04": "TRF4", "4.06": "TRF6"}

RX_CNJ = re.compile(r"(\d{7})-?(\d{2})\.?(\d{4})\.?(\d)\.?(\d{2})\.?(\d{4})")


def instancia(iid):
    for i in INSTANCIAS:
        if i[0] == iid:
            return {"id": i[0], "tribunal": i[1], "nome": i[2], "base": i[3], "grau": i[4]}
    raise KeyError(iid)


def instancias_do_tribunal(trib):
    return [instancia(i[0]) for i in INSTANCIAS if i[1] == trib]


def numero_cnj(txt):
    """Normaliza para NNNNNNN-DD.AAAA.J.TR.OOOO (ou None)."""
    m = RX_CNJ.search(txt or "")
    if not m:
        return None
    return f"{m[1]}-{m[2]}.{m[3]}.{m[4]}.{m[5]}.{m[6]}"


def numeros_cnj(txt):
    return list(dict.fromkeys(f"{m[1]}-{m[2]}.{m[3]}.{m[4]}.{m[5]}.{m[6]}" for m in RX_CNJ.finditer(txt or "")))


def tribunal_do_numero(numero):
    m = RX_CNJ.search(numero or "")
    return JTR.get(f"{m[4]}.{m[5]}") if m else None


def eh_eproc(numero):
    return tribunal_do_numero(numero) is not None


def instancias_do_numero(numero):
    """Instâncias onde procurar o processo, na ordem: a mais provável primeiro, depois as demais
    do mesmo tribunal (o eproc mantém o mesmo número no 1º e no 2º grau)."""
    trib = tribunal_do_numero(numero)
    if not trib:
        return []
    origem = RX_CNJ.search(numero)[6]
    todas = instancias_do_tribunal(trib)
    prefer = None
    if origem in ("0000", "7000"):   # 7000 = 2º grau nos TJs do eproc (ex.: agravo no TJRS)
        prefer = next((i for i in todas if i["grau"] == 2), None)
    elif trib == "TRF4":
        prefer = {"70": "TRF4-JFPR", "71": "TRF4-JFRS", "72": "TRF4-JFSC"}.get(origem[:2])
        prefer = instancia(prefer) if prefer else None
    elif trib == "TRF2":
        prefer = {"50": "TRF2-JFES", "51": "TRF2-JFRJ"}.get(origem[:2])
        prefer = instancia(prefer) if prefer else None
    else:
        prefer = next((i for i in todas if i["grau"] == 1), None)
    ordem = ([prefer] if prefer else []) + [i for i in todas if not prefer or i["id"] != prefer["id"]]
    # nos TRFs, depois da seção provável basta o 2º grau (as outras seções só se nada for achado)
    return ordem


# Tribunal que ainda divide os processos com outro sistema. Só entra aqui o que foi conferido no site do próprio tribunal (23/12/2026).
# O número não diz em qual sistema o processo está: no TJSP a mudança é por área, e no TJPR começou só pelo Juizado Especial Cível.
OUTRO_SISTEMA = {"TJSP": "e-SAJ", "TJPR": "Projudi", "TJBA": "PJe"}


def nao_achei(trib, onde, disse=""):
    """A frase para a pessoa. Começa sempre igual: o ONO e as novidades reconhecem "não encontrado no eproc"."""
    outro = OUTRO_SISTEMA.get(trib)
    return (f"não encontrado no eproc do {trib}. Procurei em {', '.join(onde)}." + (f" O site disse: {disse}." if disse else "")
            + (f" O {trib} ainda tem processos no {outro}." if outro else " Ele pode estar no sistema antigo do tribunal, em segredo de justiça ou fora do acesso do seu login."))


def tribunal_pelo_rotulo(rotulo):
    t = (rotulo or "").lower()
    achados = [k for k, ps in PALAVRAS.items() if any(p in t for p in ps)]
    return achados[0] if len(achados) == 1 else None
