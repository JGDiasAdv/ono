import sys,re,pathlib,random; sys.path.insert(0,'/tmp/ono/n'); import oculos as O
from PIL import Image
P=pathlib.Path('/tmp/ono_v1/ono/interface'); B=pathlib.Path('/tmp/ono/interface_107')
# grão: um azulejo pronto, em vez de ruído calculado a cada quadro
q=random.Random(7); im=Image.new('LA',(128,128)); im.putdata([((255 if v>0 else 0),min(60,int(abs(v)))) for v in (q.gauss(0,13) for _ in range(128*128))]); im.save(P/'grao.png')
s=(B/'index.html').read_text(encoding='utf-8')
i=s.index('  <svg class="palco"'); j=s.index('  <div class="cena-texto">'); s=s[:i]+'  <div class="halo"></div><div class="grao"></div>\n'+s[j:]
i=s.index('<svg class="oculos"'); j=s.index('<h1>',i)
s=s[:i]+f'<svg class="oculos" id="oculos" viewBox="{-O.MX:g} {-O.MX*.4:g} {2*O.MX:g} {.8*O.MX:g}" width="70" height="28" role="img" aria-label="ONO"><g class="d-linear">{O.linear()}</g><g class="d-mao">{O.oculos()}</g></svg>'+s[j:]
i=s.index('<h1>'); j=s.index('</h1>'); s=s[:i]+'<h1><span id="h-ia">I.A</span><span class="c" id="h-dp">:</span><span id="h-nome"> <span id="h-o1">O</span><span id="h-n">N</span><span id="h-o2">O</span></span>'+s[j:]
i=s.index('<div class="assinatura">'); j=s.index('<span class="jgbox">',i); k=s.index('</span></span></span></div>',j)
s=s[:i]+'<div class="assinatura" id="assinatura"><span class="ass-por">developed by</span><span class="ass-nucleo" id="ass-nucleo"><span class="ass-pr">&gt;</span><span id="ia-voa"><span class="t1">I</span><span class="t2">.</span><span class="t3">A</span></span><span class="t4">-</span><span class="t5">N</span><span class="ass-cur"></span></span><span class="ass-and">and</span>'+s[j:k]+'</span></div>'+s[k+len('</span></span></span></div>'):]
s=s.replace('role="tablist" id="abas">','role="tablist" id="abas"><span class="ind" id="ind" aria-hidden="true"></span>')
s=s.replace('<link rel="icon" href="icone.svg"','<link rel="icon" id="icone" href="icone.svg"')
(P/'index.html').write_text(s,encoding='utf-8')
c=(B/'ono.css').read_text(encoding='utf-8'); c=c[:c.index('/* ------------------------------------------------------------------ avatar')]
def r(a,b,n=1):
    global c
    assert c.count(a)==n,(c.count(a),a); c=c.replace(a,b)
r(':root{--R:32px;',''':root{
  /* Contas (norma: bonito é conta). A ponta redonda come os dois cantos: a área perdida, 2 x r² x (1 - pi/4), espalhada pela altura 2r,
     dá r x 0,2146. Esse tanto volta para o lado do texto, e o espaço que se vê fica igual ao pedido. Raio é sempre altura ÷ 2. */
  --corte:.2146;--texto-p:13px;   /* 13 + 3,2 da curva = 16,2 até a letra, como na cápsula da Liz */
  /* Movimento: três durações e três curvas para o programa todo. Entra freando, sai acelerando, anda de um ponto a outro saindo e chegando em repouso. */
  --d1:.12s;--d2:.25s;--d3:.4s;--entra:cubic-bezier(.05,.7,.1,1);--sai:cubic-bezier(.3,0,.8,.15);--anda:cubic-bezier(.2,0,0,1);
  --R:32px;''')
