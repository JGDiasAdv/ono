import re,sys,shutil,pathlib; sys.path.insert(0,'/tmp/ono/av'); import avatar as V
P=pathlib.Path('/tmp/ono_v1/ono/interface'); M=pathlib.Path('/tmp/lizmat/Liz - Material completo/07 Fontes')
(P/'fontes').mkdir(exist_ok=True)
for f in ('InterVariable.woff2','Inter-LICENSE.txt','JetBrainsMono-Variable.ttf','JetBrainsMono-OFL.txt','Lora-Variable.ttf','Lora-OFL.txt'): shutil.copy(M/f,P/'fontes'/f)
grande=V.avatar('g','mao',3.5,5.2,3,'hachura',True,n=4.6); peq=V.avatar('p','mao-p',hach='hachura-p')
s=(P/'index.html').read_text(encoding='utf-8')
i=s.index('  <svg viewBox="0 0 640 360"'); j=s.index('  <div class="cena-texto">')
s=s[:i]+f'''  <svg class="palco" viewBox="0 0 640 360" preserveAspectRatio="xMidYMid slice">
    <defs>{V.filtro("mao",.04,4.5)}
      <pattern id="hachura" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(38)"><line x1="0" y1="0" x2="0" y2="7" style="stroke:var(--m-tinta)" stroke-width="1.8"/></pattern>
      <radialGradient id="halo-k"><stop offset="0" style="stop-color:var(--halo)" stop-opacity=".22"/><stop offset="1" style="stop-color:var(--halo)" stop-opacity="0"/></radialGradient>
      <filter id="grao" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="1.1" numOctaves="2" seed="7"/><feColorMatrix values="0 0 0 0 .5  0 0 0 0 .5  0 0 0 0 .5  0 0 0 .9 -.35"/></filter></defs>
    <circle class="halo" cx="320" cy="180" r="200" fill="url(#halo-k)"/>
    <g transform="translate(320 180)"><g class="resp">{grande}</g></g>
    <rect width="640" height="360" filter="url(#grao)" opacity=".2"/>
  </svg>
'''+s[j:]
i=s.index('<svg class="oculos"'); j=s.index('<h1>',i)
s=s[:i]+f'''<svg class="oculos" id="oculos" viewBox="-42 -18 84 36" width="94" height="40" role="img" aria-label="ONO"><defs>{V.filtro("mao-p",.04,3)+'<pattern id="hachura-p" width="3.4" height="3.4" patternUnits="userSpaceOnUse" patternTransform="rotate(38)"><line x1="0" y1="0" x2="0" y2="3.4" style="stroke:var(--m-tinta)" stroke-width="1"/></pattern>'}</defs><g class="corpo">{peq}</g></svg>'''+s[j:]
s=s.replace('<span class="c linha" id="linha" role="status"></span>','<span class="c linha" id="linha" role="status"></span>\n    <button class="pl" id="tema" type="button"></button>')
s=s.replace('<link rel="stylesheet" href="ono.css">','<script src="tema.js"></script>\n<link rel="stylesheet" href="ono.css">')
(P/'index.html').write_text(s,encoding='utf-8')
(P/'tema.js').write_text("""'use strict';
/* Os mesmos cinco temas da Liz. Roda antes de desenhar, para a abertura já sair no tema escolhido. */
const TEMAS = [['jg-escuro', 'Abacaxi'], ['', 'Ai Meu Deus'], ['editorial-claro', 'Acerola'], ['editorial-escuro', 'Goiaba'], ['jg-claro', 'Morango']];
function aplicarTema(id) {
  if (id) document.documentElement.dataset.tema = id; else delete document.documentElement.dataset.tema;
  try { localStorage.setItem('ono-tema', id); } catch { /* sem armazenamento: volta ao primeiro tema na próxima vez */ }
}
let temaGuardado = null;
try { temaGuardado = localStorage.getItem('ono-tema'); } catch { /* idem */ }
aplicarTema(TEMAS.some(t => t[0] === temaGuardado) ? temaGuardado : TEMAS[0][0]);
""",encoding='utf-8')
j_=(P/'ono.js').read_text(encoding='utf-8')
j_=j_.replace("/* ---------------------------------------------------------------- abertura */","""function mostrarTema() {
  const i = TEMAS.findIndex(t => t[0] === (document.documentElement.dataset.tema || '')), prox = TEMAS[(i + 1) % TEMAS.length];
  $('#tema').textContent = TEMAS[i][1]; $('#tema').title = `Tema ${TEMAS[i][1]}. Tocar para o tema ${prox[1]}`;
  return prox;
}
$('#tema').addEventListener('click', () => { aplicarTema(mostrarTema()[0]); mostrarTema(); });
mostrarTema();

/* ---------------------------------------------------------------- abertura */""",1)
j_=j_.replace("  document.body.classList.add('pronto'); voarNome();","""  // o mergulho é no "O" da direita: a posição dele depende do tamanho da janela
  $('#cena').style.setProperty('--lx', 19.5 * 3.5 * Math.max(innerWidth / 640, innerHeight / 360) + 'px');
  document.body.classList.add('pronto'); voarNome();""",1)
