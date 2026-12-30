import sys,threading,os,time,pathlib
sys.path.insert(0,'/tmp/ono_v1/testes'); sys.path.insert(0,'/tmp/ono_v1')
import test_ono as T
from ono import painel, configuracao as C, caminhos as K
from PIL import Image
C.salvar({"cpf":T.CPF}); C.guardar_senha("x")
os.environ['ONO_DOWNLOADS']=str(K.BASE/'Downloads')
x=painel.Painel(); x.conferir_claude=lambda:None; s=x.servidor(0); threading.Thread(target=s.serve_forever,daemon=True).start()
pa=pathlib.Path(C.ler()['pasta_pautas']); pa.mkdir(exist_ok=True,parents=True); f=pa/'Pauta 22-12-2026 a 29-12-2026.xlsx'; f.write_bytes(b'x'*99)
f2=K.MOTOR/'Movimentacoes'/'Movimentacoes 2026-12-22.xlsx'; f2.parent.mkdir(exist_ok=True,parents=True); f2.write_bytes(b'y')
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    b=pw.chromium.launch(channel="chrome"); g=b.new_context(viewport={"width":840,"height":762}).new_page(); er=[]
    g.on("pageerror",lambda e: er.append(str(e))); g.on("console",lambda m: er.append(m.text) if m.type=="error" else None)
    g.goto(f"http://127.0.0.1:{s.server_address[1]}/"); g.wait_for_timeout(300); g.evaluate('revelar(true)'); g.wait_for_timeout(600); n=[0]
    def foto(nome=None): g.screenshot(path=f'/tmp/ono/n/v{n[0]}.png'); n[0]+=1
    g.evaluate("ir('aovivo')"); g.wait_for_timeout(900); foto()
    v=x.motor.vivo; v.assunto['navegador']='Pauta de audiências'
    for l in ['=== Pauta de 22/12/2026 a 29/12/2026','TRT-6: entrando...','  código do autenticador preenchido automaticamente','TRT-6: 3 audiência(s).','TRT-2: PJe fora do ar agora — pulando.','TRT-1: entrando...']: v.motor(l)
    # página de mentira na janela
    pg=b.new_page(viewport={"width":1280,"height":860}); pg.set_content("<body style='margin:0;font:22px sans-serif;background:#eef2f7'><div style='background:#0b4a8f;color:#fff;padding:24px'>PJe (site de teste)</div><div style='padding:40px'><h2>Pauta de audiências</h2>"+"<div style='background:#fff;margin:12px 0;padding:22px'>Linha de exemplo</div>"*5); img=pg.screenshot(type='jpeg'); pg.close()
    class Canal:
        def send_bytes(self,b): pass
    t=x.motor.tela; t.canal=Canal(); t.quadro=img; t.site='pje.trt1.jus.br'; t.n=1; x.motor.proc=type('P',(),{})()
    v.dizer('navegador','TRT-1: consultando a pauta','ler'); g.wait_for_timeout(2600); foto()
    v.assunto['navegador']='Maria Exemplo'; v.motor('0000001-23.2024.5.06.0001: baixando documento 20 de 84'); g.wait_for_timeout(2600); foto()
    x.motor.precisa='O PDPJ pediu o código do autenticador. Digite na tela do site, aqui no ONO'; g.wait_for_timeout(1800); foto(); x.motor.precisa=''
    t.canal=None; x.motor.proc=None; v.acabou('navegador'); v.fato('navegador','Terminou')
    v.dizer('navegador','Convertendo o processo para Markdown','converter'); g.wait_for_timeout(2600); foto(); v.acabou('navegador')
    v.assunto['claude']='Maria Exemplo'; v.dizer('claude','O Claude está lendo o processo e preparando a resposta','pensar'); g.wait_for_timeout(2600); foto(); v.acabou('claude')
    q='2026-12-22T12:31:00'
    x.rotinas.lista[:]=[{"id":"a","nome":"pauta","titulo":"Pauta de audiências","quando":q,"estado":"pronta","texto":"Pronto.","arquivos":[str(f)]},{"id":"b","nome":"movimentacoes","titulo":"Movimentações e decisões","quando":q,"estado":"pronta","texto":"Pronto.","arquivos":[str(f2)]},{"id":"c","nome":"eproc","titulo":"Todos os processos do eproc","quando":q,"estado":"falhou","texto":"O tribunal não aceitou o usuário e a senha.","arquivos":[]}]
    g.evaluate("ir('rotinas')"); g.wait_for_timeout(2300); foto(); g.click('#pauta-arq .pl'); g.wait_for_timeout(700); foto(); print(list((K.BASE/'Downloads').iterdir()))
    for a in ('consultar','config'): g.evaluate(f"ir('{a}')"); g.wait_for_timeout(400); foto()
    g.evaluate("aplicarTema('editorial-claro');mostrarTema();ir('aovivo')"); v.dizer('claude','O Claude está lendo o processo e preparando a resposta','pensar'); g.wait_for_timeout(2300); foto()
    g.set_viewport_size({'width':420,'height':820}); g.wait_for_timeout(300); print('larg',g.evaluate('document.documentElement.scrollWidth')); print(er); b.close()
N=n[0]
for k,ini in enumerate(range(0,N,6)):
    o=Image.new('RGB',(3120,1640)); [o.paste(Image.open(f'/tmp/ono/n/v{i}.png').convert('RGB'),(((i-ini)%3)*1040,((i-ini)//3)*820)) for i in range(ini,min(N,ini+6))]; o.save(f'/tmp/ono/n/vv{k}.png')
os._exit(0)