r('html,body{margin:0;min-height:100%;background:var(--fundo)}','html{interpolate-size:allow-keywords;overflow:hidden}\nhtml,body{margin:0;min-height:100%;background:var(--fundo)}')
r('.topo{display:flex;align-items:center;gap:var(--e);padding:var(--e)}','.topo{display:flex;align-items:center;gap:var(--e);padding:var(--e) 0;min-height:52px}')
r('.abas{display:flex;','.abas{position:relative;display:flex;')
i=c.index('.pl{--h:32px'); j=c.index(':focus-visible{outline',i)
c=c[:i]+'''.pl{--h:30px;display:inline-flex;align-items:center;justify-content:center;gap:6px;flex:none;min-height:var(--h);border-radius:calc(var(--h)/2);padding:4px calc(var(--texto-p) + var(--h)/2*var(--corte) - 1px);max-width:100%;border:1px solid color-mix(in srgb,var(--texto) 20%,transparent);background:transparent;color:color-mix(in srgb,var(--texto) 88%,var(--fundo));font:inherit;font-size:12px;line-height:18px;margin:0;cursor:pointer;
  transition:background-color var(--d1),border-color var(--d1),color var(--d1),transform var(--d1) var(--anda)}
.pl:hover{border-color:color-mix(in srgb,var(--texto) 45%,transparent)}
.pl:active:not(:disabled){transform:scale(.97)}
.pl.on{background:var(--texto);color:var(--fundo);border-color:var(--texto)}
.pl.on:hover{background:color-mix(in srgb,var(--texto) 88%,var(--fundo))}
.pl:disabled{opacity:.45;cursor:default}
/* peça redonda na ponta: fica no centro da curva, com a mesma folga em cima, embaixo e do lado (30 - 18) ÷ 2 = 6 */
.pl b{--b:18px;display:inline-grid;place-items:center;min-width:var(--b);height:var(--b);border-radius:calc(var(--b)/2);background:var(--texto);color:var(--fundo);font-size:11px;line-height:1;padding:0 5px;font-variant-numeric:tabular-nums}
.pl:has(>b:last-child:not([hidden])){padding-right:calc((var(--h) - 18px)/2 - 1px)}
.pl.on b{background:var(--fundo);color:var(--texto)}
/* A cápsula da aba é uma janela que escorrega sobre uma segunda camada, clara, com os mesmos nomes no mesmo lugar:
   a letra muda de cor exatamente na borda da cápsula, sem sumir no caminho. */
.ind{position:absolute;z-index:1;left:0;top:0;display:flex;gap:var(--e);padding:4px;background:var(--texto);pointer-events:none;clip-path:inset(4px 100% 4px 0 round 15px)}
.ind .pl{border-color:transparent;color:var(--fundo);transition:none}.ind .pl b{background:var(--fundo);color:var(--texto)}
@media(max-width:860px){.abas,.ind{gap:6px}}   /* oito abas e dois contadores na janela de 840: 7 vãos x 2 a menos = 14, o que faltava */
.abas.pronta .ind{transition:clip-path var(--d2) var(--anda)}
.abas button.pl:active{transform:none}
.abas.pronta button.pl.on{background:transparent;color:inherit;border-color:transparent}
.abas.pronta button.pl.on b{background:var(--texto);color:var(--fundo)}
'''+c[j:]
r('padding:8px 16px;background:color-mix','padding:8px calc(var(--texto-p) + 18px*var(--corte) - 1px);transition:border-color var(--d1),background-color var(--d1);background:color-mix')
r('border:1px solid color-mix(in srgb,var(--texto) 18%,transparent);font:inherit}','border:1px solid color-mix(in srgb,var(--texto) 18%,transparent);font:inherit;line-height:18px}')
r('select.pl{background:var(--solido)}','select.pl{background-color:color-mix(in srgb,var(--texto) 5%,var(--fundo));padding-left:calc(var(--texto-p) + var(--h)/2*var(--corte) - 1px)}')
r('textarea{resize:vertical','input:not([type=checkbox]):not([type=file]){height:36px}\ntextarea{resize:vertical')
r('.campos select{width:100%;min-height:36px;border-radius:18px}','.campos select{--h:36px;width:100%}')
r('.chips span{display:block;padding:3px 11px;border-radius:14px;','.chips span{display:block;min-width:28px;text-align:center;line-height:18px;padding:4px calc(8px + 14px*var(--corte) - 1px);border-radius:14px;transition:background-color var(--d1),color var(--d1),border-color var(--d1);')
r('animation:g 1s linear infinite}','animation:g 1s linear var(--fase,0ms) infinite}')
r('details{margin-top','''details::details-content{height:0;overflow:clip;opacity:0;transition:height var(--d2) var(--anda),opacity var(--d2),content-visibility var(--d2) allow-discrete}
details[open]::details-content{height:auto;opacity:1}
details{margin-top''')
r('.aviso{margin-bottom','.aviso{animation:surge var(--d2) var(--entra);margin-bottom')
r('@media (prefers-reduced-motion:reduce){.anda::before{animation-duration:4s}}\n','')
r('h1{font:700 16px/24px','h1{font:700 20px/28px')
v=(B/'ono.css').read_text(encoding='utf-8')
c=c.rstrip()+'''
@keyframes surge{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}
::view-transition-group(root){animation-duration:.25s}

/* ------------------------------------------------------------------ avatar: O-N-O. O mesmo desenho abre o programa, grande, e depois vai morar no canto.
   Só os olhos se mexem, lendo três linhas, palavra por palavra (pedido de 22/12/2026: sem piscada nem outros gestos). O movimento está em ono.js. */
.tela{position:fixed;inset:0;z-index:1;overflow:hidden auto;scrollbar-gutter:stable;padding:var(--P)}
body.abrindo .tela{overflow:visible}
.oculos{flex:none;display:block;overflow:visible}
.traco{fill:none;stroke:var(--m-tinta);stroke-linecap:round;stroke-linejoin:round}
.papel{fill:var(--m-papel)}.pupila{fill:var(--m-tinta);stroke:none}.ponto{fill:var(--m-papel);stroke:var(--m-tinta)}
.estrela{fill:var(--argila);opacity:.8}
/* Dois desenhos da mesma peça, nas mesmas medidas: o linear no tema padrão, como o olho liso da Liz, e o de traço à mão nos outros quatro. */
.d-mao,[data-tema] .d-linear{display:none}[data-tema] .d-mao{display:inline}
.d-linear{--m-tinta:#dcdcdc}.cheio{fill:#dcdcdc}.iris{fill:#1a1a1a}.luz{fill:#fff}.d-linear .estrela{fill:#b5b5b5;opacity:.7}
:root:not([data-tema]) :is(h1,.assinatura,.cena-texto){font-family:Consolas,"Cascadia Mono","JetBrains Mono",monospace}
/* linha trêmula: três quadros do mesmo traço, a cada 0,14 s, no compasso do olho da Liz */
.q{animation:treme .42s step-end infinite}.q1{animation-delay:-.28s}.q2{animation-delay:-.14s}
@keyframes treme{0%{opacity:1}33.8%,100%{opacity:0}}
#h-ia,#h-nome{display:inline-block;white-space:pre}#h-nome span{display:inline-block}h1{--vao:.11em}[data-tema] h1{--vao:.05em}#h-n{position:relative;z-index:1;transform-origin:0 0;margin:0 var(--vao)}   /* na fonte de largura fixa as três letras quase se tocam: o vão extra é igual dos dois lados do N */

/* ------------------------------------------------------------------ abertura: só transform, opacity e o próprio traço. Nada empurra nada. */
.cena{position:fixed;inset:0;z-index:0;overflow:hidden;background:var(--palco)}
html:has(body.abrindo){background:var(--palco)}
body.abrindo{overflow:hidden;background:transparent}
.halo,.grao{position:absolute;inset:0}
.halo{background:radial-gradient(circle min(55vw,55vh) at 50% 50%,color-mix(in srgb,var(--halo) 20%,transparent),transparent);animation:aparece 1.2s ease-out 2s both}
.grao{background:url(grao.png);opacity:.5}
@keyframes aparece{from{opacity:0}to{opacity:1}}
/* o programa espera, invisível e já no lugar certo */
body.abrindo :is(h1,#versao,#linha,#tema,#situacao,.abas,.aviso,main){opacity:0;pointer-events:none}
body.abrindo .oculos{transform:var(--grande)}
/* os traços são escritos do nariz para fora, iguais dos dois lados; o "N" liga as lentes por último */
.abrindo .traco:not(.abre *) path{stroke-dasharray:1 1.1;animation:escreve .75s cubic-bezier(.5,0,.2,1) 2.3s both}
.abrindo .dobra path{animation-duration:.3s!important;animation-delay:2.95s!important}.abrindo .dobra .haste{animation-delay:3.15s!important}
.abrindo .ene path{animation-duration:.2s!important;animation-delay:2.95s!important}.abrindo .d-linear .ene path{animation-duration:.6s!important}
.abrindo .ene path:nth-child(2){animation-duration:.5s!important;animation-delay:3.05s!important}.abrindo .ene path:nth-child(3){animation-delay:3.5s!important}
@keyframes escreve{from{stroke-dashoffset:1.05;opacity:0}4%{opacity:1}to{stroke-dashoffset:0;opacity:1}}
.abrindo :is(.papel,.cheio){animation:aparece .5s ease-out 2.6s both}
.abrindo .abre{animation:abre .6s var(--entra) 3s both}
@keyframes abre{from{transform:scale(0);opacity:0}25%{opacity:1}to{transform:none;opacity:1}}
.cena-texto{position:absolute;left:0;right:0;bottom:64px;text-align:center;text-indent:.24em;color:var(--cinza);font:400 11px/16px "JetBrains Mono",Consolas,monospace;letter-spacing:.24em;text-transform:uppercase;animation:aparece .4s ease-out 3.5s both}

.assinatura{position:absolute;left:0;right:0;bottom:32px;height:24px;display:flex;align-items:center;justify-content:center;gap:16px;font:400 16px/24px "JetBrains Mono",Consolas,monospace;color:var(--texto);white-space:pre;transform-origin:var(--nx,50%) 50%;animation:desce .8s cubic-bezier(.5,0,.1,1) 1.95s both}
@keyframes desce{from{transform:translate(var(--dx,0px),calc(-50vh + 44px)) scale(2.25)}to{transform:none}}
.ass-por,.ass-and{font:400 11px/24px Inter,"Segoe UI",sans-serif;letter-spacing:.14em;margin-right:-.14em;text-transform:uppercase;color:var(--cinza)}
.ass-por,.ass-and{animation:aparece .4s ease-out 2.75s both}.ass-and{animation-delay:3.1s}
.ass-nucleo{position:relative;display:inline-flex}.ass-pr{margin-right:.5ch;color:var(--cinza)}
.ass-nucleo :is(.t1,.t2,.t3,.t4,.t5){font-weight:700}.t4{color:var(--argila)}
.t1{animation:tecla .35s step-end both}.t2{animation:tecla .47s step-end both}.t3{animation:tecla .6s step-end both}.t4{animation:tecla 1.05s step-end both}.t5{animation:tecla 1.6s step-end both}
@keyframes tecla{from{opacity:0}to{opacity:1}}
.ass-cur{position:absolute;left:calc(100% + .1ch);top:4px;width:.5ch;height:16px;background:var(--texto);animation:cursor 1.6s step-end both,some .2s ease-out 2.5s forwards}
@keyframes cursor{0%{transform:translateX(-5ch)}21.9%{transform:translateX(-4ch)}29.4%{transform:translateX(-3ch)}37.5%{transform:translateX(-2ch)}65.6%{transform:translateX(-1ch)}100%{transform:none}}
@keyframes some{to{opacity:0}}
/* emblema JG: os pixels chegam espalhados, girando, e se encaixam; depois o cursor pisca. --px é um número inteiro de pixels da tela (medir), para ficar nítido */
.jgbox svg{display:block;width:calc(24*var(--px,2px));height:calc(16*var(--px,2px));margin:calc(12px - 8*var(--px,2px)) 0;overflow:visible}
.jgpx .pa{fill:var(--jg-a)}.jgpx .pb{fill:var(--jg-b)}.jgpx .pga{fill:var(--jg-ga,var(--jg-a))}.jgpx .pgb{fill:var(--jg-gb,var(--jg-b))}
.jgpx rect:not(.jgcur){transform-box:fill-box;transform-origin:center;animation:jg-junta .77s calc(3s + var(--z)) both}
@keyframes jg-junta{0%{opacity:0;transform:translate(var(--dx),var(--dy)) rotate(var(--g)) scale(.2);animation-timing-function:cubic-bezier(.34,1.56,.64,1)}36%{opacity:1}100%{opacity:1;transform:none}}
.jgcur{animation:jg-acende 4.96s step-end both,jg-pisca 1s step-end 4.96s infinite}@keyframes jg-acende{from{opacity:0}to{opacity:1}}@keyframes jg-pisca{50%{opacity:0}}
@media (prefers-reduced-motion:reduce){.abas,.abas .ind,.tela,.pl{transition:none!important}*,::before,::after,::view-transition-group(*){animation-duration:.01ms!important;animation-delay:0s!important;transition-duration:.01ms!important}.anda::before{animation:g 4s linear infinite!important}.q{animation:none!important}.q1,.q2{opacity:0}}
'''
(P/'ono.css').write_text(c,encoding='utf-8')
j=(B/'ono.js').read_text(encoding='utf-8')
def r(a,b,n=1):
    global j
    assert j.count(a)==n,(j.count(a),a); j=j.replace(a,b)
