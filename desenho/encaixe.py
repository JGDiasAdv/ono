import sys,os,threading
sys.path.insert(0,'/tmp/ono_v1/testes'); sys.path.insert(0,'/tmp/ono_v1')
import test_ono as T
from ono import painel, configuracao as C, caminhos as K
from PIL import Image
C.salvar({"cpf":T.CPF,'navegador':'chrome','mostrar_navegador':False}); C.guardar_senha("x")
x=painel.Painel(); x.conferir_claude()
base=lambda i,**k:x.fila._gravar({'id':i,'criado':'2026-12-22T10:00:00','origem':'pessoa','busca':'Fulana de Tal','pergunta':'Qual foi a última movimentação?','processos':[T.N1],**k})
for i in('a1','a2'): K.PEDIDOS.joinpath(i).mkdir(parents=True,exist_ok=True)
base('a1',etapa='pronto',resposta={'resposta':'**Alvará expedido em 01/06/2025.** O processo está em execução.','fontes':[{'documento':'Alvará','id':'1','data':'01/06/2025','folha':'3'}],'ressalva':'','pdfs':[],'revisar_advogado':True,'consultadoEm':'2026-12-22T10:05:00'})
base('a2',etapa='falhou',motivo='O tribunal não respondeu.',acao='')
s=x.servidor(0); threading.Thread(target=s.serve_forever,daemon=True).start()
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    b=pw.chromium.launch(channel="chrome"); g=b.new_page(viewport={"width":1040,"height":820},device_scale_factor=2); er=[]
    g.on("pageerror",lambda e: er.append(str(e))); g.on("console",lambda m: er.append(m.text) if m.type=="error" else None)
    u=f"http://127.0.0.1:{s.server_address[1]}/"; g.goto(u)
    # abertura: centro e simetria do óculos grande; depois, pouso sem salto
    print('grande', g.evaluate("(()=>{const o=document.querySelector('#oculos').getBoundingClientRect(),c=document.querySelector('#cena').getBoundingClientRect();return {desvio_x:o.left+o.width/2-c.width/2,desvio_y:o.top+o.height/2-c.height/2}})()"))
    g.wait_for_timeout(1500); print('assinatura centro', g.evaluate("(()=>{const o=document.querySelector('#ass-nucleo').getBoundingClientRect(),c=document.querySelector('#cena').getBoundingClientRect();return [o.left+o.width/2-c.width/2,o.top+o.height/2-c.height/2]})()"))
    g.evaluate("window.__p=[];(function f(){const o=document.querySelector('#oculos').getBoundingClientRect(),i=document.querySelector('#h-ia').getBoundingClientRect();__p.push([performance.now(),o.left,o.top,o.width,i.left,i.top]);requestAnimationFrame(f)})()")
    g.wait_for_timeout(6800); p=g.evaluate("__p"); m=[i for i in range(1,len(p)) if abs(p[i][1]-p[i-1][1])>.01]
    d=[p[i-1][1]-p[i][1] for i in range(m[0],m[-1]+1)]; print('pouso: quadros',len(d),'maior passo %.0f px, últimos passos'%max(d),[round(v,2) for v in d[-5:]],'volta atrás:',sum(v<-.01 for v in d))
    print(g.evaluate("""(()=>{const R=s=>document.querySelector(s).getBoundingClientRect(),q=n=>+n.toFixed(2),o=R('#oculos'),n=R('#n-precisa'),pb=document.querySelector('[data-aba=precisa]').getBoundingClientRect();
      return JSON.stringify({esquerda:[o.left,R('#abas .pl').left,R('#f-pedido').left].map(q),direita:[R('#tema').right,R('#f-pedido').right].map(q),meio_topo:[o,R('h1'),R('#tema')].map(r=>q(r.top+r.height/2)),
      contador:{cima:q(n.top-pb.top),baixo:q(pb.bottom-n.bottom),lado:q(pb.right-n.right)},capsula:[document.querySelector('#ind').style.clipPath,...[...document.querySelectorAll('#ind .pl')].map((c,i)=>{const a=c.getBoundingClientRect(),b=document.querySelectorAll('#abas button')[i].getBoundingClientRect();return q(a.left-b.left+a.width-b.width+a.top-b.top)})],
      raios:[...document.querySelectorAll('.pl,input:not([type=checkbox]):not([type=file]),.chips span')].filter(e=>e.offsetWidth).filter(e=>Math.abs(parseFloat(getComputedStyle(e).borderRadius)-e.offsetHeight/2)>.51).map(e=>e.textContent+' '+e.offsetHeight)})})()"""))
    g.screenshot(path='/tmp/ono/n/t0.png')
    print('cartão novo:', g.evaluate("(()=>{E.pedidos.unshift({...E.pedidos[0],id:'novo',etapa:'baixar',resposta:null});desenhar();const l=[...document.querySelectorAll('#l-recentes>*')];return l.map(n=>[n.dataset.id,n.getAnimations().length,n.getAnimations()[0]?.effect.getKeyframes()[0].transform])})()"))
    g.click('#l-recentes details summary'); g.wait_for_timeout(500); print('detalhe aberto', g.evaluate("document.querySelector('#l-recentes details').offsetHeight"))
    g.click('[data-aba=config]'); g.wait_for_timeout(90); g.screenshot(path='/tmp/ono/n/t1.png'); g.wait_for_timeout(500); g.screenshot(path='/tmp/ono/n/t2.png')
    print('config', g.evaluate("""JSON.stringify([...document.querySelectorAll('.pl,input:not([type=checkbox]):not([type=file]),.chips span')].filter(e=>e.offsetWidth&&e.tagName!='TEXTAREA').filter(e=>Math.abs(parseFloat(getComputedStyle(e).borderRadius)-e.offsetHeight/2)>.51).map(e=>e.id+e.textContent.slice(0,20)+' '+e.offsetHeight))"""))
    g.click('#tema'); g.click('#tema'); g.wait_for_timeout(500); g.click('[data-aba=precisa]'); g.wait_for_timeout(500); g.screenshot(path='/tmp/ono/n/t3.png'); print(er)
    g.set_viewport_size({'width':420,'height':700}); g.wait_for_timeout(200); print('420:',g.evaluate('document.documentElement.scrollWidth'))
    c=b.new_context(reduced_motion='reduce'); h=c.new_page(); h.goto(u); h.wait_for_timeout(700); print('reduzido', h.locator('#cena').count(), h.evaluate("getComputedStyle(document.querySelector('main')).opacity"))
    c=b.new_context(); h=c.new_page(); h.goto(u); h.wait_for_timeout(2700); h.mouse.click(5,5); h.wait_for_timeout(1300); print('pulou', h.locator('#cena').count()); h.reload(); h.wait_for_timeout(300); print('F5',h.locator('#cena').count()); b.close()
o=Image.new('RGB',(2080,1640)); [o.paste(Image.open(f'/tmp/ono/n/t{i}.png').convert('RGB').resize((1040,820)),((i%2)*1040,(i//2)*820)) for i in range(4)]; o.save('/tmp/ono/n/t.png')
Image.open('/tmp/ono/n/t0.png').crop((60,0,1500,220)).save('/tmp/ono/n/topo.png')
os._exit(0)
