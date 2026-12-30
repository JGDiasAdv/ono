import sys,os,threading
sys.path.insert(0,'/tmp/ono_v1/testes'); sys.path.insert(0,'/tmp/ono_v1')
import test_ono as T
from ono import painel, configuracao as C
from PIL import Image
C.salvar({"cpf":T.CPF}); import robo_totp
c=T.CPF.replace('.','').replace('-','')
x=painel.Painel(); x.conferir_claude=lambda:None; s=x.servidor(0); threading.Thread(target=s.serve_forever,daemon=True).start()
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    b=pw.chromium.launch(channel="chrome"); g=b.new_context(reduced_motion='reduce',viewport={"width":1040,"height":620}).new_page(); er=[]
    g.on("pageerror",lambda e: er.append(str(e))); g.on("console",lambda m: er.append(m.text) if m.type=="error" else None)
    g.goto(f"http://127.0.0.1:{s.server_address[1]}/"); g.wait_for_timeout(500); print('abre em',g.evaluate('aba')); g.screenshot(path='a0.png')
    C.guardar_senha("x")
    C.guardar_acesso('TRT6','','z');C.guardar_acesso('TJRS','RS012345','a'); C.guardar_acesso('TJSP','PE012345','b'); C.guardar_acesso('TRF4','','c')
    import keyring; keyring.set_password(robo_totp.SERVICO_TOTP,c,"otpauth://totp/x?secret=JBSWY3DPEHPK3PXP"); robo_totp.guardar_conta(c,'TJRS',"otpauth://totp/x?secret=JBSWY3DPEHPK3PXQ")
    g.evaluate('atualizar()'); g.wait_for_timeout(400); g.screenshot(path='a1.png')
    g.click('[data-ac=TRT6]'); g.keyboard.type('NovaSenha1'); g.click('#ac-v'); g.click('[data-acao=ver-codigos]'); g.wait_for_timeout(400); g.screenshot(path='a2.png')
    g.click('#f-acesso .on'); g.wait_for_timeout(500); g.evaluate("aplicarTema('editorial-claro');mostrarTema()"); g.screenshot(path='a3.png')
    import robo_eproc; print(robo_eproc.senha_do_tribunal(c,'TRF4'), g.evaluate("$('#ac-s').value===''"), er)
    g.set_viewport_size({'width':420,'height':800}); g.wait_for_timeout(200); print(g.evaluate('document.documentElement.scrollWidth')); g.screenshot(path='a4.png')
    g.set_viewport_size({'width':1040,'height':900}); g.evaluate("aplicarTema('');ir('config')"); g.wait_for_timeout(300); g.screenshot(path='a5.png'); b.close()
o=Image.new('RGB',(2080,1240)); [o.paste(Image.open(f'a{i}.png').convert('RGB'),((i%2)*1040,(i//2)*620)) for i in range(4)]; o.save('a.png'); os._exit(0)
