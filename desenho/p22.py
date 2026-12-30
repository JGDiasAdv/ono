exec(open('/tmp/ono/n/p20.py').read().split("R, B =")[0])
sub('/tmp/ono_v1/testes/test_design.py', [('''    from test_ono import C
    tela.evaluate("ir('config')"); est =''', '''    fora, url = tela, tela.url; tela = fora.context.browser.new_page()   # página nova: a dos outros testes não se atualiza
    tela.goto(url); tela.wait_for_selector("#abas .on"); tela.evaluate("revelar(true)"); tela.wait_for_function("!document.body.classList.contains('abrindo')")
    tela.evaluate("ir('config')"); est ='''),
    ('''assert tela.is_checked("#u-astrea"); tela.unroute("**/api/config")''', '''assert tela.is_checked("#u-astrea"); tela.close()''')])
sub('/tmp/ono_v1/testes/test_ono.py', [
    ('''    (DADOS / "bloquear").touch()
    i =''', '''    (DADOS / "bloquear").touch(); resp(localizar={"estado": "localizado", "candidatos": [{"processo": N2, "cliente": "B"}]})
    i ='''),
    ('''and "sem login" in e["motivo"] and e["parou_em"] == "responder"''', '''and "sem login" in e["motivo"] and e["parou_em"] == "localizar"   # avisa antes de baixar'''),
])
