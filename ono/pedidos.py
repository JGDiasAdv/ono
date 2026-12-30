"""Fila de pedidos. Cada pedido é uma pasta em pedidos\\<id>, e o andamento fica em estado.json.

    localizar ─ (escolher) ─ baixar ─ responder ─ pronto
                                 └───────┴──────── falhou / cancelado

Trabalham ao mesmo tempo até seis navegadores (baixar) e seis leituras do Claude (localizar e responder). Quem pode andar junto está em motor_exec.conflito.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import shutil
import threading
import time
import unicodedata
import uuid
from pathlib import Path

from . import caminhos as K
from . import claude
from . import linha
from . import configuracao as C
from . import markdown
from . import procura
from . import recebidos
from . import diagnostico
from . import tribunais as T
from .uso import PARTE_DO_LOTE, Uso, noite_de
from .motor_exec import Cancelado, Motores

DO_NAVEGADOR, DO_CLAUDE = "baixar", ("localizar", "responder")
ATIVOS = (DO_NAVEGADOR, *DO_CLAUDE)
BUSCAS_EXTRAS = 2
LEITURAS = 6           # Claudes lendo ao mesmo tempo, um pedido cada
NAO_ACHEI_VALE = 600   # o tribunal disse que não tem: por 10 minutos o ONO não procura o mesmo processo de novo
MAX_LOTE = 100         # processos numa ordem só; cada um vira um pedido próprio
PAUSA_CLAUDE = (900, 3600)   # o uso da conta acabou: espera 15 minutos, depois mais, até uma hora
DESISTIR_CLAUDE = 24 * 3600
SUSPENSO = 90          # segundos sem o relógio da fila bater: o computador dormiu ou travou nesse meio tempo
SENHA_VALE = 24 * 3600  # guardou a senha: volta sozinho só o que parou por causa dela no último dia
NOVA_TENTATIVA = 20   # segundos até tentar de novo quando a falha não é de login
TENTA_NA_HORA = (1, 3)   # duas novas tentativas seguidas, a segunda com três vezes mais espera
VOLTAS = (600, 1800, 7200)   # não veio de jeito nenhum: o ONO volta sozinho em 10 minutos, meia hora e duas horas
VOLTA_VALE = 24 * 3600
# login, senha, captcha, recusa e excesso de acessos não se resolvem insistindo, e insistir pode bloquear a conta
RX_NAO_INSISTIR = re.compile(r"login|entrei|entrar|entrou|senha|autenticador|código|captcha|bloque|sem acesso|recus|\b403\b|\b429\b|limitou|suspens", re.I)
RX_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9.-]{0,79}")
GRAUS = {"primeirograu": "1º grau", "segundograu": "2º grau", "tst": "TST"}


# perguntas que só o conteúdo dos documentos responde; as outras começam pela lista de andamentos, que não baixa nada
RX_AUTOS = re.compile(r"\bresum|\bautos\b|\bintegra\b|(processo|tudo) (todo|inteiro|completo)|\bpeticao\b|\binicial\b(?! *(designad|marcad))|contesta|\bdefesa\b|\breplica\b|laudo|\bprovas?\b|documento|depoiment|testemunh"
                      r"|calculo|\bvalor|quanto|\bpedidos\b|fundament|tese|\bpartes\b|\bbaix(ar|e|a) ")


def leitura_para(pergunta: str) -> dict:
    """A pesquisa mais leve que deve responder. Se faltar conteúdo, o Claude pede a decisão ou os autos depois."""
    p = unicodedata.normalize("NFD", str(pergunta or "")).encode("ascii", "ignore").decode().lower()
    if RX_AUTOS.search(re.sub(r"audiencia\s+inicial", "audiencia", p)):
        return {"tipo": "autos"}
    return {"tipo": "movimentacoes", "dias": 3650}


class Falha(Exception):
    """Falha explicada para a pessoa. 'acao' diz qual botão a tela mostra."""
    def __init__(self, motivo: str, acao: str = "", nao_tem: bool = False):
        super().__init__(motivo)
        self.acao, self.nao_tem = acao, nao_tem or acao == "nao-achei"   # nao_tem: o tribunal respondeu que não tem esse processo


def motivo_e_acao(texto: str) -> tuple[str, str]:
    """Processo que não está no sistema do tribunal não é falha de conexão: não adianta repetir nem conferir o relógio. O caminho é o PDF."""
    if "não encontrado no eproc" in texto and "consegui entrar" not in texto and "sem acesso (" not in texto:
        return texto.rstrip(". ") + ". Baixe o PDF no site do tribunal e use Enviar PDF do processo.", "nao-achei"
    if re.search(r"processo não encontrado (?:no 1º|ou sem documentos)", texto) and not re.search(r"não entrei|não respondeu|HTTP|sem acesso ao", texto):   # TRT: entrou nos graus e não está lá
        return texto.rstrip(". ") + ". Baixe o PDF no site do tribunal e use Enviar PDF do processo.", "nao-achei"
    return texto, "repetir"


def juntar_motivos(falhas: list[dict]) -> str:
    """Vários processos falharam: cada um com o seu motivo, e os iguais numa linha só."""
    por_motivo: dict[str, list[str]] = {}
    for c in falhas:
        m = re.sub(r"^Não consegui (?:consultar|baixar) o processo [\d.-]+?(?: no TJPE)?\. ", "", c["motivo"])
        por_motivo.setdefault(m[:1].upper() + m[1:], []).append(c["processo"])
    return "\n".join(f"{', '.join(ns)}: {m}" for m, ns in por_motivo.items())


class BuscaEncerrada(Falha):
    """Permite repetir manualmente, sem uma segunda busca automática."""


class Espera(Exception):
    """O tribunal está em manutenção ou fora do ar: o pedido aguarda ele voltar."""
    def __init__(self, sites: list[str]):
        super().__init__(", ".join(sites))
        self.sites = sites


class Sozinho(Exception):
    """O PJe não aceitou dois navegadores juntos: refazer este pedido com um só."""


def agora() -> str:
    return dt.datetime.now().isoformat(timespec="seconds")


def simples(t: str) -> str:
    s = unicodedata.normalize("NFD", str(t or "")).encode("ascii", "ignore").decode().lower()
    return " ".join(re.sub(r"[^a-z0-9 ]", " ", s).split())


def sistema(numero: str) -> str:
    import tribunais_eproc as te
    m = K.RX_CNJ.fullmatch(numero)
    if not m:
        return ""
    if m[4] == "5" and 1 <= int(m[5]) <= 24:
        return "trt"
    if te.eh_eproc(numero):
        return "eproc"
    if (m[4], m[5]) == ("8", "17"):
        return "tjpe"
    import consulta_esaj
    return "esaj" if consulta_esaj.tribunal_do_numero(numero) else "jusbr"   # o resto do país: pela porta nacional do CNJ


def grupos_de(numeros: list[str]) -> set:
    """O que o pedido ocupa enquanto roda: o processo e o login do tribunal. Os TRTs e o TJPE usam o mesmo login (PDPJ)."""
    import tribunais_eproc as te
    g = {f"proc:{n}" for n in numeros} | {f"trt:{int(m[5])}" for n in numeros if sistema(n) == "trt" and (m := K.RX_CNJ.fullmatch(n))}
    for n in numeros:
        g |= {"trt": {"pdpj"}, "tjpe": {"pdpj", "tjpe"}, "eproc": {f"eproc:{te.tribunal_do_numero(n)}"}, "esaj": {"esaj", "pdpj"}, "jusbr": {"pdpj"}}.get(sistema(n), set())
    return g


def candidatos_astrea(busca: str) -> dict | None:
    d = K.ler_json(K.DADOS_MOTOR / "astrea_processos.json")
    if not isinstance(d, dict):
        return None
    lista, digitado, melhor = d.get("processos") or [], K.numeros(busca), 3
    if digitado:   # pelo número: acha de quem é e traz todos os processos dessa pessoa
        donos = {simples(p.get("cliente")) for p in lista if K.numeros(p.get("numero") or "") == digitado[:1]} - {""}
        serve = lambda p: simples(p.get("cliente")) in donos or K.numeros(p.get("numero") or "") == digitado[:1]  # noqa: E731
    else:
        notas = {id(p): procura.grau(busca, f"{p.get('cliente')} {p.get('titulo')}") for p in lista}
        melhor = max(notas.values(), default=0)   # só abre a busca quando o nome como foi escrito não existe na lista
        serve = lambda p: melhor and notas[id(p)] == melhor  # noqa: E731
    achados = []
    for p in lista:
        if serve(p):
            achados.append({"processo": (K.numeros(p.get("numero") or "") or [p.get("numero")])[0], "cliente": p.get("cliente"),
                            "titulo": p.get("titulo"), "situacao": SITUACAO_ASTREA.get(simples(p.get("situacao")), p.get("situacao")), "instancia": p.get("instancia")})
    return {"lista_atualizada_em": d.get("gerado_em"), "total_encontrado": len(achados), "processos": achados[:60], "parecidos": bool(achados) and melhor < 3}


PARECIDOS = "Não achei o nome exatamente como foi escrito. Estes são parecidos: confira se é a mesma pessoa."
SITUACAO_ASTREA = {"active": "Ativo", "archived": "Arquivado", "suspended": "Suspenso"}


def so_astrea(busca: str, ident: str) -> dict:
    """Infinitum desligado: a lista do Astrea está neste computador, então não precisa chamar o Claude para procurar."""
    a = candidatos_astrea(busca)
    if a is None:
        raise Falha("A lista do Astrea ainda não foi carregada. Carregue a lista, fazendo o login do Astrea uma vez, ou ligue o Infinitum em Configurações.", "astrea")
    cand = [{"processo": str(c["processo"] or ""), "cliente": c["cliente"], "situacao": c["situacao"], "encontrado_em": ["astrea"],
             "parte_contraria": "" if simples(c["titulo"]) == simples(c["cliente"]) else c["titulo"]} for c in a["processos"]]
    return {"id": ident, "acao": "localizar", "estado": "escolher" if cand else "nao-encontrado", "candidatos": cand, "motivo": "",
            "ressalva": " ".join(t for t in (PARECIDOS if a["parecidos"] else "",
                                             f"Achei {a['total_encontrado']} processos e mostro os 60 primeiros. Escreva o nome completo." if a["total_encontrado"] > 60 else "") if t)}


FONTES = (("Infinitum", "usar_infinitum"), ("Astrea", "usar_astrea"), ("Drive", "usar_drive"))


def aviso_da_busca(cfg: dict) -> str:
    """O painel do Infinitum só tem os processos acompanhados pelas publicações: um resultado curto não prova que a pessoa só tem aquele."""
    if not cfg["usar_infinitum"] or cfg["usar_astrea"] or cfg["usar_drive"]:
        return ""
    return ("Procurei só no Infinitum, que mostra apenas os processos acompanhados pelas publicações. A pessoa pode ter outros, principalmente antigos. "
            "Para procurar mais, ligue o Drive ou o Astrea em Configurações, em Onde achar o cliente.")


MAX_DE_UMA_VEZ = 5   # processos em um só pedido; a escolha maior vira vários, que andam juntos


def arquivado(situacao: str | None) -> bool:
    """Pelo status do cadastro. Arquivamento provisório não é fim do processo."""
    s = simples(situacao or "")
    return bool(re.search(r"arquivad|encerrad|extint|baixad", s)) and "provis" not in s


FIM_AO_VIVO = {"pronto": "Resposta pronta", "falhou": "Não terminou", "cancelado": "Cancelado", "escolher": "Achei os processos da pessoa. Escolha qual consultar na aba Consultar"}


class Fila:
    claude_volta = 0.0      # o uso do Claude acabou: até quando esperar

    def __init__(self, motores: Motores, tribunais: T.Tribunais | None = None):
        self.motores, self.tribunais = motores, tribunais
        if tribunais:
            tribunais.ao_mudar.append(self.retomar)
        self.eu = threading.local()   # em cada trabalhador: o navegador dele e o nome que aparece no Ao vivo
        self.trava = threading.RLock()
        nomes = [m.nome for m in motores.lista] + ["claude" if n == 1 else f"claude{n}" for n in range(1, LEITURAS + 1)]
        self.acordar = {n: threading.Event() for n in nomes}
        self.agora = {n: "" for n in nomes}   # id do pedido em andamento
        self.parando = False
        self.visto, self.acordou = time.time(), 0.0   # a última batida do relógio da fila, e quando o computador voltou da suspensão
        self.uso, self.avisos = Uso(), None
        self.lidos: dict[str, tuple] = {}    # processo -> (quando, tipo, dias, pasta do pedido, consulta): quem pedir logo depois aproveita
        self.claude_pausa = PAUSA_CLAUDE[0]
        self.sem_registro: dict[str, tuple] = {}   # processo -> (quando o tribunal disse que não tem, a Falha)
        self.pedidos: dict[str, dict] = {}
        for p in sorted(K.PEDIDOS.iterdir()):
            e = K.ler_json(p / "estado.json") if p.is_dir() and not p.name.startswith(".") else None
            if isinstance(e, dict) and e.get("id") == p.name:
                self.pedidos[p.name] = e

    @property
    def motor(self):
        return getattr(self.eu, "motor", None) or self.motores.lista[0]

    @property
    def quem(self) -> str:
        return getattr(self.eu, "quem", "claude")

    # -------------------------------------------------------------- estado
    def pasta(self, ident: str) -> Path:
        return K.PEDIDOS / ident

    def _gravar(self, e: dict) -> None:
        e["mudou"] = agora()
        self.pedidos[e["id"]] = e
        K.gravar_json(self.pasta(e["id"]) / "estado.json", e)
        if e.get("lote"):
            self._gravar_lote(e["lote"])

    def mudar(self, ident: str, **campos) -> dict:
        with self.trava:
            e = {**self.pedidos[ident], **campos}
            self._gravar(e)
        for ev in self.acordar.values():
            ev.set()
        return e

    def lista(self, limite: int = 80) -> list[dict]:
        with self.trava:
            return sorted((e for e in self.pedidos.values() if not e.get("lote")), key=lambda e: e["criado"], reverse=True)[:limite]   # o lote aparece num cartão só

    # -------------------------------------------------------------- lote: uma ordem com muitos processos, um pedido para cada
    def _resumo_lote(self, lote: str) -> dict:
        filhos = sorted((e for e in self.pedidos.values() if e.get("lote") == lote), key=lambda e: e["id"])
        conta = lambda *etapas: sum(e["etapa"] in etapas for e in filhos)  # noqa: E731
        return {"formato": "ono-lote/1", "id": lote, "criado": filhos[0]["criado"], "origem": filhos[0]["origem"], "pergunta": filhos[0]["pergunta"], "quando": filhos[0].get("quando", ""),
                "total": len(filhos), "prontos": conta("pronto"), "falharam": conta("falhou"), "cancelados": conta("cancelado"), "terminado": conta("pronto", "falhou", "cancelado") == len(filhos),
                "pedidos": [{"id": e["id"], "processo": e["processos"][0], "etapa": e["etapa"], "motivo": e.get("motivo", ""), "andamento": e.get("andamento", "")} for e in filhos]}

    def _gravar_lote(self, lote: str) -> None:
        """Quem mandou o lote acompanha por pedidos\\<id do lote>\\lote.json; a resposta de cada processo fica na pasta do pedido dele."""
        self.pasta(lote).mkdir(parents=True, exist_ok=True)
        K.gravar_json(self.pasta(lote) / "lote.json", self._resumo_lote(lote))

    def lotes(self, limite: int = 10) -> list[dict]:
        with self.trava:
            ids = sorted({e["lote"]: e["criado"] for e in self.pedidos.values() if e.get("lote")}.items(), key=lambda x: x[1], reverse=True)[:limite]
            return [self._resumo_lote(i) for i, _ in ids]

    def _criar_lote(self, ident: str, ns: list[str], comum: dict) -> dict:
        with self.trava:
            ident = ident or f"{dt.datetime.now():%Y%m%d-%H%M%S}-{uuid.uuid4().hex[:4]}"
            if not RX_ID.fullmatch(f"{ident}-001") or self.pasta(ident).exists() or any(self.pasta(f"{ident}-{i:03d}").exists() for i in range(1, len(ns) + 1)):
                raise ValueError("Já existe um pedido com esse nome.")
            novos = [{**comum, "id": f"{ident}-{i:03d}", "lote": ident, "criado": agora(), "busca": n, "processos": [n], "digitado": "", "etapa": DO_NAVEGADOR,
                      "buscas_restantes": BUSCAS_EXTRAS, "tentativas": 0, "andamento": ""} for i, n in enumerate(ns, 1)]
            self.pedidos.update({e["id"]: e for e in novos})   # todos de uma vez: o lote.json nunca mostra um total pela metade
            for e in novos:
                self.pasta(e["id"]).mkdir(parents=True)
                e["mudou"] = e["criado"]
                K.gravar_json(self.pasta(e["id"]) / "estado.json", e)
            self._gravar_lote(ident)
        for ev in self.acordar.values():
            ev.set()
        return {"id": ident, "lote": True, "total": len(ns)}

    def lote_todo(self, lote: str, repetir: bool) -> None:
        with self.trava:
            alvos = [e["id"] for e in self.pedidos.values() if e.get("lote") == lote and (e["etapa"] == "falhou" if repetir else e["etapa"] in ATIVOS)]
        if not alvos:
            raise ValueError("Não há mais nada a fazer nesse lote.")
        for i in alvos:
            try:
                (self.repetir if repetir else self.cancelar)(i)
            except ValueError:   # terminou nesse meio tempo
                pass

    def _segura(self, e: dict, cfg: dict) -> str:
        """Por que este pedido de lote não começa agora. Vazio: pode começar."""
        if not e.get("lote") or e["etapa"] != DO_NAVEGADOR:
            return ""
        sites = T.do_processo(e["processos"][0])
        if e.get("quando") == "noite" and not e.get("comecou"):   # o que já começou vai até o fim
            noite = noite_de(dt.datetime.now(), cfg["noite_inicio"], cfg["noite_fim"])
            if not noite:
                return f"Começa à noite, a partir das {cfg['noite_inicio']}h"
            if self.uso.noites.get(noite, 0) >= cfg["lote_por_noite"]:
                return f"Fica para a próxima noite: esta já chegou a {cfg['lote_por_noite']} processos"
        if self.uso.mes(self._onde_conta(e["processos"][0])) >= cfg["limite_tribunal"] * PARTE_DO_LOTE:
            return "Parado para não passar do limite de consultas do tribunal. Continua quando houver folga"
        if "pdpj" in grupos_de(e["processos"]) and K.BLOQUEIO.exists():
            return "Esperando você resolver a senha do PJe em Acessos"
        a = self.avisos.agora(sites) if self.avisos else None
        return f"O {a['nome']} avisou manutenção até {a['fim'][8:10]}/{a['fim'][5:7]} às {a['fim'][11:16]}" if a else ""

    # -------------------------------------------------------------- quantas consultas em cada tribunal
    @staticmethod
    def _onde_conta(numero: str) -> str:
        return {"jusbr": "JUSBR", "esaj": "ESAJ"}.get(sistema(numero)) or (T.do_processo(numero) or ["OUTROS"])[-1]

    def _contar(self, numero: str, onde: str = "") -> None:
        """Antes de cada ida ao tribunal. No limite, só passa quem está na tela, que decide sabendo do risco."""
        onde, limite = onde or self._onde_conta(numero), C.ler()["limite_tribunal"]
        if getattr(self.eu, "origem", "") not in ("", "pessoa") and self.uso.mes(onde) >= limite:
            raise Falha(f"O ONO já fez {limite} consultas neste tribunal em 30 dias e parou, para o tribunal não bloquear o seu acesso. Peça este processo pela tela do ONO se for urgente.", "")
        self.uso.somar(onde)

    def ver_uso(self) -> dict:
        u = self.uso.ver(C.ler()["limite_tribunal"])
        nomes = {"ESAJ": "e-SAJ", "OUTROS": "Outros"}
        return {**u, "lista": [{**x, "nome": nomes.get(x["id"]) or (T.sites().get(x["id"]) or {}).get("nome", x["id"])} for x in u["lista"]]}

    def tribunais_usados(self) -> list[str]:
        """Do mais usado ao menos usado, pelos pedidos que existem neste computador."""
        c: dict[str, int] = {}
        with self.trava:
            for e in self.pedidos.values():
                for n in e["processos"]:
                    for s in T.do_processo(n):
                        c[s] = c.get(s, 0) + 1
        return sorted(c, key=lambda s: -c[s])

    # -------------------------------------------------------------- o mesmo processo, pedido de novo logo depois
    def _aproveitar(self, e: dict, n: str, pasta: Path) -> dict | None:
        quando, tipo, dias, de, c = self.lidos.get(n) or (0, "", 0, None, None)
        if not c or e["origem"] == "pessoa" or e.get("sem_reuso") or time.time() - quando > C.ler()["reuso_min"] * 60 or not (tipo == e["tipo"] or (e["tipo"] == "movimentacoes" and c.get("movimentos"))):
            return None
        if any(p and not Path(p).is_file() for p in (c.get("pdf"), (c.get("autos_2_grau") or {}).get("pdf"))):   # o PDF foi apagado: baixa de novo
            return None
        if tipo != "autos" and dias < e["dias"]:
            return None
        try:
            for sub in ("autos", "decisoes"):
                if de != pasta and (de / sub / n).is_dir():
                    shutil.copytree(de / sub / n, pasta / sub / n, dirs_exist_ok=True)
        except OSError:
            return None
        return {**c, "avisos": [*(c.get("avisos") or []), f"Consulta aproveitada: o ONO leu este processo às {dt.datetime.fromtimestamp(quando):%H:%M} e não voltou ao tribunal."]}

    def ocupada(self) -> bool:
        cfg = C.ler()
        with self.trava:
            return self.motores.rodando() or any(e["etapa"] in ATIVOS and not e.get("espera") and not (e.get("lote") and e.get("quando") != "noite" and self._segura(e, cfg)) for e in self.pedidos.values())

    # -------------------------------------------------------------- entrada de pedidos
    def criar(self, busca: str, pergunta: str, origem: str = "pessoa", ident: str = "", tipo: str = "autos", dias: int = 120, pdf: str = "", so_baixar: bool = False, lote: bool = False, quando: str = "") -> dict:
        ns = K.numeros(str(busca or ""))   # antes do corte: doze números já passam de 300 letras
        busca, pergunta = str(busca or "").strip()[:300], str(pergunta or "").strip()[:4000]
        if pdf:
            return self._criar_do_pdf(busca, pergunta, pdf)
        if len(busca) < 3:
            raise ValueError("Escreva o nome do cliente ou o número do processo.")
        if not pergunta:
            raise ValueError("Escreva o que você quer saber.")
        if not ns and re.fullmatch(r"[\d.\-/ ]{15,}", busca):
            raise ValueError("Esse número de processo está incompleto. Ele tem 20 dígitos.")
        for n in ns:
            self._conferir_numero(n)
        partes = self._partes(ns) if origem == "pessoa" and len(ns) > MAX_DE_UMA_VEZ and not lote and not quando else []   # quem está na tela quer ver cada resposta
        if len(ns) > MAX_LOTE:
            raise ValueError(f"São {len(ns)} processos. Mande até {MAX_LOTE} por vez.")
        if ns and (len(ns) > MAX_DE_UMA_VEZ or lote or quando) and not partes:   # nenhum processo fica de fora: cada um vira um pedido
            return self._criar_lote(ident, ns, {"origem": origem, "pergunta": pergunta, "tipo": tipo, "dias": dias, "so_baixar": so_baixar, "quando": quando})
        if (lote or quando) and not ns:
            raise ValueError("O lote precisa dos números dos processos.")
        cfg = C.ler()
        # a pessoa digitou um número: primeiro mostra todos os processos do cliente, e ela escolhe. Ordem de outra skill já vem com o processo certo.
        listar = origem == "pessoa" and len(ns) == 1 and any(cfg[k] for _, k in FONTES)
        with self.trava:
            ident = ident or f"{dt.datetime.now():%Y%m%d-%H%M%S}-{uuid.uuid4().hex[:4]}"
            if not RX_ID.fullmatch(ident) or self.pasta(ident).exists():
                raise ValueError("Já existe um pedido com esse nome.")
            self.pasta(ident).mkdir(parents=True)
            e = {"id": ident, "criado": agora(), "origem": origem, "busca": busca, "pergunta": pergunta, "processos": [] if listar else ns, "tipo": tipo, "dias": dias, "so_baixar": so_baixar,
                 "digitado": ns[0] if listar else "", "etapa": DO_NAVEGADOR if ns and not listar else "localizar", "buscas_restantes": BUSCAS_EXTRAS, "tentativas": 0, "andamento": ""}
            if partes:
                e.update(processos=partes[0], parte=[1, len(partes)])
            self._gravar(e)
            self._abrir_partes(e, partes)
        for ev in self.acordar.values():
            ev.set()
        return e

    # -------------------------------------------------------------- PDF que a pessoa baixou no site do tribunal
    def _criar_do_pdf(self, busca: str, pergunta: str, chave: str) -> dict:
        if not pergunta:
            raise ValueError("Escreva o que você quer saber.")
        ns = K.numeros(busca)
        if len(ns) > 1 or any(not K.cnj_valido(n) for n in ns):
            raise ValueError("Com PDF, escreva um número de processo só, e confira os dígitos.")
        g = recebidos.guardar(chave, ns, Path(C.ler()["pasta_processos"]))
        with self.trava:
            ident = f"{dt.datetime.now():%Y%m%d-%H%M%S}-{uuid.uuid4().hex[:4]}"
            self.pasta(ident).mkdir(parents=True)
            e = {"id": ident, "criado": agora(), "origem": "pessoa", "busca": busca or g["numero"], "pergunta": pergunta, "processos": [g["numero"]], "tipo": "autos", "dias": 120,
                 "digitado": "", "etapa": DO_NAVEGADOR, "buscas_restantes": 0, "tentativas": 0, "andamento": "", "pdf_enviado": g}
            self._gravar(e)
        for ev in self.acordar.values():
            ev.set()
        return e

    def usar_pdf(self, ident: str, chave: str) -> None:
        """O tribunal não deixou o ONO entrar: o pedido continua com o PDF que a pessoa baixou."""
        with self.trava:
            e = self.pedidos.get(ident)
            if not e or not e["processos"] or not (e["etapa"] == "falhou" or e.get("espera")):
                raise ValueError("Esse pedido não está esperando um PDF.")
            g = recebidos.guardar(chave, e["processos"], Path(C.ler()["pasta_processos"]))
            self.mudar(ident, etapa=DO_NAVEGADOR, processos=[g["numero"]], pdf_enviado=g, espera=None, volta=None, tentativas=0, motivo="", acao="", andamento="", dispensado=False,
                       buscas_restantes=0)

    def _ler_pdf(self, ident: str, g: dict) -> None:
        """No lugar do tribunal: converte o PDF enviado e segue para a resposta."""
        pasta, pdf, n = self.pasta(ident), Path(g["pdf"]), g["numero"]
        if not pdf.is_file():
            raise Falha("O PDF enviado não está mais na pasta dos processos. Envie de novo.", "repetir")

        def falar(t):
            self.mudar(ident, andamento=t)
            self.motor.vivo.dizer(self.motor.nome, t, "converter")
        falar("Lendo o PDF que você enviou")
        saida = pasta / "autos" / n
        shutil.rmtree(saida, ignore_errors=True)
        r = self._converter(pdf, saida, falar)
        avisos = ["Os autos vieram de um PDF baixado pela pessoa, não de uma consulta do ONO. O que entrou no processo depois do download não aparece, e outro grau pode ter ficado de fora."]
        if not g["conferido"]:
            avisos.append("O PDF não tem texto com o número do processo: o ONO não pôde conferir se ele é deste processo.")
        K.gravar_json(pasta / "resultado.json", {"formato": "ono-resultado/1", "id": ident, "processos": [n], "gerado_em": agora(), "consultas": [
            {"processo": n, "tipo": "autos", "consultado_em": agora(), "situacao": "ok", "origem": "pdf-enviado", "avisos": avisos, **r, "pasta": f"autos/{n}", "pdf": str(pdf)}]})
        self._seguir(ident, etapa="responder")

    @staticmethod
    def _conferir_numero(n: str) -> None:
        if not K.cnj_valido(n):
            raise ValueError(f"O número {n} tem um dígito errado. Confira e digite de novo.")
        if not sistema(n):
            raise ValueError(f"O número {n} não é de um processo que o ONO saiba procurar.")

    @staticmethod
    def _partes(ns: list[str]) -> list[list[str]]:
        """Até cinco por pedido. Os do mesmo tribunal ficam juntos, para aproveitar a entrada e deixar os outros navegadores para os outros tribunais."""
        ordem = list(dict.fromkeys((T.do_processo(n) or [""])[-1] for n in ns))
        ns = sorted(ns, key=lambda n: ordem.index((T.do_processo(n) or [""])[-1]))
        return [ns[i:i + MAX_DE_UMA_VEZ] for i in range(0, len(ns), MAX_DE_UMA_VEZ)]

    def _irmao(self, e: dict, **campos) -> dict:
        """Outro pedido com a mesma pergunta, para uma parte dos processos."""
        with self.trava:
            novo = f"{dt.datetime.now():%Y%m%d-%H%M%S}-{uuid.uuid4().hex[:4]}"
            self.pasta(novo).mkdir(parents=True)
            n = {**{k: e[k] for k in ("origem", "busca", "pergunta", "tipo", "dias", "candidatos", "so_baixar", "ressalva_busca") if k in e}, "id": novo, "criado": agora(), "digitado": "", "etapa": DO_NAVEGADOR,
                 "buscas_restantes": BUSCAS_EXTRAS, "tentativas": 0, "andamento": "", **campos}
            self._gravar(n)
        for ev in self.acordar.values():
            ev.set()
        return n

    def _abrir_partes(self, e: dict, partes: list[list[str]]) -> None:
        for i, ns in enumerate(partes[1:], 2):
            self._irmao(e, processos=ns, parte=[i, len(partes)])

    def escolher(self, ident: str, numero) -> None:
        """Um número, uma lista de números marcados na tela, ou "todos": os que não estão arquivados."""
        with self.trava:
            e = self.pedidos.get(ident)
            if not e or e["etapa"] != "escolher":
                raise ValueError("Essa escolha não vale mais.")
            cand = {c["processo"]: c for c in e.get("candidatos") or []}
            if numero == "todos":
                ns = [n for n, c in cand.items() if K.cnj_valido(n) and sistema(n) and not arquivado(c.get("situacao"))]
                if not ns or len({simples(c.get("cliente") or "") for c in cand.values()}) > 1:
                    raise ValueError("Há nomes diferentes nesta busca. Marque os processos certos.")
            else:
                ns = list(dict.fromkeys(map(str, numero if isinstance(numero, list) else [numero])))
                if not ns:
                    raise ValueError("Marque pelo menos um processo.")
                if any(n not in cand for n in ns):
                    raise ValueError("Essa escolha não vale mais.")
                for n in ns:
                    self._conferir_numero(n)
            partes = self._partes(ns)
            e = self.mudar(ident, processos=partes[0], etapa=DO_NAVEGADOR, tentativas=0, parte=[1, len(partes)] if len(partes) > 1 else None)
            self._abrir_partes(e, partes)

    def outros(self, ident: str) -> str:
        """Da resposta de um processo para os outros do mesmo cliente: abre a escolha de novo, com a mesma pergunta."""
        with self.trava:
            e = self.pedidos.get(ident) or {}
            feitos = set(e.get("processos") or [])
            dono = {simples(c.get("cliente")) for c in e.get("candidatos") or [] if c["processo"] in feitos} - {""}
            resta = [c for c in e.get("candidatos") or [] if c["processo"] not in feitos and simples(c.get("cliente")) in dono]
            if e.get("etapa") != "pronto" or not resta:
                raise ValueError("Não há outro processo deste cliente na lista.")
            return self._irmao(e, processos=[], candidatos=resta, etapa="escolher")["id"]

    def cancelar(self, ident: str) -> None:
        with self.trava:
            e = self.pedidos.get(ident)
            if not e or e["etapa"] not in (*ATIVOS, "escolher"):
                raise ValueError("Esse pedido já terminou.")
            self.mudar(ident, etapa="cancelado", motivo="Cancelado por você.", acao="", espera=None)
            for m in self.motores.lista:
                if self.agora[m.nome] == ident:
                    m.parar()

    def repetir(self, ident: str, voltas: int = 0) -> None:
        with self.trava:
            e = self.pedidos.get(ident)
            if e and e["etapa"] == "escolher" and e.get("falta_astrea"):   # a lista do Astrea chegou depois: procura de novo, agora nos dois
                self.mudar(ident, etapa="localizar", tentativas=0, candidatos=[], ressalva_busca="", andamento="")
                return
            if not e or e["etapa"] not in ("falhou", "cancelado"):
                raise ValueError("Esse pedido não está parado.")
            for n in e["processos"]:   # a pessoa mandou procurar outra vez
                self.sem_registro.pop(n, None)
                self.lidos.pop(n, None)
            volta = e.get("parou_em") if e.get("parou_em") in ATIVOS else ""
            self.mudar(ident, etapa=volta or (DO_NAVEGADOR if e["processos"] else "localizar"), volta=None, voltas=voltas, tentativas=0, motivo="", acao="", andamento="", dispensado=False, espera=None, assim_mesmo=False, quando="", sem_reuso=True,
                       buscas_restantes=BUSCAS_EXTRAS)

    def aprofundar(self, ident: str) -> None:
        """A resposta saiu dos andamentos, e a pessoa quer também o que está nos documentos: baixa os autos e responde de novo."""
        with self.trava:
            e = self.pedidos.get(ident)
            if not e or e["etapa"] != "pronto" or e["tipo"] == "autos" or not e["processos"]:
                raise ValueError("Esse pedido já leu o processo inteiro ou ainda não terminou.")
            self.mudar(ident, etapa=DO_NAVEGADOR, tipo="autos", tentativas=0, andamento="", sem_reuso=True, buscas_restantes=BUSCAS_EXTRAS)

    # -------------------------------------------------------------- tribunal em manutenção
    def _esperar(self, ident: str, sites: list[str]) -> None:
        """Sem nenhum site na lista, o que falta é a internet deste computador."""
        frase = self.tribunais.frase(sites) if sites else "Este computador está sem internet, ou a rede está bloqueando os tribunais"
        self._seguir(ident, etapa=DO_NAVEGADOR, espera={"sites": sites, "desde": agora(), "texto": frase})
        with self.trava:
            if self.pedidos[ident].get("espera"):
                self.mudar(ident, andamento=f"Esperando o tribunal voltar: {frase}" if sites else "Esperando a internet voltar neste computador")
        K.anotar(f"pedido {ident} em espera: {frase}")

    def retomar(self) -> None:
        """Chamado depois de cada conferência dos tribunais: quem esperava por um que voltou entra na fila, na ordem em que foi pedido."""
        if self.tribunais.sem_internet:
            return
        with self.trava:
            for e in list(self.pedidos.values()):
                if e.get("espera") and e["etapa"] == DO_NAVEGADOR and all(self.tribunais.livre(T.do_processo(n)) for n in e["processos"]):
                    K.anotar(f"pedido {e['id']}: {'o tribunal' if e['espera'].get('sites') else 'a internet'} voltou")
                    self.mudar(e["id"], espera=None, andamento="")

    def assim_mesmo(self, ident: str) -> None:
        """A pessoa quer tentar já, mesmo com o tribunal parecendo fora do ar."""
        with self.trava:
            e = self.pedidos.get(ident)
            if not e or not e.get("espera"):
                raise ValueError("Esse pedido não está esperando tribunal.")
            self.mudar(ident, espera=None, assim_mesmo=True, andamento="", tentativas=0)

    def _separar_para_depois(self, ident: str, presos: dict[str, list[str]]) -> str:
        """Pedido com vários processos: os de tribunal parado viram outro pedido, que espera. Devolve o aviso para a resposta."""
        e = self.pedidos[ident]
        sites = list(dict.fromkeys(s for v in presos.values() for s in v))
        with self.trava:
            novo = f"{dt.datetime.now():%Y%m%d-%H%M%S}-{uuid.uuid4().hex[:4]}"
            self.pasta(novo).mkdir(parents=True)
            self._gravar({**{k: e[k] for k in ("origem", "busca", "pergunta", "tipo", "dias", "candidatos", "so_baixar") if k in e}, "id": novo, "criado": agora(), "processos": list(presos),
                          "digitado": "", "etapa": DO_NAVEGADOR, "buscas_restantes": BUSCAS_EXTRAS, "tentativas": 0, "andamento": "",
                          "espera": {"sites": sites, "desde": agora(), "texto": self.tribunais.frase(sites)}})
            self.mudar(novo, andamento=f"Esperando o tribunal voltar: {self.tribunais.frase(sites)}")
        return f"Ficou para depois, em outro pedido: {', '.join(presos)} ({self.tribunais.frase(sites)}). O ONO busca quando o tribunal voltar."

    def corrigir_linha(self, ident: str, processo: str, situacao: str) -> None:
        with self.trava:
            e = self.pedidos.get(ident)
            r = json.loads(json.dumps((e or {}).get("resposta") or {}))
            linha.corrigir(r.get("linhas") or [], processo, situacao)
            K.gravar_json(self.pasta(ident) / "resposta.json", r)
            self.mudar(ident, resposta=r)

    def dispensar(self, ident: str) -> None:
        """Tira o aviso de "Precisa de você". O pedido continua no histórico."""
        with self.trava:
            if ident in self.pedidos and self.pedidos[ident]["etapa"] == "falhou":
                self.mudar(ident, dispensado=True, volta=None)

    # -------------------------------------------------------------- insistir: o que não veio volta sozinho mais tarde
    def _proxima_volta(self, e: dict, motivo: str, acao: str) -> dict | None:
        """Só para quem pediu na tela e só para falha que o tempo resolve. A Liz e os outros programas já receberam a falha e seguiram."""
        feitas = e.get("voltas") or 0
        if e["origem"] != "pessoa" or e.get("lote") or e.get("pdf_enviado") or acao != "repetir" or feitas >= len(VOLTAS) or RX_NAO_INSISTIR.search(K.RX_CNJ.sub("", motivo)):
            return None
        return {"em": (dt.datetime.now() + dt.timedelta(seconds=VOLTAS[feitas])).isoformat(timespec="seconds"), "vez": feitas + 1, "de": len(VOLTAS)}

    def voltar(self) -> int:
        """O relógio da fila chama: quem está na hora de tentar outra vez entra na fila."""
        n, t = 0, dt.datetime.now()
        with self.trava:
            for e in list(self.pedidos.values()):
                v = e.get("volta")
                if not v or e["etapa"] != "falhou" or dt.datetime.fromisoformat(v["em"]) > t:
                    continue
                if (t - dt.datetime.fromisoformat(v["em"])).total_seconds() > VOLTA_VALE or K.BLOQUEIO.exists() and "pdpj" in grupos_de(e["processos"]):
                    self.mudar(e["id"], volta=None)
                    continue
                K.anotar(f"pedido {e['id']}: tentando de novo sozinho ({v['vez']} de {v['de']})")
                self.repetir(e["id"], v["vez"])
                n += 1
        return n

    def parar_de_tentar(self, ident: str) -> None:
        with self.trava:
            if not (self.pedidos.get(ident) or {}).get("volta"):
                raise ValueError("Esse pedido não está marcado para tentar de novo.")
            self.mudar(ident, volta=None)

    def ler_ordens(self) -> None:
        """Ordens deixadas por outras skills (a Liz, por exemplo) em ordens\\entrada."""
        for f in sorted(K.ENTRADA.glob("*.json"), key=lambda p: p.stat().st_mtime):
            o, destino, erro = K.ler_json(f), K.FEITAS, ""
            if not (K.FEITAS / f.name).exists() and (f.stem in self.pedidos or any(e.get("lote") == f.stem for e in list(self.pedidos.values()))):
                os.replace(f, K.FEITAS / f.name)   # o programa caiu entre criar o pedido e guardar a ordem: ela já foi aceita
                continue
            try:
                if not isinstance(o, dict) or o.get("formato") != "ono-ordem/1":
                    raise ValueError("formato desconhecido")
                if o.get("id") != f.stem or not RX_ID.fullmatch(f.stem):
                    raise ValueError("o id precisa ser igual ao nome do arquivo")
                tipo = o.get("tipo") or "autos"
                if tipo not in claude.TIPOS:
                    raise ValueError("tipo de pesquisa que o ONO não faz por ordem")
                busca = " ".join(map(str, o.get("processos") or [])) or o.get("busca")
                if o.get("origem") == "liz" and len(K.numeros(str(busca or ""))) != 1:   # sem número, alguém teria de escolher na tela, e a Liz ficaria esperando
                    raise ValueError("a Liz pede um processo por vez, pelo número")
                quando = o.get("quando") or ""
                if quando not in ("", "noite"):
                    raise ValueError("em 'quando', o ONO só conhece 'noite'")
                if o.get("origem") == "liz" and (quando or o.get("lote") or o.get("so_baixar")):
                    raise ValueError("a Liz pede um processo por vez, para responder na hora")
                dias = o.get("dias")
                self.criar(busca, o.get("pergunta") or "Qual é a situação atual do processo?", str(o.get("origem") or "skill")[:30], f.stem,
                           tipo, dias if isinstance(dias, int) and 1 <= dias <= 3650 else 120, so_baixar=o.get("so_baixar") is True, lote=o.get("lote") is True, quando=quando)
            except ValueError as e:
                destino, erro = K.FALHAS, str(e)
                K.anotar(f"ordem {f.name} recusada: {erro}")
            except (TypeError, KeyError, AttributeError) as e:   # uma ordem torta não pode calar as outras
                destino, erro = K.FALHAS, "a ordem veio num formato que o ONO não entende"
                K.anotar(f"ordem {f.name} recusada: {type(e).__name__}")
            os.replace(f, destino / f.name)
            if erro:
                K.gravar_json(destino / f"{f.stem}.motivo.json", {"id": f.stem, "motivo": erro})

    # -------------------------------------------------------------- trabalhadores
    def ligar(self) -> None:
        for m in self.motores.lista:
            threading.Thread(target=self._trabalhar, args=(m.nome, (DO_NAVEGADOR,), m), daemon=True).start()
        for quem in [q for q in self.acordar if q.startswith("claude")]:
            threading.Thread(target=self._trabalhar, args=(quem, DO_CLAUDE), daemon=True).start()
        threading.Thread(target=self._receber, daemon=True).start()
        threading.Thread(target=self._vigiar, daemon=True).start()

    def _vigiar(self) -> None:
        """O relógio da fila: percebe quando o computador dormiu e, uma vez por dia, faz a limpeza."""
        limpou = 0.0
        while not self.parando:
            try:
                self.pulso()
                self.voltar()
                if time.time() - limpou > 24 * 3600:
                    limpou = time.time()
                    self._limpar()
            except Exception as x:   # noqa: BLE001 - a vigia não pode parar
                K.anotar(f"vigia: {type(x).__name__}: {x}")
            time.sleep(2)

    def pulso(self) -> None:
        with self.trava:
            t, antes = time.time(), self.visto
            self.visto = t
            if t - antes <= SUSPENSO:
                return
            self.acordou = t
        K.anotar(f"o computador ficou parado por {(t - antes) / 60:.0f} min; retomando")
        self.motores.vivo.fato("tribunais", "O computador ficou suspenso. O ONO está retomando o que parou")
        if self.tribunais:
            self.tribunais.tudo()

    def _parou_na_suspensao(self, ident: str, comecou: float, x: Exception) -> bool:
        """O pedido estava no meio quando o computador dormiu: a falha é da suspensão, e ele merece outra chance. Senha recusada nunca entra aqui."""
        self.pulso()
        e = self.pedidos[ident]
        return (comecou < self.acordou and e.get("acordou") != self.acordou and not getattr(x, "nao_tem", False) and getattr(x, "acao", "claude") in ("repetir", "claude")
                and not K.BLOQUEIO.exists() and not re.search(r"senha|captcha|bloque", str(x), re.I))

    def ao_abrir(self) -> int:
        """A pessoa abriu o ONO, com o programa fechado ou já trabalhando sem janela: tudo o que está parado anda agora."""
        self.claude_volta = 0.0
        with self.trava:
            parados = [e for e in self.pedidos.values() if e["etapa"] in ATIVOS]
        if self.tribunais and any(e.get("espera") for e in parados):
            self.tribunais.tudo()   # não espera a próxima conferência para saber se o tribunal voltou
        for ev in self.acordar.values():
            ev.set()
        n = len(parados)
        if n:
            self.motores.vivo.fato("navegador", f"O ONO foi aberto e segue com {n} pedido{'' if n == 1 else 's'} que {'estava' if n == 1 else 'estavam'} na fila")
        return n

    def retomar_da_senha(self, tribunal: str = "") -> int:
        """A pessoa guardou a senha ou o autenticador, ou liberou o login: o que parou por causa disso volta sozinho.

        Não aumenta o risco de bloqueio: quem decide se uma senha pode ir continua sendo motor/senhas.py, que não repete a recusada."""
        import senhas
        import tribunais_eproc as te
        do_eproc, n = tribunal in te.TRIBUNAIS, 0
        with self.trava:
            for e in sorted(self.pedidos.values(), key=lambda e: e["criado"]):
                if (e["etapa"] != "falhou" or e.get("dispensado") or not (e.get("acao") == "acessos" or (e.get("acao") in ("config", "repetir") and re.search(r"senha|autenticador", e.get("motivo") or "", re.I)))
                        or (dt.datetime.now() - dt.datetime.fromisoformat(e["mudou"])).total_seconds() > SENHA_VALE):
                    continue
                g = grupos_de(e["processos"])
                if do_eproc and f"eproc:{tribunal}" not in g:
                    continue
                if not do_eproc and any(senhas.ler(x[6:]).get("duvida") for x in g if x.startswith("eproc:")):   # o site não disse por que recusou: só quem mexeu nesse tribunal manda tentar
                    continue
                if "pdpj" in g and K.BLOQUEIO.exists():
                    continue
                self.repetir(e["id"])
                n += 1
        if n:
            K.anotar(f"senha guardada: {n} pedido(s) de volta à fila")
        return n

    def _receber(self) -> None:
        while not self.parando:
            try:
                self.ler_ordens()
            except Exception as e:   # noqa: BLE001 - quem recebe as ordens da Liz não pode parar
                K.anotar(f"ordens: {type(e).__name__}: {e}")
            time.sleep(2)

    def _proximo(self, etapas, quem: str = "", motor=None) -> dict | None:
        """O próximo pedido que este trabalhador pode pegar agora: quem está na tela, a Liz, os outros programas e, por fim, os lotes."""
        cfg, dia = C.ler(), 7 <= dt.datetime.now().hour < 22
        vez = lambda e: (3 if e.get("lote") else {"pessoa": 0, "liz": 1}.get(e["origem"], 2), e["criado"])  # noqa: E731
        with self.trava:
            fila = [e for e in self.pedidos.values() if e["etapa"] in etapas and not e.get("espera") and e.get("id") not in self.agora.values()]
            if motor is None:
                lendo = [i for q, i in self.agora.items() if q.startswith("claude") and i]
                if quem and len(lendo) >= cfg["leituras"]:
                    return None
                if time.time() < self.claude_volta:   # o uso do Claude acabou: só a Liz tenta, porque ela não pode esperar; se der certo, todos voltam
                    fila = [e for e in fila if e["origem"] == "liz"]
                elif dia and len(lendo) >= max(1, cfg["leituras"] - 1):   # de dia, uma leitura fica livre para a Liz e a tela
                    fila = [e for e in fila if not e.get("lote")]
            for e in sorted(fila, key=vez):
                if motor is not None:
                    porque = self._segura(e, cfg)
                    if porque:
                        if e.get("andamento") != porque:
                            self._gravar({**e, "andamento": porque})
                        continue
                if motor is None or self.motores.reservar(motor.n, {f"pdf:{e['id']}"} if e.get("pdf_enviado") else grupos_de(e["processos"]), lote=bool(e.get("lote")), de_dia=dia,
                                                             cliente=not e.get("lote") and e["origem"] in ("pessoa", "liz")):
                    if quem:
                        self.agora[quem] = e["id"]
                    if motor is not None and e.get("quando") == "noite" and not e.get("comecou"):
                        self.uso.somar_noite(noite_de(dt.datetime.now(), cfg["noite_inicio"], cfg["noite_fim"]))
                    return e
            return None

    def _trabalhar(self, quem: str, etapas, motor=None) -> None:
        """Um erro fora do lugar (disco cheio, antivírus segurando o arquivo) não pode aposentar o trabalhador: ele anota e continua."""
        while not self.parando:
            try:
                self._turno(quem, etapas, motor)
            except Exception as x:   # noqa: BLE001
                K.anotar(f"{quem}: {type(x).__name__}: {x}; continuando")
                self.agora[quem] = ""
                if motor:
                    self.motores.soltar(motor.n)
                time.sleep(2)

    def _turno(self, quem: str, etapas, motor=None) -> None:
        self.eu.quem, self.eu.motor = quem, motor
        ordem = (int(re.sub(r"\D", "", quem) or 1) - 1) * .15   # com pouca fila trabalha o primeiro, que já tem a sessão aberta
        while not self.parando:
            time.sleep(ordem)
            e = self._proximo(etapas, quem, motor)
            if not e:
                self.acordar[quem].wait(2)
                self.acordar[quem].clear()
                continue
            ident, etapa, comecou = e["id"], e["etapa"], time.time()
            self.motor.vivo.assunto[quem], self.eu.origem = e["busca"], e["origem"]
            try:
                if e["tentativas"] >= 3:   # o programa caiu três vezes neste ponto: não insistir
                    raise Falha("Tentei três vezes e o programa parou no mesmo ponto.")
                self.mudar(ident, tentativas=e["tentativas"] + 1, comecou=agora(), andamento="")
                {"localizar": self._localizar, "baixar": self._baixar, "responder": self._responder}[etapa](ident)
                if not motor:
                    self.claude_volta, self.claude_pausa = 0.0, PAUSA_CLAUDE[0]
            except Cancelado:
                if self.pedidos[ident]["etapa"] != "cancelado":
                    self.mudar(ident, etapa="cancelado", motivo="Cancelado por você.", parou_em=etapa)
            except Espera as x:
                self._esperar(ident, x.sites)
            except Sozinho:
                with self.motores.trava:
                    self.motores.pje_junto = False
                K.anotar("o PJe falhou com mais de um navegador junto: daqui em diante, um por vez no PJe")
                self.motor.vivo.fato(quem, "O PJe não aceitou dois navegadores juntos. Vou refazer esta consulta com um só", True)
                self._seguir(ident, etapa=DO_NAVEGADOR, refeito=True)
            except claude.LimiteClaude as x:
                desde = e.get("limite_desde") or agora()
                with self.trava:
                    if time.time() >= self.claude_volta:
                        self.claude_volta, self.claude_pausa = time.time() + self.claude_pausa, min(self.claude_pausa * 2, PAUSA_CLAUDE[1])
                if e["origem"] == "liz" or (dt.datetime.now() - dt.datetime.fromisoformat(desde)).total_seconds() > DESISTIR_CLAUDE:   # a Liz precisa saber na hora
                    self._falhar(ident, etapa, str(x), "claude")
                else:
                    self._seguir(ident, etapa=etapa, limite_desde=desde)
                    if self.pedidos[ident]["etapa"] == etapa:
                        self.mudar(ident, andamento=f"O Claude chegou ao limite de uso da conta. O ONO tenta de novo às {dt.datetime.fromtimestamp(self.claude_volta):%H:%M}")
            except (Falha, claude.FalhaClaude) as x:
                if self._parou_na_suspensao(ident, comecou, x):
                    self._seguir(ident, etapa=etapa, acordou=self.acordou)
                    continue
                if etapa == DO_NAVEGADOR and re.search(r"\b429\b|limitou", K.RX_CNJ.sub("", str(x))):
                    self.motores.pedir_calma(grupos_de(e["processos"]))
                self._falhar(ident, etapa, str(x), getattr(x, "acao", "claude"))
            except Exception as x:   # noqa: BLE001 - um pedido com problema não derruba a fila
                K.anotar(f"pedido {ident} ({etapa}): {type(x).__name__}: {x}")
                self._falhar(ident, etapa, f"Erro inesperado: {type(x).__name__}. O registro está em ono.log.", "")
            finally:
                self.agora[quem] = ""
                if motor:
                    self.motores.soltar(motor.n)
                for ev in self.acordar.values():   # a vaga ou o login que ficou livre pode servir a outro
                    ev.set()
                self.motor.vivo.acabou(quem)
                fim = self.pedidos[ident]
                if fim["etapa"] in FIM_AO_VIVO:
                    self.motor.vivo.fato(quem, FIM_AO_VIVO[fim["etapa"]] + (f": {fim['motivo']}" if fim["etapa"] == "falhou" else ""), fim["etapa"] == "falhou")

    def _falhar(self, ident: str, etapa: str, motivo: str, acao: str) -> None:
        if self.pedidos[ident]["etapa"] == "cancelado":
            return
        K.gravar_json(self.pasta(ident) / "resposta.json", {"formato": "ono-resposta/1", "id": ident, "acao": "responder", "estado": "nao-consegui",
                                                            "resposta": "", "fontes": [], "motivo": motivo, "ressalva": "", "consultadoEm": agora()})
        self.mudar(ident, etapa="falhou", motivo=motivo, acao=acao, parou_em=etapa, andamento="", volta=self._proxima_volta(self.pedidos[ident], motivo, acao) if etapa == DO_NAVEGADOR else None)

    def _seguir(self, ident: str, **campos) -> None:
        """Passa para a próxima etapa, se a pessoa não cancelou no meio."""
        with self.trava:
            if self.pedidos[ident]["etapa"] != "cancelado":
                self.mudar(ident, tentativas=0, andamento="", **campos)

    # -------------------------------------------------------------- etapa: localizar
    def _localizar(self, ident: str) -> None:
        e, cfg, pasta = self.pedidos[ident], C.ler(), self.pasta(ident)
        if not any(cfg[k] for _, k in FONTES):
            raise Falha("Para procurar pelo nome, ligue o Infinitum, o Astrea ou o Drive em Configurações. Ou digite o número do processo.", "config")
        digitado = e.get("digitado") or ""
        sem_lista = cfg["usar_astrea"] and (cfg["usar_infinitum"] or cfg["usar_drive"]) and candidatos_astrea("") is None   # a lista nunca foi carregada: procura no resto e avisa
        if sem_lista:
            cfg = {**cfg, "usar_astrea": False}
        self.mudar(ident, falta_astrea=sem_lista)
        ordem = {"formato": "ono-pedido/1", "id": ident, "etapa": "localizar", "origem": e["origem"],
                 "busca": procura.so_o_nome(e["busca"]), "variacoes": procura.variacoes(e["busca"]), "numero": digitado, "pergunta": e["pergunta"], "insistir": False,
                 "usar_infinitum": cfg["usar_infinitum"], "usar_astrea": cfg["usar_astrea"], "usar_drive": cfg["usar_drive"]}
        K.gravar_json(pasta / "pedido.json", ordem)
        arq = pasta / "candidatos_astrea.json"
        arq.unlink(missing_ok=True)
        if cfg["usar_astrea"]:
            K.gravar_json(arq, candidatos_astrea(e["busca"]))
        onde = " e no ".join(n for n, k in FONTES if cfg[k])
        self.mudar(ident, andamento=f"Procurando os processos da pessoa no {onde}")
        self.motor.vivo.dizer(self.quem, f"Procurando os processos da pessoa no {onde}", "pensar")
        fontes = [n.lower() for n, k in FONTES if cfg[k]]
        conectores = [n for n in fontes if n in claude.CONECTORES]
        r = claude.conferir_localizar(claude.chamar(pasta, conectores) if conectores else so_astrea(e["busca"], ident), ident, fontes)
        if conectores and (r["faltou"] or not r["candidatos"] and not digitado) and self.pedidos[ident]["etapa"] != "cancelado":
            r = self._procurar_de_novo(ident, pasta, ordem, conectores, fontes, r)
        if not r["candidatos"] and not digitado:   # nada nos cadastros: o que o próprio ONO já leu desta pessoa
            r["candidatos"] = self.ja_consultados(e["busca"])
            if r["candidatos"]:
                r.update(estado="escolher", ressalva=f"Não achei no {onde}. Estes são processos que o ONO já consultou antes para um nome igual ou parecido: confira se é a mesma pessoa. {r['ressalva']}".strip())
        for c in r["candidatos"]:
            c["atende"], c["digitado"] = bool(sistema(c["processo"])), c["processo"] == digitado
        if sem_lista:
            r["ressalva"] = " ".join(t for t in (r["ressalva"], f"Procurei só no {onde}, porque a lista do Astrea ainda não foi carregada neste computador.") if t)
        K.gravar_json(pasta / "localizacao.json", r)
        if digitado:
            achou = any(c["digitado"] for c in r["candidatos"])
            if not r["candidatos"]:   # o número veio da pessoa: dá para consultar mesmo sem cadastro, dizendo que faltou a lista
                self._seguir(ident, etapa=DO_NAVEGADOR, processos=[digitado], candidatos=[],
                             ressalva_busca=f"Não achei esse número no {onde}, então não deu para listar os outros processos da pessoa. {r['motivo']} {r['ressalva'] if sem_lista else ''}".strip())
                return
            if achou and len(r["candidatos"]) == 1:   # é o único processo dela: não há o que escolher
                self._seguir(ident, etapa=DO_NAVEGADOR, processos=[digitado], candidatos=r["candidatos"], ressalva_busca=r["ressalva"])
                return
            if not achou:
                r["candidatos"].insert(0, {"processo": digitado, "cliente": "", "parte_contraria": "", "tribunal": "", "situacao": "", "encontrado_em": [],
                                           "atende": True, "digitado": True})
        if not sem_lista:
            r["ressalva"] = " ".join(t for t in (r["ressalva"], aviso_da_busca(cfg)) if t)
        if any(c["encontrado_em"] == ["drive"] for c in r["candidatos"]):
            r["ressalva"] = " ".join(t for t in (r["ressalva"], "O que aparece só no Drive veio de peça do escritório: confira se o processo é mesmo desta pessoa.") if t)
        if r["estado"] == "nao-consegui":
            raise Falha("Não consegui consultar os cadastros. " + r["motivo"], "config")
        if r["estado"] == "nao-encontrado":
            raise Falha("Não achei processo com esse nome. " + (" ".join(t for t in (r["motivo"], r["ressalva"]) if t) or "Confira a grafia ou digite o número do processo."), "")
        # nada é baixado antes de a pessoa escolher, mesmo quando só apareceu um processo
        self._seguir(ident, etapa="escolher", candidatos=r["candidatos"], ressalva_busca=r["ressalva"])

    def _procurar_de_novo(self, ident: str, pasta: Path, ordem: dict, conectores: list[str], fontes: list[str], antes: dict) -> dict:
        """Nada apareceu, ou um cadastro não respondeu: mais uma rodada, dizendo ao Claude o que falta. Uma só."""
        frase = "Ainda não achei tudo. Procurando com outras grafias do nome"
        self.mudar(ident, andamento=frase)
        self.motor.vivo.dizer(self.quem, frase, "pensar")
        K.gravar_json(pasta / "pedido.json", {**ordem, "insistir": True, "faltou_consultar": antes["faltou"], "ja_achados": [c["processo"] for c in antes["candidatos"]]})
        try:
            r = claude.conferir_localizar(claude.chamar(pasta, conectores), ident, fontes)
        except claude.FalhaClaude as x:   # a primeira resposta continua valendo
            K.anotar(f"pedido {ident}: a segunda busca não terminou: {str(x)[:120]}")
            return {**antes, "ressalva": f"{antes['ressalva']} Tentei procurar uma segunda vez e não terminou.".strip()}
        if not r["candidatos"] and (antes["candidatos"] or r["estado"] == "nao-consegui"):
            return antes
        vistos = {c["processo"] for c in r["candidatos"]}
        r["candidatos"] += [c for c in antes["candidatos"] if c["processo"] not in vistos]
        if len(r["candidatos"]) > 1:
            r["estado"] = "escolher"
        return r

    def ja_consultados(self, busca: str) -> list[dict]:
        achados: dict[str, tuple[int, dict]] = {}
        with self.trava:
            for e in self.pedidos.values():
                if e["etapa"] != "pronto":
                    continue
                for c in e.get("candidatos") or []:
                    g = procura.grau(busca, c.get("cliente") or "")
                    if g and c["processo"] in e["processos"]:
                        achados[c["processo"]] = g, {**c, "encontrado_em": ["histórico do ONO"]}
        melhor = max((g for g, _ in achados.values()), default=0)
        return [c for g, c in achados.values() if g == melhor][:60]

    # -------------------------------------------------------------- etapa: baixar
    def _baixar(self, ident: str) -> None:
        e = self.pedidos[ident]
        if e.get("pdf_enviado"):
            return self._ler_pdf(ident, e["pdf_enviado"])
        s = C.situacao()
        for _ in range(3):   # logo depois de ligar o computador, o cofre do Windows pode demorar a atender
            if s["cofre"]:
                break
            time.sleep(3)
            s = C.situacao()
        if not s["cofre"]:
            raise Falha("O cofre de senhas do Windows não respondeu. As senhas guardadas não foram perdidas.", "repetir")
        if not s["cpf"] or not s["senha"]:
            raise Falha("Falta guardar o CPF e a senha do PJe.", "config")
        if s["bloqueio"]:
            raise Falha(f"O login do PJe está suspenso ({s['bloqueio']}). Resolva a senha no site do PJe e guarde a nova em Acessos.", "acessos")
        pasta = self.pasta(ident)
        anterior = K.ler_json(pasta / "resultado.json") or {}
        consultas = anterior.get("consultas") or []
        falar = lambda t: self.mudar(ident, andamento=t)  # noqa: E731
        vigia = None if e.get("assim_mesmo") else self.tribunais
        presos: dict[str, list[str]] = {}
        voltam: dict[str, tuple[str, str]] = {}
        if vigia:   # tribunal em manutenção ou fora do ar não é procurado: espera voltar
            falar("Conferindo se o tribunal está no ar")
            caidos = vigia.conferir([s for n in e["processos"] for s in T.do_processo(n)])
            if vigia.sem_internet:
                raise Espera([])   # a internet volta e o pedido segue sozinho
            presos = {n: q for n in e["processos"] if (q := [s for s in T.do_processo(n) if s in caidos])}
            if presos and (len(presos) == len(e["processos"]) or consultas):
                raise Espera(caidos)
        for n in [n for n in e["processos"] if n not in presos]:
            try:
                c = None if anterior else self._aproveitar(e, n, pasta)   # pesquisa extra do Claude vai sempre ao tribunal
                if c:
                    consultas.append(c)
                    continue
                c = self._insistir(ident, n, e, pasta, falar)
                consultas.append(c)
                if c["situacao"] == "ok":
                    self.lidos[n] = (time.time(), e["tipo"], e["dias"], pasta, c)
                if self.tribunais and not c.get("reserva"):
                    for s in T.do_processo(n)[-1:]:
                        self.tribunais.abriu(s)
            except Falha as x:
                repetir = x.acao == "repetir" and not isinstance(x, BuscaEncerrada)
                caidos = vigia.conferir(T.do_processo(n), True) if vigia and repetir else []   # caiu no meio do trabalho?
                if vigia and repetir and vigia.sem_internet and not consultas:   # a internet caiu no meio do trabalho
                    raise Espera([]) from None
                if caidos and (len(e["processos"]) == 1 or anterior):
                    raise Espera(caidos) from None
                if caidos:
                    presos[n] = caidos
                    continue
                if self.tribunais and repetir:
                    if "recusou o acesso" in str(x) and T.do_processo(n):
                        self.tribunais.negou(T.do_processo(n)[-1])
                    falar("Conferindo a data, a hora e o DNS deste computador")
                    x = Falha(f"{str(x).rstrip('. ')}. {diagnostico.conferir(T.do_processo(n), self.tribunais)}", x.acao)
                # com vários processos, um que falha não derruba os outros, mas aparece como não consultado
                if len(e["processos"]) == 1 or x.acao == "acessos":
                    raise x from None
                consultas.append({"processo": n, "tipo": e["tipo"], "consultado_em": agora(), "situacao": "falhou", "motivo": str(x)})
                if not anterior:
                    voltam[n] = (str(x), x.acao)
            if self.pedidos[ident]["etapa"] == "cancelado":
                return
        if presos and not consultas:
            raise Espera(list(dict.fromkeys(s for v in presos.values() for s in v)))
        if presos:
            aviso = self._separar_para_depois(ident, presos)
            e = self.mudar(ident, processos=[n for n in e["processos"] if n not in presos], ressalva_busca=" ".join(t for t in (e.get("ressalva_busca"), aviso) if t))
        if all(c["situacao"] == "falhou" for c in consultas):
            raise Falha(f"Não consegui consultar nenhum dos {len(consultas)} processos.\n{juntar_motivos(consultas)}", "repetir")
        ditos, base = [], e
        for n, (motivo, acao) in voltam.items():   # os outros já respondem agora, e este continua sendo procurado num pedido só dele
            v = self._proxima_volta(base, motivo, acao)
            if v:
                self._irmao(base, processos=[n], etapa="falhou", motivo=motivo, acao=acao, parou_em=DO_NAVEGADOR, volta=v)
                ditos.append(f"O processo {n} não veio agora. O ONO vai tentar de novo sozinho, em outro pedido.")
        if ditos:
            e = self.mudar(ident, ressalva_busca=" ".join(t for t in (e.get("ressalva_busca"), *ditos) if t))
        K.gravar_json(pasta / "resultado.json", {"formato": "ono-resultado/1", "id": ident, "processos": e["processos"],
                                                 "gerado_em": agora(), "consultas": consultas})
        if e.get("so_baixar"):
            return self._entregar(ident)
        self._seguir(ident, etapa="responder", leu=agora())   # a tela já mostra os andamentos enquanto o Claude lê

    def _insistir(self, ident: str, n: str, e: dict, pasta: Path, falar) -> dict:
        """Tenta até mais duas vezes, sozinho, quando o tribunal falhou, e depois procura no jus.br. Login que não entrou não é repetido: poderia bloquear a conta."""
        def atrapalhou(motivo: str) -> bool:   # o login não abriu e havia outro navegador no PJe: sozinho, uma vez, pode dar certo
            return (not e.get("refeito") and self.motor.n in self.motores.companhia and sistema(n) in ("trt", "tjpe", "jusbr") and not K.BLOQUEIO.exists()
                    and "recusou o acesso" not in motivo and bool(re.search(r"login|entrei|429|limitou", motivo, re.I)))
        try:
            r = self.pesquisar(n, e["tipo"], e["dias"], pasta, falar)
            if [g for g in r.get("graus_nao_lidos") or [] if g != "TST"] and atrapalhou("não entrei"):
                raise Sozinho()
            return r
        except Falha as x:
            falha = x
        for vezes in TENTA_NA_HORA:
            if falha.acao == "repetir" and not isinstance(falha, BuscaEncerrada) and atrapalhou(str(falha)):
                raise Sozinho() from None
            if isinstance(falha, BuscaEncerrada) or falha.acao != "repetir" or re.search(r"login|entrei|entrar|entrou|senha|autenticador|código|sem acesso|recusou|fora do ar|429|limitou|tempo máximo", str(falha), re.I):
                break
            K.anotar(f"  nova tentativa: {K.RX_CNJ.sub('(processo)', str(falha))[:200]}")
            falar("O tribunal não respondeu direito. Vou tentar de novo")
            fim = time.time() + NOVA_TENTATIVA * vezes
            while time.time() < fim:
                if self.pedidos[ident]["etapa"] == "cancelado":
                    raise Cancelado()
                time.sleep(.2)
            try:
                return self.pesquisar(n, e["tipo"], e["dias"], pasta, falar)
            except Falha as x:
                falha = x
        return self._pela_reserva(n, e["tipo"], pasta, falar, falha)

    def _pela_reserva(self, n: str, tipo: str, pasta: Path, falar, falha: Falha) -> dict:
        """O PJe do tribunal não entregou, e não foi por login nem por recusa: o jus.br mostra o que tem, com o aviso de que o tribunal não foi lido."""
        t = K.RX_CNJ.sub("", str(falha))
        if falha.acao != "repetir" or falha.nao_tem or sistema(n) not in ("trt", "tjpe") or K.BLOQUEIO.exists() or RX_NAO_INSISTIR.search(t) or "fora do ar" in t:
            raise falha
        falar("O tribunal não entregou. Procurando no jus.br, o portal nacional")
        try:
            r = self._no_jusbr(n, tipo, pasta, falar)
        except Falha as y:
            if K.BLOQUEIO.exists():
                raise
            raise type(falha)(f"{str(falha).rstrip('. ')}. Também procurei no jus.br e não veio.", falha.acao) from None
        nome = "TJPE" if sistema(n) == "tjpe" else f"TRT-{int(K.RX_CNJ.fullmatch(n)[5])}"
        r["avisos"].insert(0, f"O {nome} não entregou o processo desta vez, depois de mais de uma tentativa. O que aparece aqui veio do jus.br.")
        r.update(situacao="parcial", reserva=True, graus_nao_lidos=[*(r.get("graus_nao_lidos") or []), f"o PJe do {nome}"])
        return r

    def pesquisar(self, numero: str, tipo: str, dias: int, pasta: Path, falar) -> dict:
        """Uma pesquisa no tribunal, já conferida. O número não diz em que sistema o processo está: se um não tem, o ONO procura no outro."""
        quando, antes = self.sem_registro.get(numero) or (0, None)
        if time.time() - quando < NAO_ACHEI_VALE:
            raise type(antes)(f"{antes} (Procurei às {dt.datetime.fromtimestamp(quando):%H:%M}. Para procurar de novo agora, use Tentar de novo.)", antes.acao)
        try:
            try:
                return self._pesquisar(numero, tipo, dias, pasta, falar)
            except Falha as x:
                if not (x.nao_tem or sistema(numero) == "eproc"):   # nos outros sistemas, falha de conexão se resolve tentando de novo lá mesmo
                    raise
                return self._outra_porta(numero, tipo, pasta, falar, x)
        except Falha as x:
            if x.nao_tem:
                self.sem_registro[numero] = (time.time(), x)
            raise

    def _outra_porta(self, numero: str, tipo: str, pasta: Path, falar, antes: Falha) -> dict:
        """O tribunal não tem o processo, ou o eproc não abriu. Procura na consulta pública do e-SAJ e no jus.br, a porta nacional."""
        portas = [p for p in (("jusbr", "esaj") if tipo == "autos" else ("esaj", "jusbr")) if p == "jusbr" or self._tem_esaj(numero)]
        portas = [p for p in portas if p != sistema(numero) and not (p == "jusbr" and K.BLOQUEIO.exists())]   # o jus.br usa a senha do PJe: com ela travada, ninguém tenta
        falhas = []
        for k, p in enumerate(portas):
            falar(f"{'Não está' if antes.nao_tem else 'Não abriu'} no sistema do tribunal. Procurando no {'e-SAJ' if p == 'esaj' else 'jus.br'}")
            try:
                r = getattr(self, f"_no_{p}")(numero, tipo, pasta, falar, exige_docs=k + 1 < len(portas))
            except Falha as y:
                falhas.append(y)
                continue
            if not antes.nao_tem:
                motivo = re.sub(r"^Não consegui consultar o processo [\d.-]+\. ", "", str(antes)).rstrip(". ")[:200]
                r["avisos"].insert(0, f"O eproc não abriu desta vez ({motivo}). Se o processo já passou para ele, o que aparece aqui pode estar parado no tempo.")
                r.update(situacao="parcial", graus_nao_lidos=[*(r.get("graus_nao_lidos") or []), "o eproc"])
            return r
        if not antes.nao_tem:
            raise antes
        base = re.sub(r"\s*(?:O \w+ ainda tem processos|Ele pode estar no sistema antigo|Baixe o PDF).*", "", str(antes)).rstrip(". ")
        onde = [re.sub(r"^Não consegui consultar o processo [\d.-]+ ", "Não consegui consultar ", str(y)).rstrip(". ") for y in falhas]
        todas = all(y.nao_tem for y in falhas) and len(falhas) == len(portas) and not K.BLOQUEIO.exists()
        raise type(antes)(". ".join([base, *(("Também " + o[:1].lower() + o[1:]) if y.nao_tem else o for o, y in zip(onde, falhas))]) + ". Baixe o PDF no site do tribunal e use Enviar PDF do processo.",
                          "nao-achei" if todas else "repetir", nao_tem=todas)

    @staticmethod
    def _tem_esaj(numero: str) -> bool:
        import consulta_esaj
        return bool(consulta_esaj.tribunal_do_numero(numero))

    def _rodar_porta(self, script: str, numero: str, opcoes: list, prazo: int, falar) -> dict:
        inicio = time.time() - 1
        self._contar(numero, {"consulta_esaj.py": "ESAJ", "consulta_jusbr.py": "JUSBR"}[script])
        _, fim = self.motor.rodar(script, [numero, *opcoes], prazo, falar)
        arq = K.MOTOR / "Movimentacoes" / f"_ultima_consulta{self._sufixo()}.json"
        return ((K.ler_json(arq) or {}).get(numero) if arq.exists() and arq.stat().st_mtime >= inicio else None) or {"erro": self._ultima(fim)}

    def _no_esaj(self, numero: str, tipo: str, pasta: Path, falar, exige_docs: bool = False) -> dict:
        """A consulta pública do e-SAJ, sem login: movimentações e as decisões que o site mostra a qualquer pessoa."""
        import consulta_esaj
        nome, baixar = consulta_esaj.tribunal_do_numero(numero)[0], tipo in ("decisoes", "autos")
        d = self._rodar_porta("consulta_esaj.py", numero, ["--baixar-decisoes"] if baixar else [], 40, falar)
        if d.get("nao_achei"):
            raise Falha(d["avisos"][0][:1].upper() + d["avisos"][0][1:], "nao-achei")
        if not d.get("linhas"):
            motivo = self._limpo(d.get("erro")) or "; ".join(d.get("avisos") or []) or "o site não mostrou o processo"
            raise Falha(f"Não consegui consultar o processo {numero} no e-SAJ do {nome}: {motivo}.", "repetir" if not re.search(r"captcha|senha do processo", motivo) else "pdf")
        r = {"processo": numero, "tipo": tipo, "consultado_em": agora(), "situacao": "parcial" if d.get("graus_nao_lidos") else "ok", "onde": d["onde"], "so_publico": baixar,
             "capas": d.get("capas") or [], "avisos": d.get("avisos") or [], "movimentos": self._enxugar(d["linhas"])}
        if d.get("graus_nao_lidos"):
            r["graus_nao_lidos"] = d["graus_nao_lidos"]
        if baixar:
            r["decisoes"] = self._decisoes(numero, d["linhas"], pasta)
        return r

    def _no_jusbr(self, numero: str, tipo: str, pasta: Path, falar, exige_docs: bool = False) -> dict:
        """O portal nacional do CNJ, com a mesma entrada do PJe. É uma cópia dos tribunais: a resposta sempre diz até que dia ela vai."""
        modo = {"autos": ["--autos"], "decisoes": ["--baixar-decisoes"]}.get(tipo, [])
        d = self._rodar_porta("consulta_jusbr.py", numero, modo, 90 if modo else 20, falar)
        self._sem_bloqueio()
        if d.get("nao_achei"):
            raise Falha("Não encontrado no jus.br, o portal nacional. Processo com sigilo também não aparece lá", "nao-achei")
        if not d.get("linhas"):
            motivo = self._limpo(d.get("erro")) or "; ".join(d.get("avisos") or []) or "o portal não mostrou nada"
            raise Falha(f"Não consegui consultar o processo {numero} no jus.br: {motivo}.", "repetir")
        if exige_docs and d.get("pedidos") and not d.get("vieram"):   # há outra porta que pode entregar os documentos
            raise Falha(f"Não consegui consultar o processo {numero} no jus.br: ele não entregou os documentos.", "repetir")
        r = {"processo": numero, "tipo": tipo, "consultado_em": agora(), "situacao": "ok", "onde": "jus.br", "mais_nova": d.get("mais_nova") or "", "capas": d.get("capas") or [],
             "avisos": d.get("avisos") or [], "movimentos": self._enxugar(d["linhas"])}
        if d.get("pedidos") and d.get("vieram", 0) < d["pedidos"]:
            r.update(situacao="parcial", documentos_que_nao_vieram=d["pedidos"] - d.get("vieram", 0))
        if tipo == "decisoes":
            r["decisoes"] = self._decisoes(numero, d["linhas"], pasta)
        if tipo == "autos" and d.get("pdf"):
            falar("Convertendo o processo para Markdown")
            self.motor.vivo.dizer(self.motor.nome, "Convertendo o processo para Markdown", "converter")
            saida, pdf = pasta / "autos" / numero, Path(d["pdf"])
            shutil.rmtree(saida, ignore_errors=True)
            self._adiantar(numero, r["movimentos"], pasta)
            r.update(self._converter(pdf, saida, falar))
            r.update(baixado_em=agora(), pasta=f"autos/{numero}", pdf=str(pdf))
        return r

    def _pesquisar(self, numero: str, tipo: str, dias: int, pasta: Path, falar) -> dict:
        """No sistema principal do tribunal. Resultado velho, vazio ou de outro processo vira Falha."""
        sis, cfg = sistema(numero), C.ler()
        base = {"processo": numero, "tipo": tipo, "consultado_em": agora()}
        if sis in ("esaj", "jusbr"):
            if sis == "esaj" and tipo == "autos" and not K.BLOQUEIO.exists():   # só o jus.br traz petições e provas; a consulta pública é a reserva
                try:
                    return self._no_jusbr(numero, tipo, pasta, falar, exige_docs=True)
                except Falha:
                    pass
            return getattr(self, f"_no_{sis}")(numero, tipo, pasta, falar)
        if tipo == "autos" or sis == "tjpe":
            r = self._autos(numero, sis, Path(cfg["pasta_processos"]), pasta, falar, so_andamentos=tipo == "movimentacoes")
            return {**base, "tipo": "autos" if r.get("pasta") else tipo, **r}
        inicio = time.time() - 1
        self._contar(numero)
        if tipo == "audiencias" and sis == "trt":
            _, fim = self.motor.rodar("consulta_audiencias.py", [numero], 20, falar)
            arq = Path(cfg["pasta_processos"]) / f"_audiencias{self._sufixo()}.json"
        else:
            script = "consultar_movimentacoes.py" if sis == "trt" else "consulta_eproc.py"
            extra = ["--dias", str(dias)] if sis == "trt" else []
            _, fim = self.motor.rodar(script, [numero, *extra, *(["--baixar-decisoes"] if tipo == "decisoes" else [])], 40, falar)
            arq = K.MOTOR / "Movimentacoes" / f"_ultima_consulta{self._sufixo()}.json"
        d = (K.ler_json(arq) or {}).get(numero) if arq.exists() and arq.stat().st_mtime >= inicio else None
        self._sem_bloqueio()
        if isinstance(d, list) and d and all(isinstance(b, dict) and b.get("erro") for b in d):
            d = {"erro": str(d[0]["erro"])[:200]}
        if not d or (isinstance(d, dict) and (d.get("erro") or not d.get("linhas"))):
            motivo = (d or {}).get("erro") if isinstance(d, dict) else ""
            avisos = "; ".join((d or {}).get("avisos") or []) if isinstance(d, dict) else ""
            raise Falha(*motivo_e_acao(f"Não consegui consultar o processo {numero}. {self._limpo(motivo) or avisos or self._ultima(fim)}"))
        r = {**base, "situacao": "ok", "grau_coberto": "só 1º grau" if tipo == "audiencias" and sis == "trt" else ""}
        if tipo == "audiencias":
            if sis == "trt":
                if any(b.get("grau") for b in d if isinstance(b, dict)):
                    r["grau_coberto"] = "só 2º grau"
                return {**r, "audiencias": d}
            r["audiencias"] = (K.ler_json(Path(cfg["pasta_processos"]) / f"_audiencias{self._sufixo()}.json") or {}).get(numero) or []
        if tipo == "decisoes":
            r["decisoes"] = self._decisoes(numero, d["linhas"], pasta)
        if d.get("graus_nao_lidos"):
            r.update(situacao="parcial", graus_nao_lidos=d["graus_nao_lidos"])
        return {**r, "avisos": d.get("avisos") or [], "movimentos": self._enxugar(d["linhas"])}

    def _converter(self, pdf: Path, saida: Path, falar=lambda t: None) -> dict:
        """PDF para Markdown, com a duração no registro. Cancelar o pedido interrompe a conversão."""
        inicio, ident = time.time(), self.agora.get(self.quem) or ""
        marca, nota = self._marca(pdf), pdf.with_name(pdf.stem + "_convertido.json")
        antes = K.ler_json(nota) or {}
        if marca and antes.get("marca") == marca and (Path(antes.get("pasta") or "?") / "indice.md").is_file():   # o mesmo PDF já foi convertido noutro pedido
            try:
                shutil.copytree(antes["pasta"], saida, dirs_exist_ok=True, ignore=shutil.ignore_patterns("2-grau"))
                return antes["resumo"]
            except OSError:
                shutil.rmtree(saida, ignore_errors=True)
        try:
            r = markdown.converter(pdf, saida, falar, lambda: self.pedidos.get(ident, {}).get("etapa") == "cancelado")
        except markdown.Interrompida:
            raise Cancelado() from None
        K.anotar(f"  tempos: converter {r['folhas']} folhas {time.time() - inicio:.0f}s")
        if marca:
            K.gravar_json(nota, {"marca": marca, "pasta": str(saida), "resumo": r})
        return r

    @staticmethod
    def _marca(pdf: Path) -> str:
        """Diz se o PDF é o mesmo de antes. Só o que o ONO montou tem índice com a hora em que foi feito."""
        feito = (K.ler_json(pdf.with_name(pdf.stem + "_indice.json")) or {}).get("gerado_em")
        return f"{markdown.FORMATO}|{feito}|{pdf.stat().st_size}" if feito else ""

    def _adiantar(self, numero: str, movimentos: list, pasta: Path) -> None:
        """O download terminou: os andamentos já podem aparecer na tela, antes da conversão e da resposta."""
        if not movimentos:
            return
        arq = pasta / "adiantado.json"
        antes = [c for c in (K.ler_json(arq) or {}).get("consultas") or [] if c["processo"] != numero]
        K.gravar_json(arq, {"consultas": [*antes, {"processo": numero, "consultado_em": agora(), "situacao": "ok", "movimentos": movimentos}]})
        ident = self.agora.get(self.quem) or ""
        if ident in self.pedidos:
            self.mudar(ident, leu=agora())

    def _decisoes(self, numero: str, linhas: list, pasta: Path) -> list[dict]:
        feitas = []
        for i, l in enumerate([l for l in linhas if l.get("arquivo")], 1):
            pdf = Path(l["arquivo"])
            item = {"titulo": l.get("titulo"), "data": l.get("data"), "id": l.get("id_unico") or l.get("id")}
            if pdf.is_file():
                saida = pasta / "decisoes" / numero / f"{i:03d}"
                self._converter(pdf, saida)
                item["pasta"] = str(saida.relative_to(pasta))
            else:
                item["erro"] = "não baixada"
            feitas.append(item)
        return feitas

    @staticmethod
    def _enxugar(linhas: list) -> list[dict]:
        campos = ("data", "grau", "titulo", "categoria", "id_unico", "id", "documento", "anexo_de", "evento", "polo", "papel", "assinou")
        grau = {1: "1º grau", 2: "2º grau"}   # o download dos autos escreve só o número
        return [{k: grau.get(l[k], l[k]) if k == "grau" else l[k] for k in campos if l.get(k) not in (None, "")} for l in linhas][-1500:]

    def _sem_bloqueio(self) -> None:
        if K.BLOQUEIO.exists():
            raise Falha("O PJe recusou ou bloqueou a senha. O ONO parou de tentar para não piorar. "
                        "Resolva a senha no site do PJe e guarde a nova em Acessos.", "acessos")

    def _sufixo(self) -> str:
        """Cada navegador grava o resultado no seu arquivo: um nunca lê a resposta do outro."""
        return "" if self.motor.n == 1 else f"-{self.motor.n}"

    @staticmethod
    def _limpo(erro) -> str:
        return re.sub(r"^(RuntimeError|AcessoRecusado|ForaDoAr): ", "", str(erro or ""))

    @staticmethod
    def _ultima(saida: str) -> str:
        linhas = [l for l in saida.splitlines() if re.search(r"\w{3}", l) and "[login]" not in l and not re.match(r"  File|    |Traceback|=+ *logs|Call log|\s*- ", l)]
        t = re.sub(r"^\[[\d:]+\]\s*(\[[A-ZÁ-Ú0-9]+\]\s*)?", "", linhas[-1]).strip() if linhas else ""
        return re.sub(r"^\w*(?:Error|Recusado|ForaDoAr): ", "", t)[:600]

    def _motivo_tjpe(self, saida: str) -> str:
        m = re.findall(r"RESULTADO \S+: (.+)", saida)
        t = m[-1].strip() if m else self._ultima(saida)
        t = re.sub(r"^ERRO (ao pedir|ao baixar): ", lambda x: {"ao pedir": "O pedido do PDF não foi aceito: ", "ao baixar": "O PDF ficou pronto, mas o download não terminou: "}[x[1]], t)
        t = re.sub(r"TimeoutError: .*", "o site demorou demais.", t)
        return "O tribunal não terminou de montar o PDF a tempo. Tente de novo mais tarde." if t == "não ficou pronto a tempo" else t[:1].upper() + t[1:]

    def _autos(self, numero: str, sis: str, destino: Path, pasta: Path, falar, so_andamentos: bool = False) -> dict:
        pdf, arq_st = destino / f"{numero}.pdf", destino / "_status.json"
        st = (K.ler_json(arq_st) or {}).get(numero) or {}
        idade = time.time() - pdf.stat().st_mtime if pdf.exists() else 1e9
        r: dict = {}
        if sis == "tjpe":
            if idade > 3600:
                inicio = time.time() - 1
                self._contar(numero)
                codigo, fim = self.motor.rodar("baixar_tjpe.py", [str(destino), numero], 40, falar)
                self._sem_bloqueio()
                if codigo == 4:
                    motivo = re.sub(r"^.*ERRO na pesquisa: ", "", self._ultima(fim))
                    raise BuscaEncerrada(motivo, "repetir", nao_tem="não foi localizado" in motivo)
                if not pdf.exists() or pdf.stat().st_mtime < inicio:
                    raise Falha(f"Não consegui baixar o processo {numero} no TJPE. {self._motivo_tjpe(fim)}", "repetir")
            mov = K.ler_json(destino / f"{numero}_movimentos.json") or {}
            faltou = mov.get("graus_nao_lidos") or []
            r = {"situacao": "parcial" if faltou else "ok", "graus_nao_lidos": faltou, "avisos": [] if mov else ["TJPE: só o 1º grau"]}
            if mov.get("grau_do_pdf"):
                r["grau_dos_autos"] = mov["grau_do_pdf"]
        else:
            if not (st.get("situacao") == "OK" and idade <= 3600):   # baixado há menos de uma hora: usa o que tem
                inicio = agora()
                self._contar(numero)
                _, fim = self.motor.rodar("baixar_processo.py", [numero, "--forcar"], 240, falar)
                self._sem_bloqueio()
                st = (K.ler_json(arq_st) or {}).get(numero) or {}
                if st.get("situacao") not in ("OK", "PARCIAL") or str(st.get("fim") or "") < inicio or not pdf.exists():
                    raise Falha(*motivo_e_acao(f"Não consegui baixar o processo {numero}. {self._limpo(st.get('erro')) or self._ultima(fim)}"))
            faltou = [GRAUS.get(g, g) for g in st.get("sem_acesso") or []]
            r = {"situacao": "parcial" if st.get("falhas") or [g for g in faltou if g != "TST"] else "ok", "graus_nao_lidos": faltou,
                 "avisos": ["Parte dos documentos veio de um download anterior, porque o tribunal não abriu esse grau agora."] if st.get("mantidos_do_anterior") else []}
            if st.get("novos") is not None:
                r["documentos_novos_neste_download"] = st["novos"]
        mov = K.ler_json(destino / f"{numero}_movimentos.json")
        if isinstance(mov, dict):
            r["movimentos"], r["avisos"] = self._enxugar(mov.get("linhas") or []), r["avisos"] + (mov.get("avisos") or [])
        if r.get("movimentos"):
            if so_andamentos:   # TJPE: os andamentos vêm junto com o PDF, e a pergunta não precisa do que está dentro dele
                return {**r, "pdf": str(pdf), "baixado_em": dt.datetime.fromtimestamp(pdf.stat().st_mtime).isoformat(timespec="seconds")}
            self._adiantar(numero, r["movimentos"], pasta)

        def falar(t, antes=falar):   # daqui em diante não há navegador: a cena é a conversão
            antes(t)
            self.motor.vivo.dizer(self.motor.nome, t, "converter")
        falar("Convertendo o processo para Markdown")
        saida = pasta / "autos" / numero
        shutil.rmtree(saida, ignore_errors=True)
        r.update(self._converter(pdf, saida, falar))
        if isinstance(mov, dict) and mov.get("pdf_2g") and (destino / mov["pdf_2g"]).exists():   # o processo subiu: os autos do recurso ficam numa pasta à parte
            falar("Convertendo os autos do 2º grau")
            segundo = self._converter(destino / mov["pdf_2g"], saida / "2-grau", falar)
            r["autos_2_grau"] = {"pasta": f"autos/{numero}/2-grau", "pdf": str(destino / mov["pdf_2g"]), **{k: v for k, v in segundo.items() if isinstance(v, int)}}
        r.update(baixado_em=dt.datetime.fromtimestamp(pdf.stat().st_mtime).isoformat(timespec="seconds"), pasta=f"autos/{numero}", pdf=str(pdf))
        return r

    # -------------------------------------------------------------- etapa: responder
    def _responder(self, ident: str) -> None:
        e, pasta = self.pedidos[ident], self.pasta(ident)
        K.gravar_json(pasta / "pedido.json", {"formato": "ono-pedido/1", "id": ident, "etapa": "responder", "origem": e["origem"], "busca": e["busca"],
                                              "processos": e["processos"], "tipo": e["tipo"], "pergunta": e["pergunta"],
                                              "buscas_restantes": e["buscas_restantes"]})
        self.mudar(ident, andamento="O Claude está lendo o processo")
        self.motor.vivo.dizer(self.quem, "O Claude está lendo o processo e preparando a resposta", "pensar")
        r = claude.conferir_resposta(claude.chamar(pasta, []), ident, e["processos"], e["buscas_restantes"] > 0)
        if r["acao"] == "pesquisar":
            self._seguir(ident, etapa=DO_NAVEGADOR, tipo=r["tipo"], dias=r["dias"], buscas_restantes=e["buscas_restantes"] - 1)
            return
        self._fechar(ident, r)

    def _entregar(self, ident: str) -> None:
        """Ordem que pediu só o download: quem lê os autos é o programa que pediu, e o Claude do ONO não é chamado."""
        pasta, itens = self.pasta(ident), []
        for c in {c["processo"]: c for c in (K.ler_json(pasta / "resultado.json") or {}).get("consultas") or [] if c["situacao"] != "falhou"}.values():
            itens.append({"processo": c["processo"], "pdf": c.get("pdf") or "", "indice": str(pasta / c["pasta"] / "indice.md") if c.get("pasta") else "", "documentos": c.get("documentos") or 0,
                          "movimentos": len(c.get("movimentos") or [])})
        docs, movs = sum(i["documentos"] for i in itens), sum(i["movimentos"] for i in itens)
        texto = f"Baixei {docs} documento{'' if docs == 1 else 's'} e {movs} moviment{'ação' if movs == 1 else 'ações'}. O pedido era só para baixar, então o conteúdo não foi lido."
        falhas = [c for c in (K.ler_json(pasta / "resultado.json") or {}).get("consultas") or [] if c["situacao"] == "falhou"]
        self._fechar(ident, {"formato": "ono-resposta/1", "id": ident, "acao": "responder", "estado": "respondido", "resposta": texto, "fontes": [], "secoes": [], "linhas": [], "documentos_lidos": [],
                             "ressalva": f"Não consultados: {juntar_motivos(falhas)}" if falhas else "", "motivo": "", "revisar_advogado": False, "so_baixado": True, "arquivos": itens})

    def _fechar(self, ident: str, r: dict) -> None:
        e, pasta = self.pedidos[ident], self.pasta(ident)
        res = K.ler_json(pasta / "resultado.json") or {}
        consultas = res.get("consultas") or []
        r["consultadoEm"] = consultas[-1]["consultado_em"] if consultas else res.get("gerado_em")
        r["consultas"] = {c["processo"]: {"em": c["consultado_em"], "falhou": c.get("motivo", "") if c["situacao"] == "falhou" else ""} for c in consultas}
        faltou = list(dict.fromkeys(g for c in {c["processo"]: c for c in consultas}.values() for g in c.get("graus_nao_lidos") or []))
        if e.get("pdf_enviado"):
            r["ressalva"] = " ".join(t for t in (r.get("ressalva"), "Li o PDF que você enviou. O que entrou no processo depois do download, ou em outro grau, pode não estar nele.",
                                                 "" if e["pdf_enviado"]["conferido"] else "Não achei o número do processo dentro do PDF: confira se ele é o certo.") if t)
        if any(c.get("so_publico") for c in {c["processo"]: c for c in consultas}.values()):
            r["ressalva"] = " ".join(t for t in (r.get("ressalva"), "O processo está no e-SAJ. Li as movimentações e as decisões que a consulta pública mostra. "
                                                 "Petições, provas e laudos só com o PDF: baixe no e-SAJ e use Enviar PDF do processo.") if t)
        for c in {c["processo"]: c for c in consultas}.values():
            if c.get("onde") == "jus.br":
                ate = "/".join(reversed(c.get("mais_nova", "")[:10].split("-")))
                nao = c.get("documentos_que_nao_vieram")
                r["ressalva"] = " ".join(t for t in (r.get("ressalva"), f"Li pelo jus.br, o portal nacional, que pode estar atrasado em relação ao tribunal{f': o registro mais novo lá é de {ate}' if ate else ''}.",
                                                     f"{nao} documento{'s' if nao > 1 else ''} não {'vieram' if nao > 1 else 'veio'} por ele." if nao else "") if t)
        if faltou:   # quem garante o aviso é o programa, não o texto do Claude
            r["ressalva"] = " ".join(t for t in (r.get("ressalva"), f"Consulta incompleta: não consegui ler {', '.join(faltou)}.") if t)
        r["pdfs"] = list(dict.fromkeys(p for c in consultas for p in (c.get("pdf"), (c.get("autos_2_grau") or {}).get("pdf")) if p))
        K.gravar_json(pasta / "resposta.json", r)
        if r["estado"] == "nao-consegui":
            self._seguir(ident, etapa="falhou", motivo=r["motivo"] or "O Claude não conseguiu responder com o que foi baixado.", acao="repetir",
                         parou_em=DO_NAVEGADOR, resposta=r)
        else:
            self._seguir(ident, etapa="pronto", resposta=r, motivo="", acao="")

    # -------------------------------------------------------------- limpeza
    def _limpar(self) -> None:
        """Depois de 15 dias, apaga a cópia em Markdown dos pedidos terminados. A resposta e o PDF ficam."""
        limite = (dt.datetime.now() - dt.timedelta(days=15)).isoformat()
        for e in list(self.pedidos.values()):
            if e["etapa"] not in (*ATIVOS, "escolher") and e["mudou"] < limite:
                for sub in ("autos", "decisoes"):
                    shutil.rmtree(self.pasta(e["id"]) / sub, ignore_errors=True)
