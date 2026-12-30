"""As outras funções do robô (pauta, movimentações, audiências, eproc, novidades) e os testes de login."""
from __future__ import annotations

import datetime as dt
import re
import threading
import time
import uuid
from pathlib import Path

from . import caminhos as K
from . import configuracao as C
from . import diagnostico
from . import tribunais as T
from .motor_exec import Cancelado, Motores


def _nums(p: dict) -> list[str]:
    ns = K.numeros(str(p.get("processos") or ""))
    if not ns:
        raise ValueError("Informe pelo menos um número de processo completo.")
    for n in ns:
        if not K.cnj_valido(n):
            raise ValueError(f"O número {n} tem um dígito errado.")
    return ns[:100]


def _pauta(p):
    a = []
    if p.get("inicio") or p.get("fim"):
        try:
            i, f = dt.date.fromisoformat(p.get("inicio") or ""), dt.date.fromisoformat(p.get("fim") or "")
        except ValueError:
            raise ValueError("Preencha o início e o fim do período.") from None
        if f < i:
            raise ValueError("O fim do período vem antes do início.")
        a += ["--inicio", i.isoformat(), "--fim", f.isoformat()]
    return "robo_pauta.py", [*a, "--trts", ",".join(map(str, C.ler()["trts"])), *(["--todas-situacoes"] if p.get("todas") else [])], 180


def _movimentacoes(p):
    from .pedidos import sistema
    ns = _nums(p)
    trt, eproc = [n for n in ns if sistema(n) == "trt"], [n for n in ns if sistema(n) == "eproc"]
    if len(trt) + len(eproc) < len(ns):
        raise ValueError("Há número de tribunal que esta rotina não atende. Ela atende os TRTs e o eproc.")
    if trt and eproc:
        raise ValueError("Separe os processos dos TRTs e os do eproc em duas consultas.")
    b = ["--baixar-decisoes"] if p.get("baixar") else []
    return ("consultar_movimentacoes.py", [*trt, "--dias", "0", *b], 180) if trt else ("consulta_eproc.py", [*eproc, *b], 180)


def _audiencias(p):
    from .pedidos import sistema
    ns = _nums(p)
    if any(sistema(n) != "trt" for n in ns):
        raise ValueError("A consulta de audiências por processo atende só os TRTs.")
    return "consulta_audiencias.py", ns, 120


def _eproc(p):
    if not C.ler()["eproc"]:
        raise ValueError("Marque em Configurações quais tribunais do eproc o ONO deve usar.")
    return "consulta_eproc.py", ["--relacao", "todos"], 240


def _novidades(p):
    if not (C.ler()["eproc"] or C.ler()["pje2"]):
        raise ValueError("Marque em Configurações os tribunais do eproc, o TJPE ou o TRF5.")
    return "novidades.py", ["--baixar-decisoes"] if p.get("baixar") else [], 240


def _login_trt(p):
    n = int(p.get("trt") or 0)
    if n not in C.TRTS:
        raise ValueError("Escolha o TRT do teste.")
    return "robo_pauta.py", ["--testar-login", str(n)], 8


def _login_eproc(p):
    import tribunais_eproc as te
    if p.get("tribunal") not in te.TRIBUNAIS:
        raise ValueError("Escolha o tribunal do teste.")
    return "robo_eproc.py", ["--testar-login", p["tribunal"]], 8


ROTINAS = {   # nome: (título, monta, texto que confirma o sucesso ou None)
    "pauta": ("Pauta de audiências", _pauta, "=== Pronto"),
    "movimentacoes": ("Movimentações e decisões", _movimentacoes, "Planilha"),
    "audiencias": ("Audiências do processo", _audiencias, "Planilha"),
    "eproc": ("Todos os processos do eproc", _eproc, "Planilha"),
    "novidades": ("Novidades por cliente", _novidades, None),
    "astrea": ("Carregar a lista do Astrea", lambda p: ("astrea_login_e_lista.py", [], 15), "processos no Astrea"),
    "login_trt": ("Teste de login no TRT", _login_trt, "LOGIN OK"),
    "login_eproc": ("Teste de login no eproc", _login_eproc, "LOGIN OK"),
}


