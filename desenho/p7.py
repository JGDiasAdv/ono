"""1.1.0, parte de dentro: linha do tempo do processo, resposta em blocos e consulta de todos os processos do cliente."""
import glob
import json
import re

R = '/tmp/ono_v1/'


def sub(f, pares):
    s = open(f, encoding='utf-8').read()
    for a, b in pares:
        assert s.count(a) == 1, (f, s.count(a), a[:90])
        s = s.replace(a, b)
    open(f, 'w', encoding='utf-8').write(s)


proto = open(glob.glob('/mnt/user-data/uploads/3bcff761*')[0], encoding='utf-8').read()
bloco = proto[proto.index('const S={'):proto.index('// de quem depende')]
SIT = re.findall(r'^(\w+):\["(\w+)","([^"]+)"', bloco.replace('const S={\n', ''), re.M)
assert len(SIT) == 34, len(SIT)

open(R + 'ono/linha.py', 'w', encoding='utf-8').write('''"""Linha do tempo do processo trabalhista: confere o que o Claude leu nos autos antes de ir para a tela.

As 34 situações, os textos e a ordem das etapas vêm do protótipo do escritório (22/12/2026); os textos ficam em interface/linha.js.
"""
from __future__ import annotations

import datetime as dt
import re

SITUACOES = {
''' + ''.join(f'    "{c}": "{n}",\n' for c, _, n in SIT) + '''}
AUDIENCIA = ("indef", "una", "frac", "conv")
MOMENTO = ("indef", "antes", "depois")
RECUPERACAO = ("nao", "sim", "parte", "conferir")
PERICIAS = ("med", "erg", "ins", "pic")
_TRABALHISTA = re.compile(r"\\.5\\.\\d\\d\\.")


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
''')

sub(R + 'ono/claude.py', [
    ('from . import caminhos as K\n', 'from . import caminhos as K\nfrom . import linha\n'),
    ('    ressalva = _t(o.get("ressalva"), 3000)\n    if o["estado"] == "respondido"', '''    secoes = [{"titulo": _t(s.get("titulo"), 80),
               "itens": [{"rotulo": _t(i.get("rotulo"), 80), "texto": _t(i.get("texto"), 2000), "fonte": _t(i.get("fonte"), 200)}
                         for i in s.get("itens") or [] if isinstance(i, dict) and _t(i.get("texto"), 2000)][:40]}
              for s in o.get("secoes") or [] if isinstance(s, dict)][:12]
    ressalva = _t(o.get("ressalva"), 3000)
    if o["estado"] == "respondido"'''),
    ('"resposta": resposta, "fontes": fontes,\n', '"resposta": resposta, "fontes": fontes,\n            "secoes": [s for s in secoes if s["titulo"] and s["itens"]], "linhas": linha.conferir(o.get("linhas"), processos),\n'),
])

