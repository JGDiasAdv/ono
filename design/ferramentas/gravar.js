// Grava uma prévia instante por instante, com o relógio da página parado e levado por fora.
//   node gravar.js <endereço> <saida.gif ou -> <t0> <t1> <passo ms> <escala> <porta> <pasta do perfil> [tema] [largura] [altura]
// Variáveis: FOTOS=<pasta> guarda também um PNG de cada instante (q-000000.png); CADA=<n> guarda um PNG a cada n quadros.
// O relógio de mentira troca Date.now, performance.now, setTimeout, setInterval e requestAnimationFrame antes de a página
// carregar; a cada passo, os temporizadores vencidos rodam, as animações do CSS e do SVG vão para o instante pedido e o
// desenho das letras é chamado uma vez. As contas do PNG, da paleta e do GIF são as do gravar-gif.js, que fica ao lado deste arquivo.
'use strict';
const { spawn } = require('child_process'), fs = require('fs'), path = require('path');
const [, , URL0, SAIDA, T0, T1, PASSO, ESCALA, PORTA, PERFIL, TEMA, LARG, ALT] = process.argv;
const fonte = fs.readFileSync(path.join(__dirname, 'gravar-gif.js'), 'utf8');
const { png, chaves, paleta, gif } = new Function('require', 'process',
  fonte.slice(fonte.indexOf('const { spawn }'), fonte.indexOf('async function main()')) + '\nreturn { png: png, chaves: chaves, paleta: paleta, gif: gif };')(require, { argv: [], env: {} });
const t0 = +T0, t1 = +T1, passo = +PASSO || 50, escala = +ESCALA || .5, porta = +PORTA || 48310, W = +LARG || 1000, H = +ALT || 760;
const FOTOS = process.env.FOTOS || '', CADA = +process.env.CADA || 1;
const CHROME = 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';
const espera = ms => new Promise(r => setTimeout(r, ms));

const RELOGIO = `(function(){
  var T=0,timers=[],seq=0,rafs=[],RD=Date.now(),nasc=new Map(),acab=new Set();
  window.__realST=window.setTimeout.bind(window);window.__realRAF=window.requestAnimationFrame.bind(window);
  Date.now=function(){return RD+T};
  try{performance.now=function(){return T}}catch(e){}
  window.setTimeout=function(f,ms){var id=++seq,a=Array.prototype.slice.call(arguments,2);timers.push({id:id,t:T+(+ms||0),f:f,a:a});return id};
  window.clearTimeout=function(id){timers=timers.filter(function(x){return x.id!==id})};
  window.setInterval=function(f,ms){var id=++seq;ms=Math.max(1,+ms||0);(function arma(q){timers.push({id:id,t:q,f:function(){arma(q+ms);f()},a:[]})})(T+ms);return id};
  window.clearInterval=window.clearTimeout;
  window.requestAnimationFrame=function(f){var id=++seq;rafs.push({id:id,f:f});return id};
  window.cancelAnimationFrame=function(id){rafs=rafs.filter(function(x){return x.id!==id})};
  window.__emT=0;window.__erros=[];
  window.addEventListener('error',function(e){window.__erros.push(String(e.message))});
  window.__vai=function(t){
    var g=0,k,i,d;
    for(;;){k=-1;for(i=0;i<timers.length;i++)if(timers[i].t<=t&&(k<0||timers[i].t<timers[k].t))k=i;if(k<0||++g>5000)break;d=timers.splice(k,1)[0];if(d.t>T)T=d.t;window.__emT=T;try{if(typeof d.f==='function')d.f.apply(null,d.a)}catch(e){window.__erros.push('temporizador: '+e.message)}}
    T=t;window.__emT=t;
    window.__adota(t);
    document.querySelectorAll('svg').forEach(function(s){if(s.ownerSVGElement)return;try{s.pauseAnimations();s.setCurrentTime(t/1000)}catch(e){}});
    var r=rafs;rafs=[];r.forEach(function(x){try{x.f(t)}catch(e){window.__erros.push('quadro: '+e.message)}});
  };
  window.__adota=function(t){
    if(t==null)t=T;
    document.getAnimations().forEach(function(a){
      if(acab.has(a))return;
      if(!nasc.has(a)){nasc.set(a,t);try{a.pause()}catch(e){}}
      var fim=a.effect?a.effect.getComputedTiming().endTime:Infinity,q=t-nasc.get(a);
      try{if(isFinite(fim)&&q>=fim){acab.add(a);a.finish()}else a.currentTime=q}catch(e){}
    });
  };
})();`;