def grupos(nome: str, script: str, args: list, p: dict) -> set:
    """Com quem a rotina disputa o login. Uma rotina por vez."""
    from .pedidos import grupos_de
    if nome in ("movimentacoes", "audiencias"):
        return {"rotina", *grupos_de([a for a in args if K.RX_CNJ.fullmatch(a)])}
    return {"rotina", *{"pauta": {"pdpj"}, "login_trt": {"pdpj"}, "eproc": {"eproc:*"}, "novidades": {"eproc:*", "tjpe", "pdpj"},
                        "login_eproc": {f"eproc:{p.get('tribunal')}"}}.get(nome, set())}


def alvos(nome: str, args: list, p: dict | None = None) -> dict[str, list[str]]:
    """O que a rotina vai consultar e de quais sites cada parte depende. Vazio: a rotina não dá para dividir."""
    import tribunais_eproc as te
    if nome == "pauta":
        return {t: ["PDPJ", f"TRT{t}"] for t in args[args.index("--trts") + 1].split(",")}
    if nome in ("movimentacoes", "audiencias"):
        return {a: T.do_processo(a) for a in args if K.RX_CNJ.fullmatch(a)}
    if nome == "eproc":
        ts = args[args.index("--relacao") + 1]
        return {t: [i["id"] for i in te.instancias_do_tribunal(t)][:1] for t in (C.ler()["eproc"] if ts == "todos" else ts.split(","))}
    if nome == "login_trt":
        return {args[1]: ["PDPJ", f"TRT{args[1]}"]}
    if nome == "login_eproc":
        return {args[1]: [i["id"] for i in te.instancias_do_tribunal(args[1])][:1]}
    return {}


def so_com(nome: str, args: list, partes: list[str]) -> list:
    """Os mesmos argumentos, só com estas partes."""
    if nome in ("movimentacoes", "audiencias"):
        return [a for a in args if not K.RX_CNJ.fullmatch(a) or a in partes]
    marca = "--trts" if nome == "pauta" else "--relacao"
    i = args.index(marca) + 1
    return [*args[:i], ",".join(partes), *args[i + 1:]]


NAO_RETOMA = ("login_trt", "login_eproc", "astrea")   # teste de senha não se repete sozinho, e o Astrea pede a pessoa
QUEDAS = 3


