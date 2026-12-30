# mede, em tempo real, o intervalo entre quadros e a trajetória de peças na abertura, e tarefas de pintura no avatar parado
import sys,os,threading,json
R=sys.argv[1] if len(sys.argv)>1 else '/tmp/ono_v1'
sys.path.insert(0,'/tmp/ono_v1/testes'); sys.path.insert(0,R)
import test_ono as T
from ono import painel, configuracao as C
C.salvar({"cpf":T.CPF}); C.guardar_senha("x")
x=painel.Painel(); x.conferir_claude(); s=x.servidor(0); threading.Thread(target=s.serve_forever,daemon=True).start()
from playwright.sync_api import sync_playwright
def met(c): return {m['name']:m['value'] for m in c.send('Performance.getMetrics')['metrics']}
with sync_playwright() as pw:
    b=pw.chromium.launch(channel="chrome"); g=b.new_page(viewport={"width":1040,"height":820}); c=g.context.new_cdp_session(g); c.send('Performance.enable')
    g.add_init_script("window.__q=[];(function f(t){__q.push(t);requestAnimationFrame(f)})(performance.now())")
    g.goto(f"http://127.0.0.1:{s.server_address[1]}/"); g.wait_for_timeout(9500)
    q=g.evaluate("__q"); d=[(b-a) for a,b in zip(q,q[1:])]
    def r(n,a,z): v=[y for t,y in zip(q,d) if a<=t<z] or [0]; print(f"{n}: {len(v)} quadros, medio {sum(v)/len(v):.1f} ms, pior {max(v):.0f} ms, acima de 34 ms: {sum(y>34 for y in v)}")
    r('assinatura',0,2100); r('oculos entra',2100,3500); r('lendo',3500,6400); r('mergulho',6400,8600)
    m=met(c); g.wait_for_timeout(5000); n=met(c)
    print("parado 5 s: trabalho principal %.0f ms, estilo %.0f ms, layout %.0f ms"%tuple((n[k]-m[k])*1000 for k in('TaskDuration','RecalcStyleDuration','LayoutDuration')))
    b.close()
os._exit(0)
