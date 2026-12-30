"""1.6.0: três navegadores e três leituras do Claude ao mesmo tempo (22/12/2026). Lado do programa e do motor."""
exec(open('/tmp/ono/n/p20.py').read().split("R, B =")[0])
R = '/tmp/ono_v1/ono/'; M = R + 'motor/'
# ------------------------------------------------------------------ programa
sub(R + 'aovivo.py', [
    ("    def motor(self, linha: str) -> str:", "    def motor(self, linha: str, quem: str = \"navegador\") -> str:"),
    ("            self.dizer(\"navegador\", *r)", "            self.dizer(quem, *r)"),
    ("por trabalhador (navegador, claude)", "por trabalhador (navegador, navegador2, claude...)"),
])
sub(R + 'motor_exec.py', [
    ('"""Roda os scripts do motor (navegador e tribunais) em outro processo, um por vez, e acompanha o que eles dizem."""',
     '"""Roda os scripts do motor (navegador e tribunais) em outros processos e acompanha o que eles dizem. São três navegadores, cada um com o seu perfil."""'),
    ("# frases do motor", "NAVEGADORES = 3\n\n# frases do motor"),
    ('    """Só um script por vez: dois comandos nunca disputam o mesmo login."""\n\n    def __init__(self):\n',
     '    """Um navegador. Roda só um script por vez; quem divide o trabalho entre os três é a classe Motores."""\n\n    def __init__(self, n: int = 1, vivo: Vivo | None = None):\n        self.n, self.nome = n, "navegador" if n == 1 else f"navegador{n}"\n'),
    ("        self.vivo = Vivo()     #", "        self.vivo = vivo or Vivo()     #"),
    ('"PLAYWRIGHT_BROWSERS_PATH": str(K.NAVEGADOR)}', '"PLAYWRIGHT_BROWSERS_PATH": str(K.NAVEGADOR), "ONO_NAV": str(self.n)}'),
    ('self.vivo.dizer("navegador", "Abrindo o navegador", "entrar")\n            K.anotar(f"motor: {script} (', 'self.vivo.dizer(self.nome, "Abrindo o navegador", "entrar")\n            K.anotar(f"motor {self.n}: {script} ('),
    ('self.vivo.dizer("navegador", self.precisa', 'self.vivo.dizer(self.nome, self.precisa'),
    ("self.vivo.motor(self.linha)", "self.vivo.motor(self.linha, self.nome)"),
    ('K.anotar(f"motor: {script} terminou', 'K.anotar(f"motor {self.n}: {script} terminou'),
    ('self.vivo.acabou("navegador")', 'self.vivo.acabou(self.nome)'),
])
open(R + 'motor_exec.py', 'a', encoding='utf-8').write('''

def conflito(a: set, b: set, pje_junto: bool) -> bool:
    """O que não pode correr ao mesmo tempo: o mesmo processo, o mesmo tribunal do eproc (ele bloqueia por excesso de acessos), o TJPE e,
    se o PJe não aceitar, dois navegadores no PJe."""
    comum = (a & b) - ({"pdpj"} if pje_junto else set())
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

    def reservar(self, n: int, grupos: set, rotina: bool = False) -> bool:
        with self.trava:
            if n in self.em_uso or any(conflito(grupos, g, self.pje_junto) for g in self.em_uso.values()):
                return False
            if not rotina and self.esperando and (len(self.em_uso) >= len(self.lista) - 1 or any(conflito(grupos, g, self.pje_junto) for g in self.esperando)):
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
''')
sub(R + 'painel.py', [
    ("import Motor\n", "import Motores\n"),
    ("        self.motor = Motor()\n        self.fila = Fila(self.motor)\n        self.rotinas = Rotinas(self.motor)\n",
     "        self.motores = Motores()\n        self.motor = self.motores.lista[0]\n        self.fila = Fila(self.motores)\n        self.rotinas = Rotinas(self.motores)\n"),
    ('"vivo": self.motor.vivo.ver()', '"vivo": self.motores.vivo.ver()'),
    ('{"linha": self.motor.linha, "precisa": self.motor.precisa, "rodando": self.motor.proc is not None, "tela": self.motor.tela.canal is not None, **self.fila.agora}', 'self.motores.estado(self.fila.agora)'),
    ("            if self.motor.proc is not None:\n", "            if self.motores.rodando():\n"),
    ("            if not self.motor.precisa or d", "            motor = self.navegador(d.get(\"nav\"))\n            if not motor.precisa or d"),
    ("            self.motor.tela.mandar(d)", "            motor.tela.mandar(d)"),
    ("    def escolher_pasta(self)", '''    def navegador(self, n):
        n = str(n or "1")
        return next((m for m in self.motores.lista if str(m.n) == n), self.motor)

    def escolher_pasta(self)'''),
    ("""                            n = parse_qs(urlparse(self.path).query).get("n", ["0"])[0]
                            n, site, imagem = painel.motor.tela.ver(""", """                            q = parse_qs(urlparse(self.path).query)
                            n = q.get("n", ["0"])[0]
                            n, site, imagem = painel.navegador(q.get("nav", ["1"])[0]).tela.ver("""),
])
sub(R + 'rotinas.py', [
    ("import Cancelado, Motor\n", "import Cancelado, Motores\n"),
    ("class Rotinas:\n    def __init__(self, motor: Motor):\n        self.motor, self.arq", '''def grupos(nome: str, script: str, args: list, p: dict) -> set:
    """Com quem a rotina disputa o login. Uma rotina por vez."""
    from .pedidos import grupos_de
    if nome in ("movimentacoes", "audiencias"):
        return {"rotina", *grupos_de([a for a in args if K.RX_CNJ.fullmatch(a)])}
    return {"rotina", *{"pauta": {"pdpj"}, "login_trt": {"pdpj"}, "eproc": {"eproc:*"}, "novidades": {"eproc:*", "tjpe", "pdpj"},
                        "login_eproc": {f"eproc:{p.get('tribunal')}"}}.get(nome, set())}


class Rotinas:
    def __init__(self, motores: Motores):
        self.motores, self.motor, self.arq'''),
    ("self.trava = motor, K.BASE", "self.trava = motores, motores.lista[0], K.BASE"),
    ("args=(r, script, args, prazo, marca), daemon", "args=(r, script, args, prazo, marca, grupos(nome, script, args, p)), daemon"),
    ("    def _rodar(self, r, script, args, prazo, marca):\n        inicio = [0.0]\n", '''    def _vaga(self, r, g: set):
        """Espera um navegador livre, sem prender o cancelamento."""
        self.motores.esperando.append(g)
        try:
            while r["estado"] == "fila":
                for m in self.motores.lista:
                    if self.motores.reservar(m.n, g, True):
                        return m
                time.sleep(0.5)
        finally:
            self.motores.esperando.remove(g)
        return None

    def _rodar(self, r, script, args, prazo, marca, g):
        inicio, motor = [0.0], None
'''),
    ("""            while self.motor.trava.locked() and r["estado"] == "fila":   # espera a vez sem prender o cancelamento
                time.sleep(0.5)
            if r["estado"] == "cancelada":
                return
""", """            motor = self._vaga(r, g)
            if motor is None or r["estado"] == "cancelada":
                return
            self.motor = motor
"""),
    ('            self.motor.vivo.assunto["navegador"] = r["titulo"]', '            motor.vivo.assunto[motor.nome] = r["titulo"]'),
    ("self.motor.rodar(script", "motor.rodar(script"),
    ("            novos = [", "            ditas = [f for f in re.findall(r\"Planilha:\\s*(.+?\\.xlsx)\", fim) if Path(f).is_file()]\n            novos = ditas or ["),
    ('            self.motor.vivo.fato("navegador", ', '            if motor:\n                self.motores.soltar(motor.n)\n            self.motores.vivo.fato(motor.nome if motor else "navegador", '),
])
sub(R + 'pedidos.py', [
    ("Há dois trabalhadores: um usa o navegador (baixar) e o outro chama o Claude (localizar e responder).",
     "Trabalham ao mesmo tempo até três navegadores (baixar) e três leituras do Claude (localizar e responder). Quem pode andar junto está em motor_exec.conflito."),
    ("import Cancelado, Motor\n", "import NAVEGADORES, Cancelado, Motores\n"),
    ("BUSCAS_EXTRAS = 2\n", "BUSCAS_EXTRAS = 2\nLEITURAS = 3           # Claudes lendo ao mesmo tempo, um pedido cada\n"),
    ("def agora() -> str:", '''class Sozinho(Exception):
    """O PJe não aceitou dois navegadores juntos: refazer este pedido com um só."""


def agora() -> str:'''),
    ("def candidatos_astrea(", '''def grupos_de(numeros: list[str]) -> set:
    """O que o pedido ocupa enquanto roda: o processo e o login do tribunal. Os TRTs e o TJPE usam o mesmo login (PDPJ)."""
    import tribunais_eproc as te
    g = {f"proc:{n}" for n in numeros}
    for n in numeros:
        g |= {"trt": {"pdpj"}, "tjpe": {"pdpj", "tjpe"}, "eproc": {f"eproc:{te.tribunal_do_numero(n)}"}}.get(sistema(n), set())
    return g


def candidatos_astrea('''),
    ("    def __init__(self, motor: Motor):\n        self.motor = motor\n", '''    def __init__(self, motores: Motores):
        self.motores = motores
        self.eu = threading.local()   # em cada trabalhador: o navegador dele e o nome que aparece no Ao vivo
'''),
    ("""        self.acordar = {"navegador": threading.Event(), "claude": threading.Event()}
        self.agora = {"navegador": "", "claude": ""}   # id do pedido em andamento
""", """        nomes = [m.nome for m in motores.lista] + ["claude" if n == 1 else f"claude{n}" for n in range(1, LEITURAS + 1)]
        self.acordar = {n: threading.Event() for n in nomes}
        self.agora = {n: "" for n in nomes}   # id do pedido em andamento
"""),
    ("    # -------------------------------------------------------------- estado\n", '''    @property
    def motor(self):
        return getattr(self.eu, "motor", None) or self.motores.lista[0]

    @property
    def quem(self) -> str:
        return getattr(self.eu, "quem", "claude")

    # -------------------------------------------------------------- estado
'''),
    ("return self.motor.proc is not None or any(", "return self.motores.rodando() or any("),
    ("""            if self.agora["navegador"] == ident:
                self.motor.parar()
""", """            for m in self.motores.lista:
                if self.agora[m.nome] == ident:
                    m.parar()
"""),
    ("""        threading.Thread(target=self._trabalhar, args=("navegador", (DO_NAVEGADOR,)), daemon=True).start()
        threading.Thread(target=self._trabalhar, args=("claude", DO_CLAUDE), daemon=True).start()
""", """        for m in self.motores.lista:
            threading.Thread(target=self._trabalhar, args=(m.nome, (DO_NAVEGADOR,), m), daemon=True).start()
        for quem in [q for q in self.acordar if q.startswith("claude")]:
            threading.Thread(target=self._trabalhar, args=(quem, DO_CLAUDE), daemon=True).start()
        threading.Thread(target=self._receber, daemon=True).start()
"""),
    ("""    def _proximo(self, etapas) -> dict | None:
        with self.trava:
            fila = [e for e in self.pedidos.values() if e["etapa"] in etapas]
            return min(fila, key=lambda e: (e["origem"] == "liz", e["criado"])) if fila else None   # quem está na tela passa na frente da Liz

    def _trabalhar(self, quem: str, etapas) -> None:
        while not self.parando:
            if quem == "claude":
                try:
                    self.ler_ordens()
                except OSError as e:
                    K.anotar(f"ordens: {e}")
            e = self._proximo(etapas)
""", """    def _receber(self) -> None:
        while not self.parando:
            try:
                self.ler_ordens()
            except OSError as e:
                K.anotar(f"ordens: {e}")
            time.sleep(2)

    def _proximo(self, etapas, quem: str = "", motor=None) -> dict | None:
        \"\"\"O próximo pedido que este trabalhador pode pegar agora. Quem está na tela passa na frente da Liz.\"\"\"
        with self.trava:
            fila = [e for e in self.pedidos.values() if e["etapa"] in etapas and e.get("id") not in self.agora.values()]
            for e in sorted(fila, key=lambda e: (e["origem"] == "liz", e["criado"])):
                if motor is None or self.motores.reservar(motor.n, grupos_de(e["processos"])):
                    if quem:
                        self.agora[quem] = e["id"]
                    return e
            return None

    def _trabalhar(self, quem: str, etapas, motor=None) -> None:
        self.eu.quem, self.eu.motor = quem, motor
        ordem = (int(re.sub(r"\\D", "", quem) or 1) - 1) * .15   # com pouca fila trabalha o primeiro, que já tem a sessão aberta
        while not self.parando:
            time.sleep(ordem)
            e = self._proximo(etapas, quem, motor)
"""),
    ("            self.agora[quem] = ident\n", ""),
    ("            except (Falha, claude.FalhaClaude) as x:\n                self._falhar(ident, etapa", """            except Sozinho:
                with self.motores.trava:
                    self.motores.pje_junto = False
                K.anotar("o PJe falhou com mais de um navegador junto: daqui em diante, um por vez no PJe")
                self.motor.vivo.fato(quem, "O PJe não aceitou dois navegadores juntos. Vou refazer esta consulta com um só", True)
                self._seguir(ident, etapa=DO_NAVEGADOR, refeito=True)
            except (Falha, claude.FalhaClaude) as x:
                self._falhar(ident, etapa"""),
    ("            finally:\n                self.agora[quem] = \"\"\n", """            finally:
                self.agora[quem] = ""
                if motor:
                    self.motores.soltar(motor.n)
                for ev in self.acordar.values():   # a vaga ou o login que ficou livre pode servir a outro
                    ev.set()
"""),
    ('self.motor.vivo.dizer("claude", f"Procurando', 'self.motor.vivo.dizer(self.quem, f"Procurando'),
    ('self.motor.vivo.dizer("claude", "O Claude está', 'self.motor.vivo.dizer(self.quem, "O Claude está'),
    ('self.motor.vivo.dizer("navegador", t, "converter")', 'self.motor.vivo.dizer(self.motor.nome, t, "converter")'),
    ("""        try:
            return self.pesquisar(n, e["tipo"], e["dias"], pasta, falar)
        except Falha as x:
""", """        def atrapalhou(motivo: str) -> bool:   # o login não abriu e havia outro navegador no PJe: sozinho, uma vez, pode dar certo
            return (not e.get("refeito") and self.motor.n in self.motores.companhia and sistema(n) in ("trt", "tjpe") and not K.BLOQUEIO.exists()
                    and "recusou o acesso" not in motivo and bool(re.search(r"login|entrei|429|limitou", motivo, re.I)))
        try:
            r = self.pesquisar(n, e["tipo"], e["dias"], pasta, falar)
            if [g for g in r.get("graus_nao_lidos") or [] if g != "TST"] and atrapalhou("não entrei"):
                raise Sozinho()
            return r
        except Falha as x:
            if x.acao == "repetir" and atrapalhou(str(x)):
                raise Sozinho() from None
"""),
    ('Path(cfg["pasta_processos"]) / "_audiencias.json"\n        else', 'Path(cfg["pasta_processos"]) / f"_audiencias{self._sufixo()}.json"\n        else'),
    ('"_ultima_consulta.json"', 'f"_ultima_consulta{self._sufixo()}.json"'),
    ('(K.ler_json(Path(cfg["pasta_processos"]) / "_audiencias.json")', '(K.ler_json(Path(cfg["pasta_processos"]) / f"_audiencias{self._sufixo()}.json")'),
    ("    @staticmethod\n    def _limpo(", '''    def _sufixo(self) -> str:
        """Cada navegador grava o resultado no seu arquivo: um nunca lê a resposta do outro."""
        return "" if self.motor.n == 1 else f"-{self.motor.n}"

    @staticmethod
    def _limpo('''),
])
s = open(R + 'pedidos.py', encoding='utf-8').read(); s = s.replace("import NAVEGADORES, Cancelado", "import Cancelado"); open(R + 'pedidos.py', 'w', encoding='utf-8', newline='').write(s)
sub(R + 'configuracao.py', [('("perfil_ono", "perfil_astrea_ono"', '("perfil_ono", "perfil_ono-2", "perfil_ono-3", "perfil_astrea_ono"'),
    ("""        with open(tmp, "w", encoding="utf-8") as f:
            f.write("; Configuração do ONO neste computador. NÃO envie este arquivo a ninguém.\\n; As senhas não ficam aqui.\\n\\n")
            cfg.write(f)
""", """        f = io.StringIO()
        f.write("; Configuração do ONO neste computador. NÃO envie este arquivo a ninguém.\\n; As senhas não ficam aqui.\\n\\n")
        cfg.write(f)
        try:
            if K.CONFIG.read_text(encoding="utf-8") == f.getvalue():   # nada mudou: não mexe no arquivo que outro navegador pode estar lendo
                return
        except (OSError, ValueError):
            pass
        tmp.write_text(f.getvalue(), encoding="utf-8")
"""), ("import configparser\n", "import configparser\nimport io\n")])
sub(R + 'skill/SKILL.md', [("O programa atende uma ordem por vez e grava", "O programa atende até três ordens ao mesmo tempo (o mesmo processo e o mesmo tribunal do eproc, um por vez) e grava")])
# ------------------------------------------------------------------ motor
sub(M + 'robo_pauta.py', [
    ("AVISO_BLOQUEIO = os", '''NAV = os.environ.get("ONO_NAV") or "1"          # qual dos navegadores do ONO é este
SUFIXO = "" if NAV == "1" else f"-{NAV}"         # cada navegador tem o seu perfil e os seus arquivos de resultado
AVISO_BLOQUEIO = os'''),
    ('navegador.abrir(pw, os.path.join(DADOS, "perfil_ono"), **extra)', 'navegador.abrir(pw, os.path.join(DADOS, "perfil_ono" + SUFIXO), **extra)'),
    ('for p in ("perfil_ono", "perfil_navegador")', 'for p in ("perfil_ono", "perfil_ono-2", "perfil_ono-3", "perfil_navegador")'),
    ("class AcessoRecusado(", '''class Vez:
    """Um navegador por vez na tela de senha do PDPJ. Assim uma senha errada é enviada uma vez só, e não três,
    e o mesmo código do autenticador não vai duas vezes. O Windows solta a trava sozinho se o processo cair."""
    def __init__(self):
        self.arq, self.enviou = None, False
        self.nota = os.path.join(DADOS, "ultimo_login.json")

    def _tentar(self):
        f = open(os.path.join(DADOS, "vez_do_login.lock"), "a+")
        try:
            if os.name == "nt":
                import msvcrt
                f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return f
        except OSError:
            f.close()
            return None

    def pegar(self, page, login, ate_s=330):
        """True quando é a vez deste navegador. O tempo de espera não conta no prazo do login."""
        if self.arq:
            return True
        inicio = time.time(); avisei = False
        while time.time() - inicio < ate_s:
            self.arq = self._tentar()
            if self.arq:
                login.folga += time.time() - inicio
                return True
            if not avisei:
                log("  esperando outro navegador do ONO terminar o login"); avisei = True
            page.wait_for_timeout(500)
        login.folga += time.time() - inicio
        return False

    def outro_nao_entrou(self):
        """Outro navegador enviou a senha há pouco e o PDPJ não deixou entrar: não mandar de novo daqui."""
        try:
            with open(self.nota, encoding="utf-8") as f:
                d = json.load(f)
            return d.get("nav") != NAV and time.time() - d.get("em", 0) < 600
        except Exception:
            return False

    def soltar(self, entrou):
        try:
            if entrou and self.enviou and os.path.exists(self.nota):
                os.remove(self.nota)
            elif self.enviou and not entrou:
                with open(self.nota, "w", encoding="utf-8") as f:
                    json.dump({"nav": NAV, "em": time.time()}, f)
        except OSError:
            pass
        self.enviou = False
        if self.arq:
            self.arq.close(); self.arq = None


VEZ = Vez()


def com_vez(entrar):
    """Quem entra num tribunal devolve a vez no fim, tenha entrado ou não."""
    @functools.wraps(entrar)
    def fazer(*a, **k):
        entrou = False
        try:
            entrou = entrar(*a, **k)
            return entrou
        finally:
            VEZ.soltar(entrou)
    return fazer


class AcessoRecusado('''),
    ("class Login:\n", "class Login:\n    folga = 0.0   # segundos esperando a vez entre os navegadores; entram no prazo do login\n\n"),
    ("    def garantir(self, page, n):\n", "    @com_vez\n    def garantir(self, page, n):\n"),
    ("        limite = time.time() + 90\n        def pronta", "        limite = time.time() + 90 - self.folga\n        def pronta"),
    ("        while time.time() < limite:\n            assentar(page, pronta, 2000)", "        while time.time() < limite + self.folga:\n            assentar(page, pronta, 2000)"),
    ("        self._senha_enviada = time.time()\n        usuario", '''        if not VEZ.pegar(page, self):
            return
        if os.path.exists(AVISO_BLOQUEIO):   # recusaram a senha a outro navegador enquanto este esperava
            self.senha_recusada = True
            return
        if VEZ.outro_nao_entrou():
            self._sem_reenvio_ate = time.time() + 300
            log("  ! outro navegador do ONO enviou a senha há pouco e não entrou; não vou enviar de novo por enquanto.")
            return
        VEZ.enviou = True
        self._senha_enviada = time.time()
        usuario'''),
])
s = open(M + 'robo_pauta.py', encoding='utf-8').read()
import re as _re
print(_re.findall(r"^import .*|^from .*", s, _re.M)[:12])
for f, alvo in (('robo_pauta.py', "        if 30 - (time.time() % 30) < 4:\n"), ('baixar_processo.py', "    if 30 - (time.time() % 30) < 4:\n"), ('robo_eproc.py', "        if 30 - (time.time() % 30) < 4:\n")):
    s = open(M + f, encoding='utf-8').read(); assert s.count(alvo) == 1, f
    r = {'robo_pauta.py': 'VEZ', 'baixar_processo.py': 'rp.VEZ', 'robo_eproc.py': ''}[f]; e = alvo[:len(alvo) - len(alvo.lstrip())]
    if r: s = s.replace(alvo, f"{e}if not {r}.pegar(page, {'self' if r == 'VEZ' else 'login'}):\n{e}    return True\n" + alvo)
    assert s.count("robo_totp.codigo_atual(uri)") == 1
    s = s.replace("robo_totp.codigo_atual(uri)", "robo_totp.codigo_novo(uri, page.wait_for_timeout)")
    open(M + f, 'w', encoding='utf-8', newline='').write(s)
