exec(open('/tmp/ono/n/p2.py').read().split("R='/tmp")[0])
B='/tmp/ono/interface_107/'
sub(B+'ono.css',[('minmax(0,1.1fr) minmax(0,1.6fr) auto;gap:0','minmax(0,1.1fr) minmax(0,1.3fr) minmax(0,1fr);gap:0'),
('@keyframes av-desce{0%{transform:translateY(-28px);opacity:0}25%,70%{transform:none;opacity:1}100%{transform:translateY(28px);opacity:0}}','@keyframes av-desce{0%{transform:translateY(-28px);opacity:.15}25%,70%{transform:none;opacity:1}100%{transform:translateY(28px);opacity:.15}}'),
('.av.grande :is(','.av.grande .av-jan{width:min(100%,calc((100vh - 280px)*1280/860));justify-self:center}.av.grande :is('),
('.terminal{height:224px;','form .par{gap:0 calc(2*var(--e))}\n.terminal{height:234px;')])
sub(B+'ono.js',[("const linha = (x, cl) =>","let sobre = ''; const linha = (x, cl) => { const s = x.sobre !== sobre && x.sobre; sobre = x.sobre; return"),
("x.texto, x.sobre && h('span', {class: 'cv'}, ' · ' + x.sobre)));","x.texto, s && h('span', {class: 'cv'}, ' · ' + s))); };   // o assunto só aparece quando muda")])
T='/tmp/ono_v1/testes/'
sub(T+'test_design.py',[('ABAS = ["consultar", "rotinas", ','ABAS = ["consultar", "rotinas", "aovivo", ')])
sub(T+'test_navegador.py',[('assert not g.is_visible("#trib")','g.evaluate("document.activeElement.blur()")'),('g.wait_for_selector("#trib", state="hidden", timeout=10000)','g.wait_for_selector("#av.calma", timeout=10000); assert g.evaluate("aba") == "aovivo" and "Abrindo o navegador" in g.inner_text("#av-term")')])
s=open(T+'test_ono.py',encoding='utf-8').read()
s=s.replace('''def test_todo_eproc_tem''','''def test_pauta_baixa_para_a_pasta_downloads(p, monkeypatch):
    """O botão ao lado de Buscar pauta copia a planilha para Downloads, sem trocar nada que já esteja lá."""
    from pathlib import Path
    d = K.BASE / "Downloads"; monkeypatch.setenv("ONO_DOWNLOADS", str(d)); d.mkdir(exist_ok=True)
    f = Path(C.ler()["pasta_pautas"]) / "Pauta de teste.xlsx"; f.parent.mkdir(parents=True, exist_ok=True); f.write_bytes(b"nova")
    (d / f.name).write_bytes(b"outro arquivo da pessoa")
    r = Path(p.acao("baixar", {"arquivo": str(f)})["arquivo"])
    assert r == d / "Pauta de teste (2).xlsx" and r.read_bytes() == b"nova" and (d / f.name).read_bytes() == b"outro arquivo da pessoa"
    assert p.acao("baixar", {"arquivo": str(f)})["arquivo"] == str(r) and len(list(d.iterdir())) == 2   # clicar de novo não repete
    for ruim in (str(K.BASE / "configuracao.ini"), "/etc/passwd", str(f.parent), str(f.parent / "nao-existe.xlsx")):
        with pytest.raises(ValueError): p.acao("baixar", {"arquivo": ruim})


def test_ao_vivo_fala_portugues():
    from ono.aovivo import Vivo, traduzir
    for tecnica in ("N: 1g: ids [77] (HTTP 200)", "  goto 1g: TimeoutError", 'N: 1g: resposta dadosbasicos: {"id": 7}', "playwright._impl._errors.TimeoutError: x", "  (aviso no login: Error)"):
        assert traduzir(tecnica) is None, tecnica
    v = Vivo(); v.assunto["navegador"] = "Maria"
    assert v.motor("TRT-6: entrando...") == "TRT-6: entrando"
    for i in (20, 40): v.motor(f"X: 1g: baixando documento {i} de 80")
    a = v.ver(); assert len(a["ativas"]) == 1 and a["ativas"][0]["parte"] == .5 and a["ativas"][0]["cena"] == "docs" and a["ativas"][0]["sobre"] == "Maria"
    assert [r["texto"] for r in a["recentes"]] == ["TRT-6: entrando"]
    v.motor(r"=== Pronto: 3 audiências. Planilha: C:\\x\\y.xlsx"); assert v.ver()["ativas"][0]["texto"] == "Pronto: 3 audiências."
    v.acabou("navegador"); assert not v.ver()["ativas"]


def test_todo_eproc_tem''')
open(T+'test_ono.py','w',encoding='utf-8').write(s)