(P/'ono.js').write_text(j_,encoding='utf-8')
c=(P/'ono.css').read_text(encoding='utf-8')
c=c[:c.index('/* ------------------------------------------------------------------ óculos e abertura')]
velho=(P/'ono.css').read_text(encoding='utf-8')
c=re.sub(r'^:root\{.*?\}\n','',c,count=1,flags=re.M)
c=re.sub(r'rgba\(255,255,255,(\.\d+)\)',lambda m:f'color-mix(in srgb,var(--texto) {float(m[1])*100:g}%,transparent)',c)
for a,b in (('#cfcfcf','color-mix(in srgb,var(--texto) 88%,var(--fundo))'),('background:#141414','background:var(--solido)'),('solid #fff','solid var(--texto)'),('background:#fff','opacity:.88'),('color:#fff','color:var(--texto)'),('color:#858585','color:var(--cinza)'),('#3a3a3a transparent','color-mix(in srgb,var(--texto) 25%,transparent) transparent'),('h1{font:700 16px/24px Consolas,"Cascadia Mono","Courier New",monospace','h1{font:700 16px/24px "JetBrains Mono",Consolas,monospace;white-space:nowrap')):
    assert a in c,a; c=c.replace(a,b)
temas='''/* ONO: mesma linguagem, medidas e os cinco temas da Liz. */
@font-face{font-family:Inter;src:url(fontes/InterVariable.woff2) format("woff2");font-weight:100 900;font-display:block}
@font-face{font-family:Lora;src:url(fontes/Lora-Variable.ttf) format("truetype");font-weight:400 700;font-display:block}
@font-face{font-family:"JetBrains Mono";src:url(fontes/JetBrainsMono-Variable.ttf) format("truetype");font-weight:100 800;font-display:block}
:root{--R:32px;--P:16px;--e:8px;--rc:calc(var(--R) - var(--P));--fio:color-mix(in srgb,var(--texto) 14%,transparent);
  --fundo:#060606;--palco:#070707;--texto:#e6e6e6;--cinza:#9a9a9a;--solido:#141414;--argila:#8c8c8c;--halo:#fff;--m-papel:#161616;--m-tinta:#e6e6e6;--ok:#39ff14;--jg-a:#e6e6e6;--jg-b:#8c8c8c;color-scheme:dark}
[data-tema="editorial-claro"]{--fundo:#faf9f5;--palco:#f0eee6;--texto:#141413;--cinza:#6e6c66;--solido:#f0eee6;--argila:#d97757;--halo:#d4a27f;--m-papel:#faf9f5;--m-tinta:#141413;--ok:#d97757;--jg-a:#141413;--jg-b:#b0aea5;--jg-ga:#d97757;--jg-gb:#d97757;color-scheme:light}
[data-tema="editorial-escuro"]{--fundo:#1a1918;--palco:#141413;--texto:#faf9f5;--cinza:#a3a19b;--solido:#262624;--argila:#d97757;--halo:#d4a27f;--m-papel:#262624;--m-tinta:#faf9f5;--ok:#d97757;--jg-a:#faf9f5;--jg-b:#8f8d86;--jg-ga:#d97757;--jg-gb:#d97757;color-scheme:dark}
[data-tema="jg-claro"]{--fundo:#faf8f2;--palco:#f1ece0;--texto:#233954;--cinza:#6b6f78;--solido:#f1ece0;--argila:#bea152;--halo:#d8c38a;--m-papel:#faf8f2;--m-tinta:#233954;--ok:#bea152;--jg-a:#233954;--jg-b:#bea152;color-scheme:light}
[data-tema="jg-escuro"]{--fundo:#121b2b;--palco:#121b2b;--texto:#faf8f2;--cinza:#a7a9ae;--solido:#18243a;--argila:#bea152;--halo:#d8c38a;--m-papel:#18243a;--m-tinta:#faf8f2;--ok:#bea152;--jg-a:#faf8f2;--jg-b:#bea152;color-scheme:dark}
[data-tema] h2,[data-tema] .cab strong{font:500 16px/24px Lora,Georgia,serif}
[data-tema] #h-dp{color:var(--argila)}[data-tema="jg-claro"] #h-dp{color:#8a6f2e}
'''
ass=velho[velho.index('.assinatura{position'):velho.index('/* Óculos do topo.')].replace('Consolas,"Cascadia Mono","Courier New",monospace','"JetBrains Mono",Consolas,monospace').replace(';mix-blend-mode:difference','')
novo='''
/* ------------------------------------------------------------------ avatar: O-N-O desenhado à mão, os dois "O" são as lentes e o "N" fica sobre o nariz */
.tela{position:relative;z-index:1;min-height:100vh;background:var(--fundo);padding:var(--P)}
.oc{stroke:var(--m-tinta)}
.papel{fill:var(--m-papel);stroke:none}.tinta,.pupila{fill:var(--m-tinta)}.pupila,.luz{stroke:none}.luz{fill:var(--m-papel)}
.estrela path{fill:var(--argila);stroke:none;opacity:.78}

/* ------------------------------------------------------------------ abertura: mesmos tempos da Liz */
.cena{position:fixed;inset:0;z-index:0;overflow:hidden;background:var(--palco)}
.cena .palco{position:absolute;inset:0;width:100%;height:100%;transform-origin:calc(50% + var(--lx,0px)) 50%;animation:entra 1.3s cubic-bezier(.16,1,.3,1) 2.1s both}
@keyframes entra{from{transform:scale(6) rotate(20deg);opacity:0}30%{opacity:.5}to{transform:none;opacity:1}}
/* os olhos leem duas linhas, da esquerda para a direita; a estrela vai presa à pupila. Mesmo laço de 3,6 s da Liz */
.cena :is(.olhar,.segue){animation:le-g 3.6s cubic-bezier(.45,0,.55,1) 2.6s infinite backwards}
@keyframes le-g{0%,100%{transform:translate(-17px,-4px)}40%{transform:translate(17px,-4px)}50%{transform:translate(-17px,6px)}90%{transform:translate(17px,6px)}}
/* o "N" é escrito por último e liga as duas lentes */
.cena .ene path{stroke-dasharray:1 1.2;animation:escreve .45s ease-out both}
.cena .ene path:nth-child(1){animation-delay:2.75s;animation-duration:.2s}.cena .ene path:nth-child(3){animation-delay:2.9s}.cena .ene path:nth-child(2){animation-delay:3.3s;animation-duration:.2s}
@keyframes escreve{from{stroke-dashoffset:1.1;opacity:0}5%{opacity:1}to{stroke-dashoffset:0;opacity:1}}
.cena .haste{transform-origin:67px -17px;animation:haste .7s cubic-bezier(.34,1.56,.64,1) 2.9s both}
@keyframes haste{from{transform:rotate(-80deg) scale(.2)}to{transform:none}}
.cena .halo{animation:pulsa-h 2.4s ease-in-out infinite alternate}
@keyframes pulsa-h{from{opacity:.55}to{opacity:1}}
.cena-texto{position:absolute;left:0;right:0;bottom:64px;text-align:center;color:var(--cinza);font:400 11px/1.5 "JetBrains Mono",Consolas,monospace;letter-spacing:.24em;text-transform:uppercase;animation:aparece .6s ease 2.9s both}
@keyframes aparece{from{opacity:0}to{opacity:1}}
body.abrindo{overflow:hidden}
body.abrindo .tela{clip-path:circle(0 at 50vw 50vh)}
body.pronto .cena .palco{animation:sai 1.1s cubic-bezier(.7,0,.84,0) both}
@keyframes sai{to{transform:translateX(calc(-1*var(--lx))) scale(20)}}
body.pronto .tela{clip-path:circle(0 at 50vw 50vh);animation:revela 1s cubic-bezier(.2,.7,.2,1) .8s forwards}
@keyframes revela{to{clip-path:circle(150vmax at 50vw 50vh)}}
body.pronto :is(.cena-texto,.assinatura){transition:opacity .3s;opacity:0}
body.pronto .cena-texto{animation:none}
'''+ass+'''.t4{color:var(--argila)}

/* Avatar no canto: só os olhos se mexem, lendo duas linhas sem parar (pedido de 22/12/2026: sem piscada nem outros gestos). Trabalhando (.lendo), lê mais depressa. */
.oculos{flex:none;overflow:visible;margin-right:4px}
.oculos :is(.olhar,.segue){animation:le 3.6s cubic-bezier(.45,0,.55,1) infinite}
.lendo .oculos :is(.olhar,.segue){animation-duration:2.4s}
@keyframes le{0%,100%{transform:translate(-5px,-1.2px)}40%{transform:translate(5px,-1.2px)}50%{transform:translate(-5px,1.8px)}90%{transform:translate(5px,1.8px)}}
@media (prefers-reduced-motion:reduce){.cena *,.oculos *,.assinatura{animation:none!important}.oculos animate{display:none}}
'''
c=c.replace('.est{font-size:12px;font-weight:400;','.est{font:400 12px/18px Inter,"Segoe UI",sans-serif;')
(P/'ono.css').write_text(temas+c+novo,encoding='utf-8')
# ícones
def icone(peq):
    css='.oc{stroke:#faf8f2}.papel{fill:#18243a;stroke:none}.pupila{fill:#faf8f2;stroke:none}.estrela path{fill:#bea152;opacity:.9}'
    h='<pattern id="h" width="3.4" height="3.4" patternUnits="userSpaceOnUse" patternTransform="rotate(38)"><line x1="0" y1="0" x2="0" y2="3.4" stroke="#faf8f2" stroke-width="1"/></pattern>'
    fundo='<rect width="64" height="64" rx="14" fill="#121b2b"/>'
    if peq:   # até 32 px: só aros, pupilas, estrela e um traço no lugar do N, para não borrar
        L=lambda x:f'<circle cx="{x}" cy="32" r="11.6" fill="#18243a" stroke-width="3.6"/>'
        return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">{fundo}<g stroke="#faf8f2" stroke-linecap="round" stroke-linejoin="round" fill="none">{L(16)}{L(48)}<path d="M30 35.5 V28 L34 35.5 V28" stroke-width="2.4"/></g><circle cx="16" cy="32" r="3.6" fill="#faf8f2"/><path transform="translate(48 32) scale(.2)" d="{V.STAR}" fill="#bea152"/><circle cx="48" cy="32" r="3.2" fill="#faf8f2"/></svg>'
    f=V.filtro('m',.03,2).split('<animate')[0]+'</feTurbulence>'+V.filtro('m',.03,2).split('</feTurbulence>')[1]
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><style>{css}</style><defs>{f}{h}</defs>{fundo}<g transform="translate(32 32) scale(.73)">{V.avatar("i","m",w=2.6,fino=1.6,hach="h",n=2)}</g></svg>'
(P/'icone.svg').write_text(icone(False)); open('/tmp/ono/ico_p.svg','w').write(icone(True))
q=pathlib.Path('/tmp/ono_v1/ono/painel.py'); t=q.read_text(encoding='utf-8')
if '.woff2' not in t: t=t.replace('".ico": "image/x-icon"}','".ico": "image/x-icon", ".woff2": "font/woff2", ".ttf": "font/ttf"}'); q.write_text(t,encoding='utf-8')
