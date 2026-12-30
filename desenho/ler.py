"""Fotos da leitura do processo, com dados fictícios."""
import json
import os
import sys
import threading
sys.path.insert(0, '/tmp/ono_v1/testes')
sys.path.insert(0, '/tmp/ono_v1')
import test_ono as T
from ono import caminhos as K, claude, configuracao as C, painel
from playwright.sync_api import sync_playwright

C.salvar({"cpf": T.CPF})
C.guardar_senha("x")
n = [T.cnj(i) for i in (1, 8, 9)]
fed = T.cnj(3, j=4, tr=5)
H = lambda *a: [dict(zip(("data", "situacao", "marcada"), e)) for e in a]
bruto = {"id": "ex1", "acao": "responder", "estado": "respondido", "revisar_advogado": True,
         "resposta": "O processo está com o juiz para a sentença desde 24/11/2026. As provas já foram encerradas e não há prazo aberto para o nosso cliente.",
         "secoes": [
             {"titulo": "Partes e pedidos", "itens": [{"rotulo": "Autora", "texto": "Ana Souza, operadora de produção de 2019 a 2025.", "fonte": "Petição inicial, Id a1b2c3, 12/08/2025, folha 2"},
                                                      {"rotulo": "Pedidos", "texto": "Adicional de insalubridade, indenização por doença do trabalho e horas extras.", "fonte": "Petição inicial, Id a1b2c3, folhas 14 a 18"}]},
             {"titulo": "Perícia", "itens": [{"rotulo": "Resultado", "texto": "O perito respondeu aos quesitos e o laudo foi juntado. O escritório se manifestou dentro do prazo.", "fonte": "Laudo, Id d4e5f6, 06/05/2026, folha 210"}]},
             {"titulo": "O que falta", "itens": [{"rotulo": "Sentença", "texto": "Depende só do juiz. Não há data marcada na ata.", "fonte": "Ata de audiência, Id 77aa88, 24/11/2026, folha 260"},
                                                 {"rotulo": "Depois dela", "texto": "Qualquer das partes pode recorrer ao TRT da 6ª Região."}]}],
         "linhas": [{"processo": n[0], "empresa": "Empresa Exemplo A", "audiencia": "conv", "pericia": ["med", "erg"], "momento": "antes", "recuperacao": "nao",
                     "historico": H(("2025-08-12", "prot"), ("2025-10-07", "audm"), ("2026-02-10", "perm"), ("2026-05-06", "laudo"), ("2026-11-24", "concl"))},
                    {"processo": n[1], "empresa": "Empresa Exemplo G", "audiencia": "una", "pericia": [], "recuperacao": "nao",
                     "historico": H(("2023-03-02", "prot"), ("2023-06-05", "audm"), ("2024-01-10", "sent"), ("2024-02-10", "rotrt"), ("2026-12-02", "pauta", "2027-02-10T09:00"))}],
         "fontes": [{"documento": "Ata de audiência", "id": "77aa88", "data": "24/11/2026", "folha": "260"}]}
r = claude.conferir_resposta(bruto, "ex1", n[:2], True)
r.update(consultadoEm="2026-12-22T12:40:00", pdfs=["x.pdf"], consultas={x: {"em": "2026-12-22T12:40:00", "falhou": ""} for x in n[:2]})
cand = lambda x, e, s, c="Ana Souza": {"processo": x, "cliente": c, "parte_contraria": e, "tribunal": "", "situacao": s, "encontrado_em": ["infinitum"]}
cands = [cand(n[0], "Empresa Exemplo A", "Ativo"), cand(n[1], "Empresa Exemplo G", ""), cand(fed, "INSS", "Ativo"), cand(n[2], "Empresa Exemplo H", "Arquivado")]
base = {"origem": "pessoa", "busca": "Ana Souza", "pergunta": "Qual é o status atual do processo?", "tipo": "autos", "dias": 120, "buscas_restantes": 2, "tentativas": 0, "andamento": "", "ressalva_busca": ""}
x = painel.Painel()
x.conferir_claude = lambda: None
antiga = {**r, "secoes": [], "linhas": [], "resposta": "**Situação atual**\n\nO processo está em fase de sentença.\n\n### Decisões\n- Tutela negada em 02/03/2025\n- Laudo juntado em 06/05/2026\n\n### Próximo passo\nAguardar a sentença."}
for i, extra in {"ex1": {"etapa": "pronto", "processos": n[:2], "resposta": r, "candidatos": cands, "criado": "2026-12-22T12:40:00"},
                 "ex2": {"etapa": "escolher", "processos": [], "candidatos": cands, "criado": "2026-12-22T12:30:00"},
                 "ex3": {"etapa": "pronto", "processos": [n[0]], "resposta": antiga, "candidatos": [], "criado": "2026-12-22T11:30:00", "busca": n[0]}}.items():
    x.fila.pedidos[i] = {"id": i, **base, **extra}
    x.fila.pasta(i).mkdir(parents=True, exist_ok=True)
    K.gravar_json(x.fila.pasta(i) / "estado.json", x.fila.pedidos[i])
s = x.servidor(0)
threading.Thread(target=s.serve_forever, daemon=True).start()
with sync_playwright() as pw:
    b = pw.chromium.launch(channel="chrome")
    g = b.new_context(reduced_motion='reduce', viewport={"width": 840, "height": 762}).new_page()
    er = []
    g.on("pageerror", lambda e: er.append(str(e)))
    g.goto(f"http://127.0.0.1:{s.server_address[1]}/")
    g.wait_for_timeout(600)
    g.evaluate("ir('consultar'); abertos.add('ex1')")
    g.evaluate("desenhar(true)")
    g.screenshot(path='/tmp/ono/n/l0.png')
    g.evaluate("ir('config')"); g.wait_for_timeout(200); g.locator('#e-busca').scroll_into_view_if_needed(); g.screenshot(path='/tmp/ono/n/cfg.png'); g.evaluate("ir('consultar')"); g.evaluate('desenhar(true)')
    for k in range(1, 4):
        g.evaluate(f"$('#tela').scrollTo(0, {k * 700})"); g.screenshot(path=f'/tmp/ono/n/l{k}.png')
    g.locator('article[data-id=ex1] textarea').fill('meu texto')
    g.wait_for_timeout(2300)
    print('texto mantido', g.evaluate("document.activeElement.tagName + ' ' + document.activeElement.value"))
    print(g.evaluate("document.querySelector('[data-id=ex1] textarea').value")[:120])
    g.evaluate("$('#tela').scrollTo(0,0);aplicarTema('jg-escuro');mostrarTema()")
    g.set_viewport_size({'width': 1280, 'height': 800}); g.wait_for_timeout(300); g.screenshot(path='/tmp/ono/n/l5.png')
    g.evaluate("aplicarTema('editorial-claro');mostrarTema();abertos.add('ex3');desenhar(true)")
    g.locator('[data-id=ex3]').first.scroll_into_view_if_needed(); g.screenshot(path='/tmp/ono/n/l6.png')
    g.set_viewport_size({'width': 420, 'height': 800}); g.evaluate("$('#tela').scrollTo(0,500)")
    g.wait_for_timeout(200); g.screenshot(path='/tmp/ono/n/l7.png')
    print('vaza', g.evaluate("document.documentElement.scrollWidth"), er)
    b.close()
os._exit(0)