# troca de lista: quem já estava desliza até o lugar novo, quem chega surge
i=j.index('function trocar('); k=j.index("let antes = '';")
j=j[:i]+'''const calmo = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
const CURVA = {entra: 'cubic-bezier(.05,.7,.1,1)', anda: 'cubic-bezier(.2,0,0,1)', viagem: 'cubic-bezier(.5,0,.1,1)'};
let trocando = false;   // na troca de aba a tela inteira já entra animada
function trocar(alvo, nos, vazio) {
  const el = $(alvo), tinha = new Map([...el.children].filter(n => n.dataset.id).map(n => [n.dataset.id, n.getBoundingClientRect().top])), cheia = el.children.length > 0;
  if (nos.length && nos.length === el.children.length && nos.every((n, i) => n === el.children[i])) return;   // nada mudou: não mexe
  el.replaceChildren(...(nos.length ? nos : vazio ? [h('div', {class: 'vazio'}, vazio)] : []));
  if (trocando || !cheia || calmo() || !el.offsetParent) return;
  for (const n of el.children) {
    if (!n.dataset.id) continue;
    if (!tinha.has(n.dataset.id)) { n.animate([{opacity: 0, transform: 'translateY(8px)'}, {opacity: 1, transform: 'none'}], {duration: 250, easing: CURVA.entra}); continue; }
    const d = tinha.get(n.dataset.id) - n.getBoundingClientRect().top;
    if (Math.abs(d) > 1) n.animate([{transform: `translateY(${d}px)`}, {transform: 'none'}], {duration: 250, easing: CURVA.anda});
  }
}
/* rodinha de espera: a lista é refeita a cada novidade; a fase vem do relógio, para o giro não voltar ao começo */
function andando(t) { const el = h('div', {class: 'anda'}, t); el.style.setProperty('--fase', -(performance.now() % 1000) + 'ms'); return el; }
'''+j[k:]
r("r.nome.startsWith('login')).map(cartaoRotina)","r.nome.startsWith('login')).map(r => comId(cartaoRotina(r), r.id))")
r("""  topo.classList.toggle('lendo', !!(E.agora.rodando || E.agora.navegador || E.agora.claude) && !E.agora.precisa);
  topo.classList.toggle('espera', !!(E.agora.precisa || pr.length) && !topo.classList.contains('lendo'));
""","""  ritmo(!!(E.agora.rodando || E.agora.navegador || E.agora.claude) && !E.agora.precisa);
""")
r("  const topo = $('.topo');\n","")
r("  $('#n-precisa').hidden = !pr.length; $('#n-precisa').textContent = pr.length;","  if ($('#n-precisa').textContent !== String(pr.length || '')) { $('#n-precisa').hidden = !pr.length; $('#n-precisa').textContent = pr.length || ''; capsula(false); }")
r("""  $$('[data-tela]').forEach(s => { s.hidden = s.dataset.tela !== nova; });
""","""  $$('[data-tela]').forEach(s => { s.hidden = s.dataset.tela !== nova; });
""")
i=j.index("function ir(nova) {"); k=j.index("let caiu = false;")
j=j[:i]+'''/* Cápsula: mede a aba escolhida e vai até ela. Sem animar quando só a largura mudou (fonte, tema, janela). */
function capsula(anima) {
  const nav = $('#abas'), b = nav.querySelector('.on'), ind = $('#ind');
  if (!b) return;
  if (!anima) nav.classList.remove('pronta');
  if (!anima) ind.replaceChildren(...$$('#abas button').map(x => { const c = h('span', {class: 'pl'}); c.innerHTML = x.innerHTML; c.querySelectorAll('[id]').forEach(y => y.removeAttribute('id')); return c; }));
  const rb = b.getBoundingClientRect(), ri = ind.getBoundingClientRect();
  ind.style.clipPath = Caras.nova() ? Caras.recorte(ri, rb) : `inset(${rb.top - ri.top}px ${ri.right - rb.right}px ${ri.bottom - rb.bottom}px ${rb.left - ri.left}px round ${rb.height / 2}px)`;
  if (!anima) void ind.offsetWidth;
  nav.classList.add('pronta'); nav.classList.toggle('rola', nav.scrollWidth > nav.clientWidth + 1);
  const l = b.offsetLeft - 4, r = l + b.offsetWidth + 8;   // janela estreita: a linha das abas rola até a escolhida
  if (l < nav.scrollLeft || r > nav.scrollLeft + nav.clientWidth) nav.scrollTo({left: l < nav.scrollLeft ? l : r - nav.clientWidth, behavior: anima && !calmo() ? 'smooth' : 'auto'});
}
function ir(nova, junto) {   // junto: a cara inteira já está se dissolvendo na outra, e a tela não desliza
  const bs = $$('#abas button'), de = bs.findIndex(b => b.dataset.aba === aba), para = bs.findIndex(b => b.dataset.aba === nova), primeira = !aba;
  aba = nova; Caras.vestir(nova);
  $$('[data-tela]').forEach(s => { s.hidden = s.dataset.tela !== nova; });
  bs.forEach(b => { b.classList.toggle('on', b.dataset.aba === nova); b.setAttribute('aria-selected', b.dataset.aba === nova); });
  capsula(!primeira && !junto);
  $('#tela').scrollTo(0, 0); trocando = true; desenhar(true); trocando = false;
  if (primeira || junto || de === para || calmo()) return;
  // a tela nova chega do lado da aba clicada, junto com a cápsula
  $(`[data-tela="${nova}"]`).animate([{opacity: 0, transform: `translateX(${Math.sign(para - de) * 16}px)`}, {opacity: 1, transform: 'none'}], {duration: 250, easing: CURVA.entra});
}
'''+j[k:]
r("$('#tema').addEventListener('click', () => { aplicarTema(mostrarTema()[0]); mostrarTema(); });","""$('#tema').addEventListener('click', () => {
  const muda = () => { aplicarTema(mostrarTema()[0], true); mostrarTema(); Caras.trocouTema(); };
  if (document.startViewTransition && !calmo()) document.startViewTransition(muda); else muda();   // um tema se dissolve no outro
});""")
i=j.index("/* ---------------------------------------------------------------- abertura */"); k=j.index("\natualizar();\nlet batida")
j=j[:i]+'''/* ---------------------------------------------------------------- avatar */
/* Lê como gente lê: o olhar pousa em cada palavra, salta para a seguinte e, no fim da linha, volta de uma vez para o começo da linha de baixo.
   São três linhas, e a última acaba antes, como num parágrafo. Enquanto pousa, ainda desliza um pouco, para nunca travar. O passeio cabe dentro da lente. */
const LEITURA = (() => {
  const POUSO = 230, SALTO = 190, VOLTA = 340, DESLIZE = .5, vao = 2 * DX_ / 3, q = [];
  let t = 0;
  const marca = (x, y, easing) => q.push({t, transform: `translate(${x.toFixed(2)}px,${y}px)`, easing});
  [[-DY_, 4], [0, 4], [DY_, 3]].forEach(([y, palavras]) => {
    for (let i = 0; i < palavras; i++) {
      const x = -DX_ + i * vao, fim = i === palavras - 1;
      marca(x, y, 'linear'); t += POUSO;
      marca(x + (fim ? 0 : DESLIZE), y, 'cubic-bezier(.45,0,.25,1)'); t += fim ? VOLTA : SALTO;
    }
  });
  marca(-DX_, -DY_, 'linear');
  return {quadros: q.map(({t: em, ...k}) => ({...k, offset: em / t})), duracao: t};
})();
let olhos = [], passo = 1;
const ler = espera => { if (!calmo() && !Caras.nova()) olhos = $$('.oculos .olhar').map(o => o.animate(LEITURA.quadros, {duration: LEITURA.duracao, delay: espera, iterations: Infinity, fill: 'backwards'})); };
function ritmo(trabalhando) {   // trabalhando, lê mais depressa; o ritmo muda sem o olhar pular de lugar
  const novo = trabalhando ? 1.5 : 1;
  if (novo !== passo) { passo = novo; olhos.forEach(a => a.updatePlaybackRate(novo)); }
}

/* ---------------------------------------------------------------- abertura */
const inicio = Date.now(), corpo = document.body;
let aberto = false;
function medir() {   // onde o óculos fica grande e quanto a assinatura anda: tudo sai da posição final
  if (aberto) return;
  $('#assinatura').style.setProperty('--px', Math.round(2 * devicePixelRatio) / devicePixelRatio + 'px');
  const o = $('#oculos'), c = $('#cena').getBoundingClientRect(), a = $('#assinatura'), n = $('#ass-nucleo');
  o.style.transform = 'none'; const r = o.getBoundingClientRect(); o.style.transform = '';
  const x = r.left + r.width / 2, y = r.top + r.height / 2;
  const k = Math.min(c.width * .56 / 70, c.height * .4 / 28);
  corpo.style.setProperty('--grande', `translate(${c.width / 2 - x}px,${c.height / 2 - y}px) scale(${k})`);
  const ra = a.getBoundingClientRect(), rn = n.getBoundingClientRect(), nx = (rn.left + rn.width / 2 - ra.left) * a.offsetWidth / ra.width;
  a.style.setProperty('--nx', nx + 'px'); a.style.setProperty('--dx', a.offsetWidth / 2 - nx + 'px');
}
function revelar(direto) {
  if (aberto) return;
  aberto = true; removeEventListener('resize', medir);
  try { sessionStorage.setItem('ono-aberto', '1'); } catch { /* sem armazenamento: só repete a abertura */ }
  const cena = $('#cena');
  if (direto) { corpo.classList.remove('abrindo'); cena.remove(); return; }
  // O óculos e o nome já são os do canto: só voltam para casa, juntos, na mesma curva. Não há troca de peça no fim.
  const o = $('#oculos'), de = getComputedStyle(o).transform, voos = [['#ia-voa', '#h-ia'], ['.t5', '#h-n']].filter(v => $(v[1]).offsetWidth).map(([s, d]) => [$(s), $(d), $(s).getBoundingClientRect(), $(d).getBoundingClientRect()]);
  corpo.classList.remove('abrindo');
  const viagem = {duration: 850, easing: CURVA.viagem, fill: 'backwards'};
  o.animate([{transform: de}, {transform: 'none'}], viagem);
  voos.forEach(([sai, chega, a, b]) => {   // I.A e N sobem da assinatura no mesmo passo
    sai.style.visibility = 'hidden';
    chega.animate([{transform: `translate(${a.left - b.left}px,${a.top - b.top}px) scale(${a.width / b.width})`}, {transform: 'none'}], viagem);
  });
  // quando o N pousa, os dois O nascem encostados nele e abrem, um para cada lado, com a mesma medida: meia letra
  [['#h-o1', 50], ['#h-o2', -50]].forEach(([s, x]) => $(s).animate([{opacity: 0, transform: `translateX(${x}%) scale(.5)`}, {opacity: 1, transform: 'none'}], {duration: 600, delay: viagem.duration, easing: CURVA.entra, fill: 'backwards'}));
  const surge = (els, atraso, y, dur) => els.forEach((e, i) => e.animate([{opacity: 0, transform: `translateY(${y}px)`}, {opacity: 1, transform: 'none'}], {duration: dur, delay: atraso + i * 60, easing: CURVA.entra, fill: 'backwards'}));
  surge([$('#h-dp'), $('#situacao'), $('#versao'), $('#linha'), $('#tema')].filter(e => e.offsetWidth), 720, 0, 250);
  surge([$('#abas'), $('#aviso'), $('main')].filter(e => e.offsetWidth), 600, 16, 450);
  cena.animate([{opacity: 1}, {opacity: 0}], {duration: 350, fill: 'forwards'}).onfinish = () => cena.remove();
}
document.fonts.ready.then(() => { capsula(false); medir(); });
addEventListener('resize', () => capsula(false));
{ const nav = $('#abas'), pontas = () => { nav.style.setProperty('--fe', Math.min(24, nav.scrollLeft) + 'px'); nav.style.setProperty('--fd', Math.min(24, Math.max(0, nav.scrollWidth - nav.clientWidth - nav.scrollLeft)) + 'px'); };   // só esmaece o lado que tem mais abas
  nav.addEventListener('scroll', pontas, {passive: true}); new ResizeObserver(pontas).observe(nav); $$('#abas button').forEach(b => new ResizeObserver(pontas).observe(b)); pontas(); }
{ const o = new ResizeObserver(() => capsula(false)); $$('#abas button').forEach(b => o.observe(b)); }   // fonte, tema ou contador mudam a largura das abas
let jaViu = false;
try { jaViu = !!sessionStorage.getItem('ono-aberto'); } catch { /* idem */ }
if (jaViu || calmo()) { ler(0); revelar(true); }
else {
  medir(); ler(3500); addEventListener('resize', medir);
  atualizar().finally(() => setTimeout(revelar, Math.max(0, 6400 - (Date.now() - inicio))));
  ['keydown', 'pointerdown'].forEach(t => addEventListener(t, () => revelar(), {once: true}));   // quem tem pressa pula
}
'''.replace('DX_',str(O.DX)).replace('DY_',str(O.DY))+j[k:]
(P/'ono.js').write_text(j,encoding='utf-8')