sub(M + 'robo_totp.py', [("def uri_guardada(cpf):", '''def codigo_novo(uri, esperar):
    """O código da vez, nunca um que já foi enviado: o tribunal recusa código repetido, e os navegadores usam o mesmo autenticador.
    'esperar' recebe milissegundos. O arquivo guarda só a hora do último uso."""
    import os
    periodo = int((parse_qs(urlparse(uri).query).get("period") or ["30"])[0])
    arq = os.path.join(os.environ.get("ONO_MOTOR") or ".", "dados_locais", "codigos_usados.json")
    marca = hashlib.sha256(b"ono" + uri.encode()).hexdigest()[:16]
    def usados():
        try:
            with open(arq, encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    for _ in range(80):
        if int(time.time() // periodo) > usados().get(marca, 0):
            break
        esperar(500)
    agora = time.time()
    try:
        with open(arq, "w", encoding="utf-8") as f:
            json.dump({**usados(), marca: int(agora // periodo)}, f)
    except OSError:
        pass
    return codigo_atual(uri, agora)


def uri_guardada(cpf):''')])
sub(M + 'baixar_processo.py', [
    ('STATUS = os.path.join(SAIDA, "_status.json")', 'STATUS = os.path.join(SAIDA, "_status.json")   # um só para todos os navegadores: gravar_status junta, não troca\n_status_lido = {}'),
    ('"_rodando.lock")', 'f"_rodando{rp.SUFIXO}.lock")'),
    ("""    try: return json.load(open(STATUS, encoding="utf-8"))
    except Exception: return {}
""", """    global _status_lido
    try:
        with open(STATUS, encoding="utf-8") as f: st = json.load(f)
    except Exception: st = {}
    _status_lido = json.loads(json.dumps(st))
    return st
"""),
    ("""    json.dump(st, open(STATUS, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)

def baixar_bin""", """    \"\"\"Grava só o que este navegador mudou, por cima do que os outros gravaram nesse meio tempo.\"\"\"
    global _status_lido
    meus = json.loads(json.dumps(st, default=str)); mudou = {k: v for k, v in meus.items() if _status_lido.get(k) != v}
    trava = STATUS + ".lock"
    for _ in range(100):
        try: os.close(os.open(trava, os.O_CREAT | os.O_EXCL)); break
        except OSError:
            try:
                if time.time() - os.path.getmtime(trava) > 10: os.remove(trava)   # ficou de um processo que caiu
            except OSError: pass
            time.sleep(.05)
    try:
        try:
            with open(STATUS, encoding="utf-8") as f: atual = json.load(f)
        except Exception: atual = {}
        tmp = STATUS + rp.NAV + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f: json.dump({**atual, **mudou}, f, ensure_ascii=False, indent=1)
        for vez in range(30):
            try: os.replace(tmp, STATUS); break
            except PermissionError:   # o programa está lendo neste instante (Windows)
                if vez == 29: raise
                time.sleep(.1)
        _status_lido = {**_status_lido, **mudou}
    finally:
        try: os.remove(trava)
        except OSError: pass

def baixar_bin"""),
    ("def entrar_grau(page,", "@rp.com_vez\ndef entrar_grau(page,"),
    ('(60 if grau == "tst" else 90); ultimo', '(60 if grau == "tst" else 90) - login.folga; ultimo'),
    ("    while time.time() < limite:\n        rp.assentar(page, pronta, 2000)", "    while time.time() < limite + login.folga:\n        rp.assentar(page, pronta, 2000)"),
    ("limite = max(limite, time.time() + 180)", "limite = max(limite, time.time() + 180 - login.folga)"),
])
sub(M + 'consulta_pje2.py', [("def entrar(page, login, login_url, base):", "@rp.com_vez\ndef entrar(page, login, login_url, base):")])
sub(M + 'consulta_audiencias.py', [('"_audiencias.json")', 'f"_audiencias{rp.SUFIXO}.json")'), ('"Audiências dos processos.xlsx"', 'f"Audiências dos processos{rp.SUFIXO}.xlsx"')])
sub(M + 'consulta_eproc.py', [('"_ultima_consulta.json"), "w"', 'f"_ultima_consulta{rp.SUFIXO}.json"), "w"'), ('os.path.join(bp.SAIDA, "_audiencias.json")', 'os.path.join(bp.SAIDA, f"_audiencias{rp.SUFIXO}.json")')])
sub(M + 'consultar_movimentacoes.py', [('"_ultima_consulta.json"', 'f"_ultima_consulta{rp.SUFIXO}.json"'), ("%Hh%M}.xlsx", "%Hh%M}{rp.SUFIXO}.xlsx")])