sub(R + 'ono/pedidos.py', [
    ('''            if not e or e["etapa"] != "escolher" or numero not in''', '''            if e and e["etapa"] == "escolher" and numero == "todos":
                ns = [c["processo"] for c in e.get("candidatos") or [] if K.cnj_valido(c["processo"]) and sistema(c["processo"]) and not arquivado(c.get("situacao"))][:MAX_DE_UMA_VEZ]
                if not ns or len({simples(c.get("cliente") or "") for c in e["candidatos"]}) > 1:
                    raise ValueError("Escolha um processo por vez.")
                self.mudar(ident, processos=ns, etapa=DO_NAVEGADOR, tentativas=0)
                return
            if not e or e["etapa"] != "escolher" or numero not in'''),
    ('FIM_AO_VIVO = {', '''MAX_DE_UMA_VEZ = 5   # processos baixados inteiros em um só pedido


def arquivado(situacao: str | None) -> bool:
    """Pelo status do cadastro. Arquivamento provisório não é fim do processo."""
    s = simples(situacao or "")
    return bool(re.search(r"arquivad|encerrad|extint|baixad", s)) and "provis" not in s


FIM_AO_VIVO = {'''),
    ('''            consultas.append(self.pesquisar(n, e["tipo"], e["dias"], pasta, falar))
''', '''            try:
                consultas.append(self.pesquisar(n, e["tipo"], e["dias"], pasta, falar))
            except Falha as x:   # com vários processos, um que falha não derruba os outros, mas aparece como não consultado
                if len(e["processos"]) == 1 or x.acao == "acessos":
                    raise
                consultas.append({"processo": n, "tipo": e["tipo"], "consultado_em": agora(), "situacao": "falhou", "motivo": str(x)})
'''),
    ('''        K.gravar_json(pasta / "resultado.json", {"formato"''', '''        if all(c["situacao"] == "falhou" for c in consultas):
            raise Falha("Não consegui consultar nenhum dos processos. " + consultas[0]["motivo"], "repetir")
        K.gravar_json(pasta / "resultado.json", {"formato"'''),
    ('''        r["pdfs"] = list(''', '''        r["consultas"] = {c["processo"]: {"em": c["consultado_em"], "falhou": c.get("motivo", "") if c["situacao"] == "falhou" else ""} for c in consultas}
        r["pdfs"] = list('''),
    ('''    def dispensar(self''', '''    def corrigir_linha(self, ident: str, processo: str, situacao: str) -> None:
        with self.trava:
            e = self.pedidos.get(ident)
            r = json.loads(json.dumps((e or {}).get("resposta") or {}))
            linha.corrigir(r.get("linhas") or [], processo, situacao)
            K.gravar_json(self.pasta(ident) / "resposta.json", r)
            self.mudar(ident, resposta=r)

    def dispensar(self'''),
    ('from . import claude\n', 'from . import claude\nfrom . import linha\n'),
])
s = open(R + 'ono/pedidos.py', encoding='utf-8').read()
if '\nimport json\n' not in s:
    s = s.replace('import datetime as dt\n', 'import datetime as dt\nimport json\n', 1)
    open(R + 'ono/pedidos.py', 'w', encoding='utf-8').write(s)
sub(R + 'ono/painel.py', [('        elif nome == "cancelar":\n', '        elif nome == "linha":\n            self.fila.corrigir_linha(str(d.get("id")), str(d.get("processo")), str(d.get("situacao")))\n        elif nome == "cancelar":\n')])

