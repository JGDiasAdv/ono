import os, sys, threading
sys.path[:0] = ['/tmp/ono_v1/testes', '/tmp/ono_v1']
import test_ono as T
from ono import painel, configuracao as C
from PIL import Image
from playwright.sync_api import sync_playwright
C.salvar({"cpf": T.CPF}); C.guardar_senha("x")
P = painel.Painel(); tr = P.tribunais; h = '2026-12-22T'
for i in tr.sites:
    tr.estado[i] = {"estado": "ok", "diz": "", "desde": h + '16:20:00', "em": h + '16:40:00'}
tr.estado['TRT24'].update(estado='manutencao', diz='Sistema em manutenção para atualização de versão. Previsão de retorno: 22/12, às 20h.')
tr.estado['TJMG-1G'].update(estado='fora', diz='o site respondeu com o erro 503')
tr.estado['TRT15'].update(estado='fora', diz='o site não respondeu')
for n in (1, 2, 3, 9):
    tr.estado[f'TRT{n}'].update(estado='recusa')
tr.ultima = h + '16:40:00'
i = P.fila.criar(T.cnj(77, tr=24), 'Qual é o status atual do processo?', 'skill')['id']
P.fila.mudar(i, espera={"sites": ["TRT24"], "desde": h, "texto": "TRT-24 em manutenção"}, busca='Fulana de Tal')
s = P.servidor(0)
threading.Thread(target=s.serve_forever, daemon=True).start()
with sync_playwright() as pw:
    b = pw.chromium.launch(channel='chrome'); er = []; o = Image.new('RGB', (840 * 3, 762))
    for c, (t, aba) in enumerate((('', 'tribunais'), ('editorial-claro', 'tribunais'), ('jg-escuro', 'consultar'))):
        g = b.new_page(viewport={'width': 840, 'height': 762}); g.on('pageerror', lambda e: er.append(str(e)))
        g.goto(f"http://127.0.0.1:{s.server_address[1]}/"); g.wait_for_selector('#abas .on')
        g.evaluate(f"revelar(true); aplicarTema('{t}'); ir('{aba}')"); g.wait_for_timeout(700)
        print(g.evaluate("[$('#abas').scrollWidth, $('#abas').clientWidth, $$('#abas button').map(b => b.offsetWidth).join()]"))
        g.screenshot(path=f'/tmp/ono/n/t{c}.png'); o.paste(Image.open(f'/tmp/ono/n/t{c}.png'), (840 * c, 0))
    o.save('/tmp/ono/n/trib.png'); print(er)
os._exit(0)
