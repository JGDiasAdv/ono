"""1.4.0: a caixa Astrea/Infinitum manda de verdade, e a pessoa sempre escolhe entre todos os processos do cliente (22/12/2026)."""
def sub(f, pares):
    s = open(f, encoding='utf-8', newline='').read()
    for a, b in pares:
        assert s.count(a) == 1, (f, s.count(a), a[:110])
        s = s.replace(a, b)
    open(f, 'w', encoding='utf-8', newline='').write(s)


R, B = '/tmp/ono_v1/ono/', '/tmp/ono/interface_107/'
sub(R + 'pedidos.py', [
    ('''    palavras = [p for p in simples(busca).split() if len(p) > 2 or p.isdigit()]
    achados = []
    for p in d.get("processos") or []:
        alvo = simples(f"{p.get('cliente')} {p.get('titulo')}").split()
        if palavras and all(x in alvo for x in palavras):
            achados.append(''', '''    lista, digitado = d.get("processos") or [], K.numeros(busca)
    if digitado:   # pelo número: acha de quem é e traz todos os processos dessa pessoa
        donos = {simples(p.get("cliente")) for p in lista if K.numeros(p.get("numero") or "") == digitado[:1]} - {""}
        serve = lambda p: simples(p.get("cliente")) in donos or K.numeros(p.get("numero") or "") == digitado[:1]  # noqa: E731
    else:
        palavras = [p for p in simples(busca).split() if len(p) > 2 or p.isdigit()]
        serve = lambda p: bool(palavras) and set(palavras) <= set(simples(f"{p.get('cliente')} {p.get('titulo')}").split())  # noqa: E731
    achados = []
    for p in lista:
        if serve(p):
            achados.append('''),
    ('''"titulo": p.get("titulo"), "situacao": p.get("situacao"), "instancia"''', '''"titulo": p.get("titulo"), "situacao": SITUACAO_ASTREA.get(simples(p.get("situacao")), p.get("situacao")), "instancia"'''),
    ('''"processos": achados[:40]}
''', '''"processos": achados[:60]}


SITUACAO_ASTREA = {"active": "Ativo", "archived": "Arquivado", "suspended": "Suspenso"}


def so_astrea(busca: str, ident: str) -> dict:
    """Infinitum desligado: a lista do Astrea está neste computador, então não precisa chamar o Claude para procurar."""
    a = candidatos_astrea(busca)
    if a is None:
        raise Falha("A lista do Astrea ainda não foi carregada. Clique em Atualizar lista do Astrea ou ligue o Infinitum, em Configurações.", "config")
    cand = [{"processo": str(c["processo"] or ""), "cliente": c["cliente"], "situacao": c["situacao"], "encontrado_em": ["astrea"],
             "parte_contraria": "" if simples(c["titulo"]) == simples(c["cliente"]) else c["titulo"]} for c in a["processos"]]
    return {"id": ident, "acao": "localizar", "estado": "escolher" if cand else "nao-encontrado", "candidatos": cand, "motivo": "",
            "ressalva": f"Achei {a['total_encontrado']} processos e mostro os 60 primeiros. Escreva o nome completo." if a["total_encontrado"] > 60 else ""}
'''),
    ('''        with self.trava:
            ident = ident or f"{dt''', '''        cfg = C.ler()
        # a pessoa digitou um número: primeiro mostra todos os processos do cliente, e ela escolhe. Ordem de outra skill já vem com o processo certo.
        listar = origem == "pessoa" and len(ns) == 1 and (cfg["usar_astrea"] or cfg["usar_infinitum"])
        with self.trava:
            ident = ident or f"{dt'''),
    ('''"processos": ns[:5], "tipo": tipo, "dias": dias,
                 "etapa": DO_NAVEGADOR if ns else "localizar",''', '''"processos": [] if listar else ns[:5], "tipo": tipo, "dias": dias,
                 "digitado": ns[0] if listar else "", "etapa": DO_NAVEGADOR if ns and not listar else "localizar",'''),
    ('''        K.gravar_json(pasta / "pedido.json", {"formato": "ono-pedido/1", "id": ident, "etapa": "localizar", "origem": e["origem"],
                                              "busca": e["busca"], "pergunta": e["pergunta"], "usar_infinitum": cfg["usar_infinitum"]})
''', '''        digitado = e.get("digitado") or ""
        K.gravar_json(pasta / "pedido.json", {"formato": "ono-pedido/1", "id": ident, "etapa": "localizar", "origem": e["origem"],
                                              "busca": e["busca"], "numero": digitado, "pergunta": e["pergunta"],
                                              "usar_infinitum": cfg["usar_infinitum"], "usar_astrea": cfg["usar_astrea"]})
'''),
    ('''        self.mudar(ident, andamento="O Claude está procurando o processo")
        self.motor.vivo.dizer("claude", "O Claude está procurando o processo nos cadastros", "pensar")
        r = claude.conferir_localizar(claude.chamar(pasta, cfg["usar_infinitum"]), ident)
        K.gravar_json(pasta / "localizacao.json", r)
        if r["estado"] == "nao-consegui":''', '''        onde = " e no ".join(n for n, k in (("Infinitum", "usar_infinitum"), ("Astrea", "usar_astrea")) if cfg[k])
        self.mudar(ident, andamento=f"Procurando os processos da pessoa no {onde}")
        self.motor.vivo.dizer("claude", f"Procurando os processos da pessoa no {onde}", "pensar")
        fontes = [n for n in ("infinitum", "astrea") if cfg["usar_" + n]]
        r = claude.conferir_localizar(claude.chamar(pasta, True) if cfg["usar_infinitum"] else so_astrea(e["busca"], ident), ident, fontes)
        for c in r["candidatos"]:
            c["atende"], c["digitado"] = bool(sistema(c["processo"])), c["processo"] == digitado
        K.gravar_json(pasta / "localizacao.json", r)
        if digitado:
            achou = any(c["digitado"] for c in r["candidatos"])
            if not r["candidatos"]:   # o número veio da pessoa: dá para consultar mesmo sem cadastro, dizendo que faltou a lista
                self._seguir(ident, etapa=DO_NAVEGADOR, processos=[digitado], candidatos=[],
                             ressalva_busca=f"Não achei esse número no {onde}, então não deu para listar os outros processos da pessoa. {r['motivo']}".strip())
                return
            if achou and len(r["candidatos"]) == 1:   # é o único processo dela: não há o que escolher
                self._seguir(ident, etapa=DO_NAVEGADOR, processos=[digitado], candidatos=r["candidatos"], ressalva_busca=r["ressalva"])
                return
            if not achou:
                r["candidatos"].insert(0, {"processo": digitado, "cliente": "", "parte_contraria": "", "tribunal": "", "situacao": "", "encontrado_em": [],
                                           "atende": True, "digitado": True})
        if r["estado"] == "nao-consegui":'''),
    ('''        if r["estado"] == "localizado":
            n = r["candidatos"][0]["processo"]
            try:
                self._conferir_numero(n)
            except ValueError as x:
                raise Falha(str(x)) from None
            self._seguir(ident, etapa=DO_NAVEGADOR, processos=[n], candidatos=r["candidatos"], ressalva_busca=r["ressalva"])
        else:
            self._seguir(ident, etapa="escolher", candidatos=r["candidatos"], ressalva_busca=r["ressalva"])
''', '''        # nada é baixado antes de a pessoa escolher, mesmo quando só apareceu um processo
        self._seguir(ident, etapa="escolher", candidatos=r["candidatos"], ressalva_busca=r["ressalva"])
'''),
    ('"escolher": "Há mais de um processo. Escolha qual é na aba Consultar"', '"escolher": "Achei os processos da pessoa. Escolha qual consultar na aba Consultar"'),
])
sub(R + 'claude.py', [
    ('def conferir_localizar(o: dict, ident: str) -> dict:', 'def conferir_localizar(o: dict, ident: str, ligados: list[str]) -> dict:\n    """\'ligados\' são os cadastros marcados em Configurações: o que veio só de um desligado não entra."""'),
    ('''            continue
        vistos[ns[0]] =''', '''            continue
        de = [x for x in (_t(x, 30).lower() for x in c.get("encontrado_em") or []) if x]
        onde = [x for x in de if x in ligados]
        if de and not onde:
            continue
        vistos[ns[0]] ='''),
    ('''"encontrado_em": [_t(x, 30) for x in c.get("encontrado_em") or [] if isinstance(x, str)][:4]}''', '''"encontrado_em": onde}'''),
    ('list(vistos.values())[:20]', 'list(vistos.values())[:60]'),
])
sub(R + 'skill/SKILL.md', [
    ('''O programa chama esta etapa quando a pessoa digitou o nome do cliente ou outra informação, sem o número do processo. O objetivo é só achar o número certo; não responder à pergunta ainda.''',
     '''O programa chama esta etapa quando a pessoa digitou o nome do cliente, o número de um processo ou outra informação. O objetivo é listar **todos os processos da pessoa**, para ela escolher na tela do ONO qual consultar. Não responder à pergunta ainda.'''),
    ('''A pasta contém `pedido.json`, com `busca` (o que a pessoa digitou) e `pergunta`, e pode''', '''A pasta contém `pedido.json`, com `busca` (o que a pessoa digitou), `numero` (preenchido quando ela digitou um número de processo) e `pergunta`, e pode'''),
    ('''1. Ler os dois arquivos. Se `candidatos_astrea.json` faltar ou trouxer `erro`, seguir só com o Infinitum e registrar isso em `ressalva`.
2. Se `usar_infinitum` for `true`, procurar no Infinitum, só com ferramentas de leitura: listar a organização, listar as OABs monitoradas e buscar nos processos de **cada** OAB pelo nome. Nunca criar, alterar, mover ou excluir nada.
''', '''1. Ler `pedido.json` e obedecer a `usar_infinitum` e `usar_astrea`, que são as caixas marcadas pela pessoa em Configurações. Cadastro em `false` não é consultado nem citado na resposta: foi escolha dela, não falha. Com `usar_astrea` igual a `true`, ler `candidatos_astrea.json`; se ele trouxer `erro`, registrar isso em `ressalva`.
2. Se `usar_infinitum` for `true`, procurar no Infinitum, só com ferramentas de leitura: listar a organização, listar as OABs monitoradas e buscar nos processos de **cada** OAB, com `limit` 100. Nunca criar, alterar, mover ou excluir nada.
   - **Com `numero` preenchido:** buscar primeiro o número, para saber de quem é o processo. Depois buscar de novo, em cada OAB, pelo nome completo dessa pessoa, para trazer todos os outros processos dela. O cliente é a parte que o escritório representa; se não der para saber qual das partes é, devolver só o processo do número e dizer isso em `ressalva`.
   - **Com nome:** buscar pelo nome e trazer todos os processos dela, inclusive os arquivados.
   - Se uma busca devolver 100 itens, a lista pode estar cortada: dizer isso em `ressalva`.
'''),
    ('''   - **Um só processo**, com o nome completo do cliente batendo: devolver `localizado`.
''', '''   - **Um só processo**, com o nome completo do cliente batendo: devolver `localizado`. Antes, conferir se todas as OABs foram consultadas.
'''),
    ('`escolher` (até 20)', '`escolher` (até 60)'),
])
sub(B + 'ono.js', [
    ('''  estado('#e-busca', E.config.usar_infinitum || a.total, a.total ? `${a.total} processos do Astrea` : E.config.usar_infinitum ? 'Infinitum' : 'nenhum ligado');
''', '''  const cf = E.config, onde = [cf.usar_infinitum && 'Infinitum', cf.usar_astrea && (a.total ? `Astrea (${a.total} processos)` : 'Astrea, falta a lista')].filter(Boolean);
  estado('#e-busca', cf.usar_infinitum || (cf.usar_astrea && a.total), onde.join(' e ') || 'nenhum, só pelo número');
'''),
    ('''i.addEventListener('change', () => fazer(i, 'config', {[i.dataset.liga]: i.checked})));''', '''i.addEventListener('change', async () => {
  const v = i.checked; i.checked = await fazer(i, 'config', {[i.dataset.liga]: v}, v ? 'Ligado.' : 'Desligado.') ? v : !v;   // se não guardou, a caixa volta
}));'''),
    ('''h('strong', {}, c.cliente || 'Cliente sem nome no cadastro')''', '''h('strong', {}, c.cliente || (c.digitado ? 'O número que você digitou' : 'Cliente sem nome no cadastro'))'''),
    ('''[c.parte_contraria && 'x ' + c.parte_contraria, c.tribunal, c.situacao, c.encontrado_em.length''', '''[c.digitado && c.cliente && 'o que você digitou', c.parte_contraria && 'x ' + c.parte_contraria, c.tribunal, c.situacao, c.encontrado_em.length'''),
    ('''        botao('Usar este', 'escolher', {id: p.id, processo: c.processo}))))));
    const vivos = ordem.filter(c => seloDoCadastro(c.situacao) !== 'Arquivado').length;''', '''        c.atende === false ? h('span', {class: 'c pq'}, 'O ONO ainda não baixa deste tribunal') : botao('Usar este', 'escolher', {id: p.id, processo: c.processo}))))));
    const vivos = ordem.filter(c => seloDoCadastro(c.situacao) !== 'Arquivado' && c.atende !== false).length;'''),
    ('''const nomes = new Set(p.candidatos.map(c => nomeSimples(c.cliente))), ordem = [...p.candidatos].sort((a, b) => (''', '''const nomes = new Set(p.candidatos.map(c => nomeSimples(c.cliente)).filter(Boolean)), ordem = [...p.candidatos].sort((a, b) => !!b.digitado - !!a.digitado || ('''),
])
for f in (R + '__init__.py', '/tmp/ono_v1/LEIA-ME.txt'):
    s = open(f, encoding='utf-8', newline='').read(); assert '1.3.0' in s; open(f, 'w', encoding='utf-8', newline='').write(s.replace('1.3.0', '1.4.0'))
