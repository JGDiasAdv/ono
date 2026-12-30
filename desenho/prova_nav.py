# prova: navegador invisível, tela transmitida ao vivo, clique e download passando por ele. Site simulado, local.
import threading,time,base64,http.server,subprocess,os,tempfile
from playwright.sync_api import sync_playwright
PDF=b'%PDF-1.4\n'+b'0'*3_000_000
class S(http.server.BaseHTTPRequestHandler):
    def log_message(s,*a):pass
    def do_GET(s):
        s.send_response(200)
        if s.path=='/a.pdf': s.send_header('Content-Type','application/pdf'); s.send_header('Content-Disposition','attachment; filename=a.pdf'); s.end_headers(); s.wfile.write(PDF)
        else: s.send_header('Content-Type','text/html; charset=utf-8'); s.end_headers(); s.wfile.write('<h1>Tribunal simulado</h1><button id=b style="position:absolute;left:100px;top:200px;width:200px;height:60px" onclick="this.textContent=\'clicado\'">Confirmar</button><a id=d href=/a.pdf style="position:absolute;top:300px">baixar</a>'.encode())
s=http.server.ThreadingHTTPServer(('127.0.0.1',0),S); threading.Thread(target=s.serve_forever,daemon=True).start(); u=f'http://127.0.0.1:{s.server_port}/'
def mem(tag):
    t=0
    for p in os.listdir('/proc'):
        if p.isdigit():
            try:
                if tag in open(f'/proc/{p}/cmdline').read(): t+=int([l for l in open(f'/proc/{p}/smaps_rollup') if l.startswith('Pss:')][0].split()[1])
            except Exception: pass
    return t/1024
with sync_playwright() as p:
    d=tempfile.mkdtemp(); t=time.time()
    c=p.chromium.launch_persistent_context(d,channel='chrome',headless=True,accept_downloads=True,viewport={'width':1280,'height':860}); g=c.pages[0]; g.goto(u); print('versao',c.browser.version if c.browser else g.evaluate('navigator.userAgent'),'abre em %.1fs'%(time.time()-t))
    q=[]; k=c.new_cdp_session(g)
    k.on('Page.screencastFrame',lambda e:(q.append(len(e['data'])*3//4),k.send('Page.screencastFrameAck',{'sessionId':e['sessionId']})))
    k.send('Page.startScreencast',{'format':'jpeg','quality':60,'maxWidth':1040,'maxHeight':700})
    g.wait_for_timeout(500)
    for y in('mousePressed','mouseReleased'): k.send('Input.dispatchMouseEvent',{'type':y,'x':200,'y':230,'button':'left','clickCount':1})
    g.wait_for_timeout(400); print('clique encaminhado:',g.inner_text('#b'),'| quadros',len(q),'KB',[round(v/1024) for v in q])
    with g.expect_download() as w: g.click('#d')
    print('download',os.path.getsize(w.value.path())==len(PDF)); print('memória da família de processos: %.0f MB'%mem(d)); c.close()
