import liz_viva as L
from playwright.sync_api import sync_playwright
p = L.proc
p.update(fonte='ONO', consultado='2026-12-22T14:20:00', detalhe='Último movimento: conclusos para sentença (24/11/2026, 1º grau).', fonte_status='Infinitum',
  explica='As provas foram encerradas e o processo está com o juiz para a sentença.',
  linha=[{'etapa':'prot','desde':'2025-08-12'},{'etapa':'aud','desde':'2025-10-07'},{'etapa':'per','desde':'2026-02-10'},{'etapa':'ins','desde':'2026-09-15'},{'etapa':'sen','desde':'2026-11-24'}])
L.E['chamados'] = [L.E['chamados'][0]]
c = L.E['chamados'][0]
c.update(motivo='Pergunta sobre o processo', resumo='O cliente perguntou em que pé está o processo e se já existe data para a sentença.', conversa='CLIENTE EXEMPLO X EMPRESA EXEMPLO A',
  sugestao='Boa tarde! O seu processo está com o juiz, que vai dar a sentença. Ainda não há data marcada para isso.')
with sync_playwright() as pw:
    g = L.abrir(pw, 1180, 900)
    g.wait_for_timeout(500)
    g.locator('.lista>.cd').first.screenshot(path='/tmp/ono/n/card_ono.png')
