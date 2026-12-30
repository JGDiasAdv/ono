"""Pensar no nome antes de procurar: tira o comando da frase, monta outras grafias e reconhece nome parecido.

A busca do Infinitum compara o texto ao pé da letra: "Bruno da Silva Exemplo" não acha BRUNO EXEMPLO DA SILVA, e "Júlia" não acha JULIA.
Por isso o programa entrega ao Claude pedaços curtos do nome, sem acento, e procura do mesmo jeito na lista do Astrea."""
from __future__ import annotations

import difflib
import re
import unicodedata

LIGACAO = {"de", "da", "do", "das", "dos", "e"}
PEDIR = {"puxa", "puxar", "puxe", "busca", "buscar", "busque", "baixa", "baixar", "baixe", "procura", "procurar", "procure", "traz", "trazer", "traga", "pega", "pegar", "pegue", "consulta", "consultar", "consulte",
         "processo", "processos", "autos", "cliente", "clientes", "todos", "todas"}
MIOLO = PEDIR | LIGACAO | {"o", "a", "os", "as", "ai", "me", "pra", "mim", "sr", "sra", "senhor", "senhora", "nome"}
GRAFIAS = [g.split() for g in ("luiz luis", "luiza luisa", "souza sousa", "tereza teresa thereza", "tiago thiago", "felipe filipe phelipe", "vitor victor", "vitoria victoria", "mateus matheus", "rafael raphael", "rafaela raphaela",
                               "cristina christina", "cristiane christiane", "jeferson jefferson", "welington wellington", "wanderson vanderson", "valter walter", "vagner wagner", "vanessa wanessa", "menezes meneses", "queiroz queiros",
                               "lourdes lurdes", "edson edison", "manoel manuel", "emanuel emmanuel", "marcelo marcello", "ana anna", "tais thais", "taina thayna tayna", "cesar cezar", "helena elena", "igor ygor", "ivone yvone",
                               "elisangela elizangela", "elisabete elizabete elizabeth elisabeth", "isabel izabel", "isabela izabela isabella", "rosangela rozangela", "neuza neusa", "correia correa", "goncalves gonsalves", "batista baptista", "tome thome", "rute ruth", "davi david")]
IGUAL = {p: g[0] for g in GRAFIAS for p in g}
MAX_VARIACOES = 12


def palavras(t) -> list[str]:
    s = unicodedata.normalize("NFD", str(t or "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9 ]", " ", s).split()


def so_o_nome(busca: str) -> str:
    """"puxa todos os processos do João Silva" vira "João Silva". Nome digitado sozinho não muda."""
    ps = str(busca or "").split()
    simples = [" ".join(palavras(p)) for p in ps]
    if not simples or simples[0] not in PEDIR:
        return str(busca or "").strip()
    i = 0
    while i < len(ps) and simples[i] in MIOLO:
        i += 1
    return " ".join(ps[i:]) or str(busca).strip()


def variacoes(busca: str) -> list[str]:
    """As buscas a fazer, da mais exata para a mais aberta. Sempre pedaços que podem aparecer seguidos no cadastro."""
    nome = so_o_nome(busca)
    if re.search(r"\d{5}", nome):
        return []
    ps = palavras(nome)
    fortes = [p for p in ps if p not in LIGACAO]
    if not fortes:
        return []
    tenta = [" ".join(ps), " ".join(fortes)]
    if len(fortes) > 1:
        curtos = [" ".join(ps[:ps.index(fortes[1]) + 1]) if fortes[1] in ps else " ".join(fortes[:2]), f"{fortes[0]} {fortes[-1]}", *(f"{fortes[0]} {p}" for p in fortes[1:-1])]
        tenta += curtos
        for c in curtos:   # a outra grafia do nome: Luiz e Luis, Souza e Sousa
            cs = c.split()
            tenta += [" ".join([*cs[:i], outra, *cs[i + 1:]]) for i, p in enumerate(cs) for g in GRAFIAS if p in g for outra in g if outra != p]
        fim = [i for i, p in enumerate(ps) if p not in LIGACAO][-2]
        tenta.append(" ".join(ps[fim:]))
    else:
        tenta += [o for g in GRAFIAS if fortes[0] in g for o in g]
    return list(dict.fromkeys(tenta))[:MAX_VARIACOES]


def _bate(a: str, b: str) -> bool:
    a, b = IGUAL.get(a, a), IGUAL.get(b, b)
    return a == b or (min(len(a), len(b)) >= 4 and a[0] == b[0] and difflib.SequenceMatcher(None, a, b).ratio() >= .84)


def grau(busca: str, texto: str) -> int:
    """3: todas as palavras, iguais. 2: todas, com outra grafia ou erro de digitação. 1: o primeiro nome e parte dos sobrenomes. 0: outra pessoa."""
    quer, tem = [p for p in palavras(so_o_nome(busca)) if p not in LIGACAO], [p for p in palavras(texto) if p not in LIGACAO]
    if not quer or not tem:
        return 0
    if set(quer) <= set(tem):
        return 3
    batem = [any(_bate(p, t) for t in tem) for p in quer]
    if all(batem):
        return 2
    return 1 if len(quer) >= 3 and batem[0] and sum(batem) >= 2 and _bate(quer[0], tem[0]) else 0