class Rotinas:
    def __init__(self, motores: Motores, tribunais: T.Tribunais | None = None, uso=None):
        self.uso = uso
        self.tribunais = tribunais
        if tribunais:
            tribunais.ao_mudar.append(self.retomar)
        self.motores, self.motor, self.arq, self.trava = motores, motores.lista[0], K.BASE / "rotinas.json", threading.Lock()
        self.lista: list[dict] = K.ler_json(self.arq, []) or []
        for r in self.lista:
            if r["estado"] in ("fila", "rodando"):
                if r.get("guardado") and r["nome"] not in NAO_RETOMA and r.get("quedas", 0) < QUEDAS:
                    r.update(estado="fila", texto="Retomando: o programa foi fechado no meio", quedas=r.get("quedas", 0) + 1)
                else:
                    r.pop("guardado", None)
                    r.update(estado="falhou", texto="O programa foi fechado no meio.")
        self.atual, self.parando = "", False

    def _soltar(self, r: dict) -> None:
        g = r["guardado"]
        threading.Thread(target=self._rodar, args=(r, g["script"], g["args"], g["prazo"], g["marca"], grupos(r["nome"], g["script"], g["args"], {})), daemon=True).start()

    def ligar(self) -> None:
        """O que estava na fila ou rodando quando o programa fechou recomeça agora."""
        with self.trava:
            self._gravar()   # a conta das quedas precisa sobreviver a outra queda
        for r in [r for r in self.lista if r["estado"] == "fila"]:
            self._soltar(r)

    def rodando(self) -> bool:
        return any(r["estado"] == "rodando" for r in self.lista)

    def _gravar(self):
        self.lista = self.lista[:60]
        K.gravar_json(self.arq, self.lista)

    def ocupada(self) -> bool:
        return any(r["estado"] in ("fila", "rodando") for r in self.lista)

    def pedir(self, nome: str, p: dict) -> dict:
        if nome not in ROTINAS:
            raise ValueError("Rotina desconhecida.")
        titulo, montar, marca = ROTINAS[nome]
        s = C.situacao()
        if nome != "astrea":
            if not s["cpf"] or not s["senha"]:
                raise ValueError("Guarde primeiro o CPF e a senha em Acessos.")
            if s["bloqueio"] and nome != "login_eproc":
                raise ValueError("O login do PJe está suspenso. Resolva a senha e guarde a nova em Acessos.")
        script, args, prazo = montar(p)
        with self.trava:
            if any(r["nome"] == nome and r["estado"] in ("fila", "rodando") for r in self.lista):
                raise ValueError("Essa rotina já está na fila.")
            r = {"id": uuid.uuid4().hex[:10], "nome": nome, "titulo": titulo, "quando": dt.datetime.now().isoformat(timespec="seconds"),
                 "estado": "fila", "texto": "", "arquivos": [], "guardado": {"script": script, "args": args, "prazo": prazo, "marca": marca}}
            self.lista.insert(0, r)
            self._gravar()
        threading.Thread(target=self._rodar, args=(r, script, args, prazo, marca, grupos(nome, script, args, p)), daemon=True).start()
        return r

    # -------------------------------------------------------------- tribunal em manutenção
    def _para_depois(self, r: dict, script: str, args: list, prazo: int, marca, partes: list[str], sites: list[str]) -> str:
        """Guarda a parte que ficou sem tribunal. Ela roda sozinha quando ele voltar, mesmo que o ONO seja fechado e aberto no meio."""
        a = so_com(r["nome"], args, partes)
        if "--fora-do-ar" in a:
            i = a.index("--fora-do-ar")
            a = a[:i] + a[i + 2:]
        if r["nome"] == "pauta" and "--complemento" not in a:
            a.append("--complemento")
        frase = self.tribunais.frase(sites)
        with self.trava:
            novo = {"id": uuid.uuid4().hex[:10], "nome": r["nome"], "titulo": r["titulo"], "quando": r["quando"], "estado": "espera",
                    "texto": f"Esperando voltar: {frase}", "arquivos": [], "guardado": {"script": script, "args": a, "prazo": prazo, "marca": marca}}
            self.lista.insert(self.lista.index(r) + 1, novo)
            self._gravar()
        return f"Ficou para depois: {frase}. O ONO busca quando voltar."

    def retomar(self) -> None:
        for r in [r for r in self.lista if r["estado"] == "espera"]:
            g = r["guardado"]
            if any(self.tribunais.livre(s) for s in alvos(r["nome"], g["args"]).values()):
                r.update(estado="fila", texto="")
                self._soltar(r)

    def cancelar(self, ident: str) -> None:
        r = next((r for r in self.lista if r["id"] == ident), None)
        if r and r["estado"] == "rodando" and self.atual == ident:
            self.motor.parar()
        elif r and r["estado"] in ("fila", "espera"):
            r.update(estado="cancelada", texto="Cancelada por você.")
            self._gravar()
        else:
            raise ValueError("Essa rotina já terminou.")

    def _pastas(self) -> list[Path]:
        c = C.ler()
        return [Path(c["pasta_pautas"]), Path(c["pasta_processos"]), K.MOTOR / "Movimentacoes", K.MOTOR / "Novidades"]

    def _vaga(self, r, g: set):
        """Espera um navegador livre, sem prender o cancelamento."""
        self.motores.esperando.append(g)
        try:
            while r["estado"] == "fila" and not self.parando:
                for m in self.motores.lista:
                    if self.motores.reservar(m.n, g, True):
                        return m
                time.sleep(0.5)
        finally:
            self.motores.esperando.remove(g)
        return None

    def _rodar(self, r, script, args, prazo, marca, g):
        inicio, motor = [0.0], None

        def falar(t):
            if not inicio[0]:
                inicio[0] = time.time()
            comecou = r["estado"] != "rodando"
            r.update(estado="rodando", texto=t)
            self.atual = r["id"]
            if comecou:
                with self.trava:
                    self._gravar()
        depois = ""
        try:
            partes = alvos(r["nome"], args) if self.tribunais else {}
            if partes:   # tribunal em manutenção ou fora do ar fica de fora agora
                r["texto"] = "Conferindo quais tribunais estão no ar"
                caidos = self.tribunais.conferir([s for v in partes.values() for s in v])
                presas = [k for k, v in partes.items() if set(v) & set(caidos)]
                if presas and r["nome"].startswith("login"):
                    r.update(estado="falhou", texto=f"Não testei: {self.tribunais.frase(caidos)}.")
                    return
                if presas and r["estado"] == "fila":
                    depois = self._para_depois(r, script, args, prazo, marca, presas, caidos)
                    if len(presas) == len(partes):
                        with self.trava:
                            self.lista.remove(r)
                        r.update(estado="espera", texto=depois)
                        return
                    args = so_com(r["nome"], args, [k for k in partes if k not in presas])
                    if r["nome"] == "pauta":
                        args = [*args, "--fora-do-ar", ",".join(presas)]
            motor = self._vaga(r, g)
            if motor is None or r["estado"] == "cancelada":
                return
            self.motor = motor
            comeco = time.time() - 1
            motor.vivo.assunto[motor.nome] = r["titulo"]
            falar("Abrindo o navegador")
            if self.uso and r["nome"] in ("movimentacoes", "audiencias"):
                for n in [a for a in args if K.RX_CNJ.fullmatch(a)]:
                    self.uso.somar(T.do_processo(n)[-1])
            codigo, fim = motor.rodar(script, args, prazo, falar)
            ditas = [f for f in re.findall(r"Planilha:\s*(.+?\.xlsx)", fim) if Path(f).is_file()]
            novos = ditas or [str(f) for p in self._pastas() if p.exists() for f in p.glob("*.xlsx") if f.stat().st_mtime >= comeco and not f.name.startswith("~$")]
            bom = codigo == 0 and (marca in fim if marca else bool(novos) or "Nenhuma" in fim)
            atencao = re.findall(r"ATENÇÃO, conferir à mão: .*", fim)
            texto = atencao[-1] if atencao else ("Pronto." if bom else "")
            if not bom:
                from .pedidos import Fila
                texto = "O login do PJe foi suspenso." if K.BLOQUEIO.exists() else (Fila._ultima(fim) or "Não terminou.")
            elif r["nome"] in ("login_trt", "login_eproc"):
                texto = "Login funcionando."
            elif r["nome"] == "astrea":
                m = re.search(r"(\d+) processos no Astrea", fim)
                texto = f"{m[1]} processos carregados." if m else "Pronto."
            if r["nome"] == "pauta" and atencao and self.tribunais:   # algum caiu no meio: esse também fica para depois
                quais = [t for t in dict.fromkeys(re.findall(r"TRT-(\d+)", atencao[-1])) if t in partes]
                sites = self.tribunais.conferir([s for t in quais for s in partes[t]], True)
                presas = [t for t in quais if set(partes[t]) & set(sites)]
                if presas:
                    depois = f"{depois} {self._para_depois(r, script, args, prazo, marca, presas, sites)}".strip()
                    resto = [f"TRT-{t}" for t in quais if t not in presas]
                    texto = "ATENÇÃO, conferir à mão: " + ", ".join(resto) if resto else "Pronto."
            if depois:
                texto = depois if texto == "Pronto." else f"{texto} {depois}"
            if self.tribunais and r["nome"] == "pauta":
                for t in set(re.findall(r"TRT-(\d+): o site recusou o acesso", fim)) & set(partes):
                    self.tribunais.negou(f"TRT{t}")
                for t in set(re.findall(r"TRT-(\d+): \d+ audiência", fim)) & set(partes):
                    self.tribunais.abriu(f"TRT{t}")
            if partes and not bom and not K.BLOQUEIO.exists():
                texto = f"{texto.rstrip('. ')}. {diagnostico.conferir(list(dict.fromkeys(s for v in partes.values() for s in v)), self.tribunais)}"
            r.update(estado="pronta" if bom else "falhou", texto=texto, arquivos=novos)
        except Cancelado:
            r.update(estado="cancelada", texto="Cancelada por você.")
        except Exception as e:   # noqa: BLE001
            K.anotar(f"rotina {r['nome']}: {type(e).__name__}: {e}")
            r.update(estado="falhou", texto=f"Erro inesperado: {type(e).__name__}. O registro está em ono.log.")
        finally:
            self.atual = ""
            if motor:
                self.motores.soltar(motor.n)
            if r["estado"] not in ("fila", "rodando", "espera"):   # terminou: não há mais o que retomar
                r.pop("guardado", None)
            if motor or r["estado"] not in ("espera", "fila"):
                self.motores.vivo.fato(motor.nome if motor else "navegador", {"pronta": "Terminou", "cancelada": "Cancelada"}.get(r["estado"], "Não terminou") + (f": {r['texto']}" if r["texto"] not in ("Pronto.", "") and r["estado"] != "cancelada" else ""), r["estado"] == "falhou")
            with self.trava:
                self._gravar()
