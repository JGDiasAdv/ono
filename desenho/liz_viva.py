"""Abre a tela da Liz de verdade, com dados fictícios, para servir de medida."""
import json
import mimetypes
import pathlib
import sys
from playwright.sync_api import sync_playwright
I = pathlib.Path('/mnt/user-data/uploads/Liz/liz-python/liz/recursos/interface')
M = pathlib.Path('/tmp/lizmat/Liz - Material completo/06 Interface completa (código)')
proc = {"selo": "Em andamento", "status": "Aguardando a sentença", "consultado": "2026-12-22T13:40:00", "numero": "0000001-11.2025.5.06.0001", "tipo": "Trabalhista", "contra": "Empresa Exemplo A", "etapa": "sen",
        "linha": [{"etapa": "prot", "desde": "2025-08-12"}, {"etapa": "aud", "desde": "2025-10-07"}, {"etapa": "sen", "desde": "2026-11-24"}], "desde": "2026-11-24", "explica": "As provas foram encerradas.", "depende": "Juiz", "proximo": "Publicação da sentença", "fonte": "Robô PJe"}
E = {"versao": "2.0.7", "ultimaLeitura": "2026-12-22T12:33:00", "chegaramFechada": 0, "fechadaDesde": "2026-12-22T11:18:00", "aguardando": 0, "pronto": True, "conectado": True, "filaHumana": 0, "enviando": [], "entrada": [], "ordens": [], "historico": [
     {"conversa": "Cliente Exemplo", "motivo": "Boleto", "quando": "2026-12-22T10:00:00", "baixa": {"quem": "Equipe", "modo": "mensagem", "texto": "Respondido."}}], "atendentes": ["Equipe"], "acesso": {"nome": "Equipe", "numero": "x"},
     "chamados": [{"id": "1", "conversa": "CLIENTE EXEMPLO X EMPRESA", "motivo": "Cliente pergunta sobre o processo.", "quando": "2026-12-21T19:55:00", "resumo": "O cliente perguntou como está o processo. " * 4, "processos": [proc], "sugestao": "Olá!"}, {"id": "2", "conversa": "OUTRO CLIENTE", "motivo": "Boleto", "quando": "2026-12-21T19:55:00", "resumo": "Texto curto."}]}


def rota(r):
    u = r.request.url.split('?')[0].replace('http://liz.test/', '')
    if u.startswith('api/'):
        return r.fulfill(json=E if u == 'api/estado' else {"itens": [], "instalado": True, "login": True, "tudo": True})
    for b in (I, M):
        f = b / (u or 'index.html')
        if f.is_file():
            return r.fulfill(body=f.read_bytes(), content_type=mimetypes.guess_type(f.name)[0] or 'application/octet-stream')
    r.fulfill(status=404)


def abrir(pw, w, h, tema=''):
    g = pw.chromium.launch(channel='chrome').new_context(viewport={'width': w, 'height': h}).new_page()
    g.route('**/*', rota)
    g.add_init_script(f"localStorage.setItem('liz-tema','{tema}')")
    g.goto('http://liz.test/')
    g.wait_for_timeout(9500)
    return g


MED = """() => { const R = s => { const e = document.querySelector(s); if (!e) return null; const r = e.getBoundingClientRect(), c = getComputedStyle(e); return [r.left, r.top, r.width, r.height].map(x => +x.toFixed(1)).concat(c.fontSize + '/' + c.lineHeight + ' ' + c.fontFamily.slice(0, 12)); };
 return Object.fromEntries(['.rc', '.ct', '.topo', '.marca-padrao', 'h1.nome', '#situacao', '#leitura', '#versao', '#tema', '#tema .i', '.contadores', '.contadores>div:nth-child(2)', '.contadores .rot', '.contadores .n', '.contadores .pq', '.abas', '.abas button', '.lista', '.lista>.cd', '.cab .nome', '.cab .quando', '.res', '.procs', '.lc', '.lc-trilho', '.lc-cab', '.lc-pe', '.lc-pe textarea', '.lc-acoes button'].map(s => [s, R(s)])); }"""
if __name__ == '__main__':
    with sync_playwright() as pw:
        g = abrir(pw, 840, 762)
        for k, v in g.evaluate(MED).items():
            print(k, v)
        g.screenshot(path='/tmp/ono/n/z0.png')
        g.click('#lc-trilho') if g.locator('#lc-trilho').is_visible() else g.click('#lc-ocultar')
        g.wait_for_timeout(400)
        g.screenshot(path='/tmp/ono/n/z1.png')
        g.set_viewport_size({'width': 1280, 'height': 800})
        g.wait_for_timeout(400)
        g.screenshot(path='/tmp/ono/n/z2.png')
        g.evaluate("localStorage.setItem('liz-tema','jg-escuro');document.documentElement.dataset.tema='jg-escuro'")
        g.wait_for_timeout(500)
        g.screenshot(path='/tmp/ono/n/z3.png')