tabela = '\n'.join(f'| `{c}` | {n} |' for c, _, n in SIT)
sub(R + 'ono/skill/SKILL.md', [
    ('''  "estado": "respondido", "resposta": "texto curto e claro",
''', '''  "estado": "respondido", "resposta": "a resposta direta, em até 3 frases",
  "secoes": [{ "titulo": "Decisões", "itens": [{ "rotulo": "Sentença", "texto": "", "fonte": "Sentença, Id abc123, 12/03/2025, folha 210" }] }],
  "linhas": [{ "processo": "0000000-00.0000.5.00.0000", "empresa": "", "suspenso": false,
    "audiencia": "indef", "pericia": null, "momento": "indef", "recuperacao": "nao",
    "historico": [{ "data": "2025-08-12", "situacao": "prot", "marcada": "", "documento": "Petição inicial" }] }],
'''),
    ('''`estado` aceita três valores:
''', '''### Como escrever para a tela

Quem lê precisa entender na primeira leitura. Muitos detalhes, mas cada um no seu lugar:

- `resposta`: só a resposta direta à pergunta, em até 3 frases curtas, sem título, lista ou número do processo. Todo o resto vai em `secoes`.
- `secoes`: os detalhes, separados por assunto, na ordem que ajuda a ler. Usar só as que têm conteúdo, entre: Situação atual, Partes e pedidos, Audiências, Perícia, Decisões, Recursos, Valores, Prazos, Últimas movimentações e O que falta.
- Cada item trata de uma coisa só: `rotulo` de até 4 palavras, `texto` de 1 ou 2 frases e `fonte` com documento, Id, data e folha. Nunca juntar vários fatos num parágrafo, nem repetir a mesma informação em duas seções.
- Datas em DD/MM/AAAA. Sem juridiquês quando houver palavra comum. Sem travessão e sem Markdown em `secoes`.
- Mais de um processo: começar cada `rotulo` pela parte contrária, para não misturar.

### Linha do tempo

Preencher `linhas` com um item para cada processo **trabalhista** consultado (número com `.5.`), qualquer que seja a pergunta. Para os outros ramos, omitir.

- `historico`: uma entrada por mudança de situação, da mais antiga à mais nova, com a data em que ocorreu (`AAAA-MM-DD`) e o documento de onde saiu. A última é a situação de hoje. O processo pode voltar de etapa.
- `marcada`: só para audiência, perícia, julgamento ou sentença com dia certo, em `AAAA-MM-DDTHH:MM`. Sem hora no documento, só o dia.
- Não supor. Sem documento que prove a situação ou a data, deixar a entrada de fora e dizer isso em `ressalva`. Documento que só diz "tomar ciência" não muda a situação.
- `suspenso`: `true` se houver decisão de suspensão ou sobrestamento em vigor.
- `audiencia`: `una`, `frac` (inicial e depois instrução), `conv` (una que o juiz dividiu) ou `indef`.
- `pericia`: lista com `med`, `erg`, `ins` e `pic` (médica, ergonômica, insalubridade e periculosidade); `[]` se os pedidos não envolvem perícia; `null` se não está definido. `momento`: `antes`, `depois` (da audiência com testemunhas) ou `indef`. O resultado de perícia médica é dado de saúde: não entra na linha.
- `recuperacao`: `nao`, `sim` (todo o crédito), `parte` ou `conferir`. Cervejaria Petrópolis: `conferir`, salvo se os autos já resolveram; a recuperação foi pedida em 27/03/2023 e o trabalho posterior fica fora dela.

| `situacao` | O que é |
| --- | --- |
''' + tabela + '''

`arqp` é arquivamento provisório, que não encerra o processo. `sdat` só quando o juiz marcou o dia da sentença.

`estado` aceita três valores:
'''),
    ('| `autos\\<numero>\\indice.md` |', '| `autos\\<numero>\\indice.md` |') if False else ('Se `resultado.json` trouxer mais de uma consulta, a última é a mais nova.', 'Se `resultado.json` trouxer mais de uma consulta do mesmo processo, a última é a mais nova. Consulta com `situacao` igual a `falhou`: aquele processo não foi lido; dizer isso em `ressalva` e não falar da etapa dele.'),
])