# ícone: um para cada tema; o do programa e do atalho é o linear
def icone(fundo, desenho, css): return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><style>.traco{{fill:none;stroke-linecap:round;stroke-linejoin:round}}{css}</style><rect width="64" height="64" rx="14" fill="{fundo}"/><g transform="translate(32 32) scale({28/O.MX:.4f})">{desenho}</g></svg>'
(P/'icone.svg').write_text(icone('#060606',O.linear(),'.traco{stroke:#dcdcdc}.cheio{fill:#dcdcdc}.iris{fill:#1a1a1a}.luz{fill:#fff}.estrela{fill:#b5b5b5;opacity:.7}'))
for t,(f,pa,ti,ar) in {'jg-escuro':('#121b2b','#18243a','#faf8f2','#bea152'),'jg-claro':('#faf8f2','#faf8f2','#233954','#bea152'),'editorial-claro':('#faf9f5','#faf9f5','#141413','#d97757'),'editorial-escuro':('#1a1918','#262624','#faf9f5','#d97757')}.items():
    (P/f'icone-{t}.svg').write_text(icone(f,O.oculos(quadros=1),f'.traco{{stroke:{ti}}}.papel{{fill:{pa}}}.pupila{{fill:{ti};stroke:none}}.ponto{{fill:{pa};stroke:{ti}}}.estrela{{fill:{ar};opacity:.9}}'))