async function main() {
  if (FOTOS) { fs.mkdirSync(FOTOS, { recursive: true }); for (const f of fs.readdirSync(FOTOS)) if (/^q-\d+\.png$/.test(f)) fs.unlinkSync(path.join(FOTOS, f)); }
  const ch = spawn(CHROME, ['--headless=new', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--hide-scrollbars', '--no-first-run', '--user-data-dir=' + PERFIL, '--remote-debugging-port=' + porta, `--window-size=${W},${H}`, 'about:blank'], { stdio: 'ignore' });
  try {
    let alvo;
    for (let i = 0; i < 80 && !alvo; i++) { await espera(250); try { alvo = (await (await fetch(`http://127.0.0.1:${porta}/json/list`)).json()).find(x => x.type === 'page'); } catch (e) {} }
    if (!alvo) throw new Error('o Chrome não respondeu');
    const ws = new WebSocket(alvo.webSocketDebuggerUrl);
    await new Promise((ok, erro) => { ws.onopen = ok; ws.onerror = () => erro(new Error('não conectou ao Chrome')); });
    let n = 0; const pend = new Map(), erros = []; let carregou = null;
    ws.onmessage = e => {
      const m = JSON.parse(e.data), p = m.id && pend.get(m.id);
      if (p) { pend.delete(m.id); m.error ? p.erro(new Error(m.error.message)) : p.ok(m.result); return; }
      if (m.method === 'Page.loadEventFired' && carregou) { carregou(); carregou = null; }
      if (m.method === 'Runtime.exceptionThrown') erros.push(m.params.exceptionDetails.exception && m.params.exceptionDetails.exception.description || m.params.exceptionDetails.text);
    };
    const cdp = (metodo, params) => new Promise((ok, erro) => { const id = ++n; pend.set(id, { ok, erro }); ws.send(JSON.stringify({ id, method: metodo, params: params || {} })); });
    const js = async (expr, promessa) => {
      const r = await cdp('Runtime.evaluate', { expression: expr, awaitPromise: !!promessa, returnByValue: true });
      if (r.exceptionDetails) throw new Error('na página: ' + (r.exceptionDetails.exception && r.exceptionDetails.exception.description || r.exceptionDetails.text));
      return r.result.value;
    };
    await cdp('Page.enable'); await cdp('Runtime.enable');
    await cdp('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: +process.env.DPR || 1, mobile: false });   // DPR=1.25 confere o zoom de 125% do Windows
    await cdp('Page.addScriptToEvaluateOnNewDocument', { source: `try{localStorage.clear();${TEMA && TEMA !== 'padrao' ? `localStorage.setItem('liz-tema','${TEMA}');` : ''}${process.env.ANTES_JS || ''}}catch(e){}` + RELOGIO });
    const p = new Promise(r => { carregou = r; }); await cdp('Page.navigate', { url: URL0 }); await p;
    await espera(1800);                                   // as fontes e os desenhos chegam de verdade; o relógio da página está parado no zero
    const lista = []; let w = 0, h = 0, k = 0;
    for (let t = 0; t <= t1 + .5; t += passo, k++) {
      await js(`__vai(${t})`); await js(`__adota()`);
      if (t < t0 - .5) { if (k % 6 === 0) await js(`new Promise(function(r){__realST(r,15)})`, true); continue; }
      await js(`new Promise(function(r){var f=0,ok=function(){if(!f){f=1;r(1)}};__realRAF(function(){__realRAF(ok)});__realST(ok,300)})`, true);
      const s = await cdp('Page.captureScreenshot', { format: 'png', clip: (function () { var r = (process.env.RECORTE || '').split(',').map(Number); return r.length === 4 && r.every(isFinite) ? { x: r[0], y: r[1], width: r[2], height: r[3], scale: escala } : { x: 0, y: 0, width: W, height: H, scale: escala }; })() });
      const buf = Buffer.from(s.data, 'base64');
      if (FOTOS && lista.length % CADA === 0) fs.writeFileSync(path.join(FOTOS, 'q-' + String(Math.round(t)).padStart(6, '0') + '.png'), buf);
      if (SAIDA && SAIDA !== '-') { const im = png(buf); if (!w) { w = im.w; h = im.h; } lista.push(chaves(im)); } else lista.push(0);
    }
    const errosPagina = await js(`(window.__erros||[]).join(' | ')`);
    await cdp('Browser.close').catch(() => {});
    if (SAIDA && SAIDA !== '-') {
      const r = gif(lista, w, h, paleta(), Math.round(passo / 10));
      fs.writeFileSync(SAIDA, r.arquivo);
      console.log(`${SAIDA}: ${lista.length} fotos, ${r.quadros} quadros, ${w} x ${h}, ${(r.arquivo.length / 1048576).toFixed(1)} MB`);
    } else console.log(`${lista.length} fotos em ${FOTOS}`);
    console.log('erros na página: ' + ([...erros, errosPagina].filter(Boolean).join(' | ') || 'nenhum'));
  } finally { try { ch.kill(); } catch (e) {} }
}
main().then(() => process.exit(0), e => { console.error('ERRO: ' + e.message); process.exit(1); });
