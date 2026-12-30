// Tira uma foto de uma página (ou de um SVG) num Chrome sem janela.
//   node foto.js <endereço> <saida.png> <largura> <altura> <escala> <porta> <pasta do perfil> [transparente] [espera ms]
'use strict';
const { spawn } = require('child_process'), fs = require('fs');
const [, , URL0, SAIDA, LARG, ALT, ESCALA, PORTA, PERFIL, TRANSP, ESPERA] = process.argv;
const CHROME = 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe', W = +LARG, H = +ALT, porta = +PORTA;
const espera = ms => new Promise(r => setTimeout(r, ms));
async function main() {
  const ch = spawn(CHROME, ['--headless=new', '--hide-scrollbars', '--no-first-run', '--disable-gpu', '--user-data-dir=' + PERFIL, '--remote-debugging-port=' + porta, `--window-size=${W},${H}`, 'about:blank'], { stdio: 'ignore' });
  try {
    let alvo;
    for (let i = 0; i < 80 && !alvo; i++) { await espera(250); try { alvo = (await (await fetch(`http://127.0.0.1:${porta}/json/list`)).json()).find(x => x.type === 'page'); } catch (e) {} }
    if (!alvo) throw new Error('o Chrome não respondeu');
    const ws = new WebSocket(alvo.webSocketDebuggerUrl);
    await new Promise((ok, erro) => { ws.onopen = ok; ws.onerror = () => erro(new Error('não conectou')); });
    let n = 0; const pend = new Map(), erros = []; let carregou = null;
    ws.onmessage = e => { const m = JSON.parse(e.data), p = m.id && pend.get(m.id); if (p) { pend.delete(m.id); m.error ? p.erro(new Error(m.error.message)) : p.ok(m.result); return; }
      if (m.method === 'Page.loadEventFired' && carregou) { carregou(); carregou = null; }
      if (m.method === 'Runtime.exceptionThrown') erros.push(m.params.exceptionDetails.exception && m.params.exceptionDetails.exception.description || m.params.exceptionDetails.text); };
    const cdp = (metodo, params) => new Promise((ok, erro) => { const id = ++n; pend.set(id, { ok, erro }); ws.send(JSON.stringify({ id, method: metodo, params: params || {} })); });
    await cdp('Page.enable'); await cdp('Runtime.enable');
    await cdp('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: +ESCALA || 1, mobile: false });
    if (TRANSP === 'transparente') await cdp('Emulation.setDefaultBackgroundColorOverride', { color: { r: 0, g: 0, b: 0, a: 0 } });
    if (process.env.REDUZ) await cdp('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-reduced-motion', value: 'reduce' }] });   // "movimento reduzido" ligado
    // ANTES=arquivo.js roda antes dos scripts da página (ex.: escolher o tema); DEPOIS=arquivo.js roda depois de carregar
    if (process.env.ANTES) await cdp('Page.addScriptToEvaluateOnNewDocument', { source: fs.readFileSync(process.env.ANTES, 'utf8') });
    const p = new Promise(r => { carregou = r; }); await cdp('Page.navigate', { url: URL0 }); await p;
    if (process.env.DEPOIS) { await espera(+process.env.DEPOIS_ESPERA || 300); const r = await cdp('Runtime.evaluate', { expression: fs.readFileSync(process.env.DEPOIS, 'utf8'), awaitPromise: true, returnByValue: true }); if (r.exceptionDetails) erros.push('DEPOIS: ' + (r.exceptionDetails.exception && r.exceptionDetails.exception.description || r.exceptionDetails.text)); else if (r.result && r.result.value !== undefined) console.log('DEPOIS -> ' + JSON.stringify(r.result.value)); }
    await espera(+ESPERA || 400);
    const s = await cdp('Page.captureScreenshot', { format: 'png', clip: { x: 0, y: 0, width: W, height: H, scale: 1 } });
    fs.writeFileSync(SAIDA, Buffer.from(s.data, 'base64'));
    console.log(SAIDA + (erros.length ? '  ERROS: ' + erros.join(' | ') : ''));
    await cdp('Browser.close').catch(() => {});
  } finally { try { ch.kill(); } catch (e) {} }
}
main().then(() => process.exit(0), e => { console.error('ERRO: ' + e.message); process.exit(1); });
