"""1.5.1: o tribunal que engasga não derruba a consulta (22/12/2026)."""
exec(open('/tmp/ono/n/p20.py').read().split("R, B =")[0])
R = '/tmp/ono_v1/ono/'
s = open(R + 'motor/baixar_processo.py', encoding='utf-8', newline='').read()
s = s.replace("page.evaluate(JS_GET, ", "ler_api(page, "); open(R + 'motor/baixar_processo.py', 'w', encoding='utf-8', newline='').write(s)
s = open(R + 'motor/consultar_movimentacoes.py', encoding='utf-8', newline='').read()
s = s.replace("page.evaluate(bp.JS_GET, ", "bp.ler_api(page, "); open(R + 'motor/consultar_movimentacoes.py', 'w', encoding='utf-8', newline='').write(s)
sub(R + 'motor/baixar_processo.py', [
    ("""const r = await fetch(u, {credentials:'include'});
  const t = await r.text(); let j=null;""", """const r = await fetch(u, {credentials:'include', signal: AbortSignal.timeout(90000)});
  const t = await r.text(); let j=null;"""),
    ("\n\ndef pid_vivo(txt):", '''

PASSAGEIRO = (0, 429, 500, 502, 503, 504)   # sem resposta, excesso de pedidos ou servidor engasgado: costuma passar sozinho

def ler_api(page, rota):
    """Consulta o PJe e insiste, com calma, quando o erro é passageiro. Senha e permissão (401, 403) não são repetidas."""
    r = {"status": 0, "json": None, "text": ""}
    for espera in (0, 1500, 5000, 15000):
        if espera:
            page.wait_for_timeout(espera)
        try:
            r = page.evaluate(JS_GET, rota)
        except Exception as e:   # a página trocou no meio da pergunta
            if page.is_closed():
                raise
            r = {"status": 0, "json": None, "text": e.__class__.__name__}
        if r.get("status") not in PASSAGEIRO:
            break
    return r


def pid_vivo(txt):'''),
    ("    b = page.evaluate(JS_BIN, url)\n", '''    for espera in (0, 2000, 8000):
        if espera:
            page.wait_for_timeout(espera)
        try:
            b = page.evaluate(JS_BIN, url)
        except Exception as e:
            if page.is_closed():
                raise
            b = {"status": 0, "erro": e.__class__.__name__}
        if b.get("status") not in PASSAGEIRO:
            break
'''),
])
sub(R + 'motor/consultar_movimentacoes.py', [
    ("    return [i for i in ids if i]\n", "    return [i for i in ids if i], db.get(\"status\")\n"),
    ("""        if grau != "primeirograu" and not bp.entrar_grau(page, login, base, grau):   # no 1º já entrou, logo acima
""", """        entrou = grau == "primeirograu" or bp.entrar_grau(page, login, base, grau)   # no 1º já entrou, logo acima
        if not entrou and not login.senha_recusada and not getattr(login, "_senha_enviada", 0):   # demorou, mas a senha não está em dúvida
            page.wait_for_timeout(5000)
            entrou = bp.entrar_grau(page, login, base, grau)
        if not entrou:
            faltou.append(rotulo)
"""),
    ("        ids = ids_do_processo(page, numero)\n", "        ids, resposta = ids_do_processo(page, numero)\n"),
    ("""        if not ids:
            if grau""", """        if not ids and resposta in (202, *bp.PASSAGEIRO):   # o tribunal não respondeu: não é o mesmo que "não existe"
            faltou.append(rotulo)
            avisos.append(f"{rotulo}: o tribunal não respondeu (HTTP {resposta})")
            continue
        if not ids:
            if grau"""),
    ("""                avisos.append(f"{rotulo}: timeline HTTP {tl.get('status')}")
""", """                avisos.append(f"{rotulo}: timeline HTTP {tl.get('status')}")
                faltou.append(rotulo)
"""),
    ("    linhas, avisos = [], []\n    for grau", "    linhas, avisos, faltou = [], [], []\n    for grau"),
    ('return {"linhas": linhas, "avisos": avisos}', 'return {"linhas": linhas, "avisos": avisos, "graus_nao_lidos": list(dict.fromkeys(faltou))}'),
])
sub(R + 'pedidos.py', [
    ("BUSCAS_EXTRAS = 2\n", "BUSCAS_EXTRAS = 2\nNOVA_TENTATIVA = 20   # segundos até tentar de novo, uma vez só, quando a falha não é de login\n"),
    ("consultas.append(self.pesquisar(n, e[\"tipo\"], e[\"dias\"], pasta, falar))", "consultas.append(self._insistir(ident, n, e, pasta, falar))"),
    ("    def pesquisar(self, numero", '''    def _insistir(self, ident: str, n: str, e: dict, pasta: Path, falar) -> dict:
        """Tenta mais uma vez, sozinho, quando o tribunal falhou. Login que não entrou não é repetido: poderia bloquear a conta."""
        try:
            return self.pesquisar(n, e["tipo"], e["dias"], pasta, falar)
        except Falha as x:
            if x.acao != "repetir" or re.search(r"login|senha|autenticador|código|sem acesso|429|limitou|tempo máximo", str(x), re.I):
                raise
            K.anotar(f"  nova tentativa: {K.RX_CNJ.sub('(processo)', str(x))[:200]}")
        falar("O tribunal não respondeu direito. Vou tentar mais uma vez")
        fim = time.time() + NOVA_TENTATIVA
        while time.time() < fim:
            if self.pedidos[ident]["etapa"] == "cancelado":
                raise Cancelado()
            time.sleep(.2)
        return self.pesquisar(n, e["tipo"], e["dias"], pasta, falar)

    def pesquisar(self, numero'''),
    ('''return {**r, "avisos": d.get("avisos") or [], "movimentos"''', '''if d.get("graus_nao_lidos"):
            r.update(situacao="parcial", graus_nao_lidos=d["graus_nao_lidos"])
        return {**r, "avisos": d.get("avisos") or [], "movimentos"'''),
])