t=(B/'tema.js').read_text(encoding='utf-8')
i=t.index('const TEMAS'); t=t[:i]+"""const TEMAS = [['claro', 'Claro'], ['escuro', 'Escuro'], ['', 'Ai Meu Deus'], ['editorial-claro', 'Acerola'], ['editorial-escuro', 'Goiaba'], ['jg-claro', 'Morango'], ['jg-escuro', 'Abacaxi']];
function aplicarTema(id, guardar) {
  const d = document.documentElement.dataset, nova = id === 'claro' || id === 'escuro';   // Claro e Escuro são a identidade nova: três caras, conforme a aba. Os outros cinco ficam como sempre foram.
  if (id && !nova) d.tema = id; else delete d.tema;
  if (nova) { d.luz = id; d.cara = d.cara || 'a'; } else { delete d.luz; delete d.cara; }
  document.getElementById('icone').href = id && !nova ? `icone-${id}.svg` : 'icone.svg';   // a janela usa o ícone do tema
  if (guardar) try { localStorage.setItem('ono-identidade', id); } catch { /* sem armazenamento: volta ao padrão na próxima vez */ }
}
let temaGuardado = null;
try { temaGuardado = localStorage.getItem('ono-identidade'); } catch { /* idem */ }
aplicarTema(TEMAS.some(t => t[0] === temaGuardado) ? temaGuardado : 'claro');
"""
(P/'tema.js').write_text(t,encoding='utf-8')