# ---- testes
sub(R + 'testes/apoio/claude_falso.py', [('          "fontes": [{', '          "secoes": cfg.get("secoes", []), "linhas": cfg.get("linhas", []),\n          "fontes": [{')])
s = open(R + 'testes/test_ono.py', encoding='utf-8').read()
s = s.replace('''def qr(texto, escala=6):''', '''def test_linha_do_tempo_so_aceita_o_que_foi_lido():
    from ono import linha as L
    assert len(L.SITUACOES) == 34
    js = (K.INTERFACE / "linha.js").read_text(encoding="utf-8"); assert all(f'{c}:["' in js for c in L.SITUACOES)   # a tela tem texto para todas
    assert all(f"| `{c}` |" in (K.CODIGO_MOTOR.parent / "skill" / "SKILL.md").read_text(encoding="utf-8") for c in L.SITUACOES)
    h = [{"data": "2025-10-07", "situacao": "audm", "marcada": "2025-10-21T09:00"}, {"data": "2025-08-12", "situacao": "prot"},
         {"data": "2999-01-01", "situacao": "sent"}, {"data": "2025-11-01", "situacao": "inventada"}, {"data": "ontem", "situacao": "sent"}]
    r = L.conferir([{"processo": N1, "historico": h, "audiencia": "xx", "pericia": ["med", "zz"], "recuperacao": 7}, {"processo": cnj(77), "historico": h}], [N1])
    assert len(r) == 1 and [e["situacao"] for e in r[0]["historico"]] == ["prot", "audm"] and r[0]["audiencia"] == "indef" and r[0]["pericia"] == ["med"] and r[0]["recuperacao"] == "nao"
    assert L.conferir([{"processo": N1, "historico": h[2:]}], [N1]) == [] and L.conferir("x", [N1]) == []
    civel = cnj(5, j=8, tr=26); assert L.conferir([{"processo": civel, "historico": h}], [civel]) == []   # a linha é só do trabalhista
    L.corrigir(r, N1, "concl"); assert r[0]["historico"][-1]["situacao"] == "concl" and r[0]["historico"][-1]["marcada"] == "" and r[0]["confirmada"]
    with pytest.raises(ValueError): L.corrigir(r, N1, "inventada")


def test_todos_os_processos_do_cliente(p):
    """Arquivado não é baixado, processo que falha aparece como não consultado e homônimos nunca são misturados."""
    n9 = cnj(9); cand = lambda n, c="Maria Silva", s="": {"processo": n, "cliente": c, "situacao": s, "encontrado_em": ["infinitum"]}
    lin = [{"processo": N1, "empresa": "Empresa A", "historico": [{"data": "2025-01-10", "situacao": "prot"}, {"data": "2025-02-10", "situacao": "concl"}]}]
    json.dump({"localizar": {"estado": "escolher", "candidatos": [cand(N1), cand(n9, s="Arquivado")]}, "linhas": lin,
               "secoes": [{"titulo": "Decisões", "itens": [{"rotulo": "Sentença", "texto": "Ainda não saiu.", "fonte": "Ata"}]}, {"titulo": "Vazia", "itens": []}]}, open(DADOS / "claude.json", "w"))
    i = p.fila.criar("Maria Silva", "status")["id"]; assert esperar(p, i, FIM)["etapa"] == "escolher"
    p.fila.escolher(i, "todos"); e = esperar(p, i, ("pronto", "falhou")); assert e["etapa"] == "pronto" and e["processos"] == [N1], e
    r = e["resposta"]; assert [s["titulo"] for s in r["secoes"]] == ["Decisões"] and r["linhas"][0]["historico"][-1]["situacao"] == "concl" and r["consultas"][N1]["falhou"] == ""
    p.acao("linha", {"id": i, "processo": N1, "situacao": "sent"}); assert p.fila.pedidos[i]["resposta"]["linhas"][0]["historico"][-1]["situacao"] == "sent"
    json.dump({"localizar": {"estado": "escolher", "candidatos": [cand(N1), cand(N2, "Maria Silva Souza")]}}, open(DADOS / "claude.json", "w"))
    i = p.fila.criar("Maria Silva", "status")["id"]; assert esperar(p, i, FIM)["etapa"] == "escolher"
    with pytest.raises(ValueError): p.fila.escolher(i, "todos")
    p.fila.cancelar(i)


def qr(texto, escala=6):''')
open(R + 'testes/test_ono.py', 'w', encoding='utf-8').write(s)

