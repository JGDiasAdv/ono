import sys,os,threading,time,tempfile,json,traceback
sys.path.insert(0,'/tmp/ono_v1/ono/motor')
from multiprocessing.connection import Listener
L=Listener(('127.0.0.1',0),authkey=b'k'*32); os.environ.update(ONO_TELA=str(L.address[1]),ONO_TELA_CHAVE=(b'k'*32).hex())
def f():
    c=L.accept(); c.send_bytes(b'{"tipo":"ver","sim":true}')
    try:
        while 1: print('quadro',len(c.recv_bytes()))
    except EOFError: print('fim')
threading.Thread(target=f,daemon=True).start()
import navegador as N
o=N.Espelho._mostrar
src=open(N.__file__).read().replace("            except Exception:\n                self.cdp = None","            except Exception:\n                import traceback; traceback.print_exc(); self.cdp = None").replace("except Exception:   # página trocando: a pessoa clica de novo\n                pass","except Exception:\n                import traceback; traceback.print_exc()")
exec(compile(src,'nav','exec'),N.__dict__)
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    c,g=N.abrir(p,tempfile.mkdtemp()); g.goto('data:text/html,<h1>oi'); g.wait_for_timeout(1500); g.evaluate("document.body.style.background='red'"); g.wait_for_timeout(500); c.close(); time.sleep(.6)