# ---- os textos e as contas da linha vêm do protótipo, sem mudar nada do que o escritório escreveu
dados = proto[proto.index('const S={'):proto.index('// ordem importa')]
uteis = proto[proto.index('const z=n'):proto.index('const dataDe')]
junta = re.search(r'^const junta=.*$', proto, re.M)[0]
norm = re.search(r'^const norm=.*$', proto, re.M)[0]
meio = proto[proto.index('const petro=x'):proto.index('function lista()')]
av = proto[proto.index('function avisos(x)'):proto.index('function tela()')]
meio = meio.replace('const idx=x=>', 'const idx=x=>')
js = '''/* Linha do tempo do processo trabalhista. Situações, textos, caminho e mensagens ao cliente: protótipo do escritório, de 22/12/2026.
   x = {n: cliente, p: número, e: empresa, aud, per, pm, rj, susp, c: conferido em, h: [[data, situação, marcada]]}
   Quem usa: ono.js, por Linha.vista(x), Linha.mensagem(x, todos, pergunta) e Linha.avisos(x). */
const Linha = (() => {
''' + dados + norm + '\n' + uteis + junta + '''
let P=[],perg="fase";
const seus=x=>P.length?P:[x];
const etiq=x=>{const s=x.h.at(-1)[1];return S[s][0]==="fim"?"Arquivado":s==="arqp"||x.susp?"Parado":""};
''' + meio + av + '''
const CURTO={ins:"Instrução",aud:"Audiência",per:"Perícia",cheq:"“Cheque”"},DOR=["trt","tst"];
function vista(x){const v=visitas(x.h),u=v.at(-1),[d,s,comp]=x.h.at(-1),q=S[s],C=caminho(x),pos=C.findIndex(c=>c[0]===u.f),fim=q[0]==="fim";
return{selo:etiq(x)||"Em andamento",situacao:q[1],texto:txt(q[3],x),quem:q[2],proximo:txt(q[4],x),marcada:comp?quandoS(comp,s):"",
ha:fim?"":"Nesta situação há "+dur(d,hoje()),dep:comp&&comp.slice(0,10)>=hoje()?"":DEP[s]||"",
pontos:C.map(([f,n,det,tal],i)=>{const w=v.findLast(y=>y.f===f);return{nome:CURTO[f]||NOME[f],dica:[n,det].filter(Boolean).join(": "),
tipo:i===pos?"atual":i<pos?(w?"feita":"pulada"):w?"voltou":tal?"talvez":"falta",
data:i===pos?(fim?br(u.a):"desde "+br(u.a)):w?br(w.a):DOR.includes(f)&&i>pos?"se houver":""}})}}
function mensagem(x,todos,pergunta){P=todos||[];perg=pergunta||"fase";const t=resposta(x);P=[];return t}
const alertas=x=>{P=[];perg="fase";const s=x.h.at(-1)[1],a=avisos(x);
if(/^(laudo|escl|sent|sdat|acord|acordo)$/.test(s))a.unshift("Avise o advogado responsável antes de responder ao cliente.");return a};
const PERGUNTAS=[["fase","Como está meu processo?"],["aud","Quantas audiências?"],["per","Vai ter perícia?"],["rec","E se houver recurso?"],["prazo","Tem prazo para a decisão?"],["val","Quando vou receber?"],["print","Mandou um print"]];
return{vista,mensagem,avisos:alertas,PERGUNTAS,SITUACOES:Object.entries(S).map(([k,q])=>[k,q[1],NOME[q[0]]])};
})();
'''
js = js.replace('const quandoS=(c,s)=>s==="sdat"?', 'const quandoS=(c,s)=>s==="sdat"||c.length<11?').replace('const quando=c=>br(c.slice(0,10))+" às "', 'const quando=c=>c.length<11?br(c):br(c.slice(0,10))+" às "')
open(R + 'ono/interface/linha.js', 'w', encoding='utf-8').write(js)
sub('/tmp/ono/interface_107/index.html', [('<script src="ono.js"></script>', '<script src="linha.js"></script>\n<script src="ono.js"></script>')])
for f in ('ono/__init__.py', 'LEIA-ME.txt'):
    b = open(R + f, 'rb').read()
    open(R + f, 'wb').write(b.replace(b'1.0.15', b'1.1.0'))
json.dump([c for c, _, _ in SIT], open('/tmp/ono/n/sit.json', 'w'))
