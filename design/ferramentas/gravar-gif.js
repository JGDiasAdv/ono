// Grava a prévia da entrada do Dia num GIF, instante por instante (a página fica parada e é levada de tempo em tempo).
//   node gravar-gif.js <endereço com &t=0> <saida.gif> <t0> <t1> <passo em ms> <escala> <porta> <pasta do perfil>
// Abre um Chrome sem janela só para isto e fecha no fim. Sem pacotes: PNG, paleta e GIF são feitos aqui.
'use strict';
const { spawn } = require('child_process'), zlib = require('zlib'), fs = require('fs');
const [, , URL0, SAIDA, T0, T1, PASSO, ESCALA, PORTA, PERFIL, RECORTE] = process.argv;   // RECORTE (opcional): x,y,largura,altura
const REC = RECORTE ? RECORTE.split(',').map(Number) : null;
let t1 = +T1;   // T1 também pode ser "fim+2500": conta a partir do fim da entrada
const t0 = +T0, passo = +PASSO || 50, escala = +ESCALA || .6, porta = +PORTA || 47995;
const CHROME = 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';
const W = 1366, H = 768, SEGURA = 250;   // o último quadro fica 2,5 s antes de repetir
const espera = ms => new Promise(r => setTimeout(r, ms));

function png(buf) {
  let p = 8, w = 0, h = 0, ct = 0; const idat = [];
  while (p < buf.length) {
    const len = buf.readUInt32BE(p), tipo = buf.toString('latin1', p + 4, p + 8), d = buf.subarray(p + 8, p + 8 + len);
    if (tipo === 'IHDR') { w = d.readUInt32BE(0); h = d.readUInt32BE(4); ct = d[9]; if (d[8] !== 8 || d[12]) throw new Error('PNG fora do esperado'); }
    else if (tipo === 'IDAT') idat.push(d); else if (tipo === 'IEND') break;
    p += 12 + len;
  }
  const bpp = ct === 6 ? 4 : ct === 2 ? 3 : 0; if (!bpp) throw new Error('PNG de tipo ' + ct);
  const raw = zlib.inflateSync(Buffer.concat(idat)), lin = w * bpp, out = Buffer.alloc(h * lin);
  for (let y = 0; y < h; y++) {
    const f = raw[y * (lin + 1)], s = y * (lin + 1) + 1, o = y * lin;
    for (let x = 0; x < lin; x++) {
      const a = x >= bpp ? out[o + x - bpp] : 0, b = y ? out[o - lin + x] : 0, c = x >= bpp && y ? out[o - lin + x - bpp] : 0;
      let v = raw[s + x];
      if (f === 1) v += a; else if (f === 2) v += b; else if (f === 3) v += (a + b) >> 1;
      else if (f === 4) { const q = a + b - c, pa = Math.abs(q - a), pb = Math.abs(q - b), pc = Math.abs(q - c); v += pa <= pb && pa <= pc ? a : pb <= pc ? b : c; }
      out[o + x] = v & 255;
    }
  }
  return { w, h, bpp, px: out };
}

// cores: cada ponto vira uma chave de 15 bits; as chaves usadas são repartidas em 255 caixas (corte pela mediana)
const cont = new Float64Array(32768), sr = new Float64Array(32768), sg = new Float64Array(32768), sb = new Float64Array(32768);
function chaves(im) {
  const n = im.w * im.h, k = new Uint16Array(n), px = im.px, bpp = im.bpp;
  for (let i = 0, j = 0; i < n; i++, j += bpp) {
    const r = px[j], g = px[j + 1], b = px[j + 2], c = (r >> 3) << 10 | (g >> 3) << 5 | (b >> 3);
    k[i] = c; cont[c]++; sr[c] += r; sg[c] += g; sb[c] += b;
  }
  return k;
}
function paleta() {
  const canal = [c => c >> 10, c => (c >> 5) & 31, c => c & 31];
  const mede = cx => {
    let peso = 0, eixo = 0, faixa = -1;
    for (let e = 0; e < 3; e++) { let mi = 32, ma = -1; for (const c of cx.ks) { const v = canal[e](c); if (v < mi) mi = v; if (v > ma) ma = v; } if (ma - mi > faixa) { faixa = ma - mi; eixo = e; } }
    for (const c of cx.ks) peso += cont[c];
    cx.peso = peso; cx.eixo = eixo; cx.faixa = faixa; cx.nota = cx.ks.length > 1 ? (faixa + 1) * Math.pow(peso, .4) : -1;
    return cx;
  };
  const usadas = []; for (let c = 0; c < 32768; c++) if (cont[c]) usadas.push(c);
  const caixas = [mede({ ks: usadas })];
  while (caixas.length < 255) {
    let m = -1; for (let i = 0; i < caixas.length; i++) if (caixas[i].nota > 0 && (m < 0 || caixas[i].nota > caixas[m].nota)) m = i;
    if (m < 0) break;
    const cx = caixas[m], f = canal[cx.eixo]; cx.ks.sort((a, b) => f(a) - f(b));
    let soma = 0, corte = 1; for (let i = 0; i < cx.ks.length - 1; i++) { soma += cont[cx.ks[i]]; corte = i + 1; if (soma >= cx.peso / 2) break; }
    caixas.splice(m, 1, mede({ ks: cx.ks.slice(0, corte) }), mede({ ks: cx.ks.slice(corte) }));
  }
  const cores = Buffer.alloc(768), mapa = new Uint8Array(32768);
  caixas.forEach((cx, i) => {
    let r = 0, g = 0, b = 0; for (const c of cx.ks) { r += sr[c]; g += sg[c]; b += sb[c]; mapa[c] = i; }
    cores[i * 3] = Math.round(r / cx.peso); cores[i * 3 + 1] = Math.round(g / cx.peso); cores[i * 3 + 2] = Math.round(b / cx.peso);
  });
  return { cores, mapa };
}

function lzw(dados) {
  const LIMPA = 256, FIM = 257; let prox = FIM + 1, bits = 9, acc = 0, nb = 0, tab = new Map();
  const out = [];
  const poe = c => { acc |= c << nb; nb += bits; while (nb >= 8) { out.push(acc & 255); acc >>>= 8; nb -= 8; } };
  poe(LIMPA);
  let p = dados[0];
  for (let i = 1; i < dados.length; i++) {
    const b = dados[i], k = p << 8 | b, c = tab.get(k);
    if (c !== undefined) { p = c; continue; }
    poe(p);
    if (prox === 4096) { poe(LIMPA); prox = FIM + 1; bits = 9; tab = new Map(); }
    else { if (prox >= 1 << bits) bits++; tab.set(k, prox++); }
    p = b;
  }
  poe(p); poe(FIM); if (nb > 0) out.push(acc & 255);
  return Buffer.from(out);
}

function gif(lista, w, h, pal, atraso) {
  const partes = [], u16 = n => Buffer.from([n & 255, n >> 8]);
  partes.push(Buffer.from('GIF89a', 'latin1'), u16(w), u16(h), Buffer.from([0xF7, 0, 0]), pal.cores);
  partes.push(Buffer.from([0x21, 0xFF, 0x0B]), Buffer.from('NETSCAPE2.0', 'latin1'), Buffer.from([3, 1, 0, 0, 0]));
  const qs = []; let ant = null;
  lista.forEach((k, n) => {
    const idx = new Uint8Array(w * h); for (let i = 0; i < idx.length; i++) idx[i] = pal.mapa[k[i]];
    if (!ant) { qs.push({ x: 0, y: 0, w, h, d: idx, t: atraso, vazado: false }); ant = idx; return; }
    let x0 = w, y0 = h, x1 = -1, y1 = -1;
    for (let y = 0, i = 0; y < h; y++) for (let x = 0; x < w; x++, i++) if (idx[i] !== ant[i]) { if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
    if (x1 < 0) { qs[qs.length - 1].t += atraso; return; }   // nada mudou: o quadro anterior fica mais tempo
    const cw = x1 - x0 + 1, chh = y1 - y0 + 1, d = new Uint8Array(cw * chh);
    for (let y = 0; y < chh; y++) for (let x = 0; x < cw; x++) { const i = (y0 + y) * w + x0 + x; d[y * cw + x] = idx[i] === ant[i] ? 255 : idx[i]; }
    qs.push({ x: x0, y: y0, w: cw, h: chh, d, t: atraso, vazado: true }); ant = idx;
  });
  qs[qs.length - 1].t += SEGURA;
  for (const q of qs) {
    partes.push(Buffer.from([0x21, 0xF9, 4, 4 | (q.vazado ? 1 : 0)]), u16(q.t), Buffer.from([255, 0]));
    partes.push(Buffer.from([0x2C]), u16(q.x), u16(q.y), u16(q.w), u16(q.h), Buffer.from([0, 8]));
    const z = lzw(q.d);
    for (let i = 0; i < z.length; i += 255) { const n = Math.min(255, z.length - i); partes.push(Buffer.from([n]), z.subarray(i, i + n)); }
    partes.push(Buffer.from([0]));
  }
  partes.push(Buffer.from([0x3B]));
  return { arquivo: Buffer.concat(partes), quadros: qs.length };
}

async function main() {
  const ch = spawn(CHROME, ['--headless=new', '--disable-gpu', '--hide-scrollbars', '--no-first-run', '--user-data-dir=' + PERFIL, '--remote-debugging-port=' + porta, `--window-size=${W},${H}`, 'about:blank'], { stdio: 'ignore' });
  try {
    let alvo;
    for (let i = 0; i < 80 && !alvo; i++) { await espera(250); try { alvo = (await (await fetch(`http://127.0.0.1:${porta}/json/list`)).json()).find(x => x.type === 'page'); } catch (e) {} }
    if (!alvo) throw new Error('o Chrome não respondeu');
    const ws = new WebSocket(alvo.webSocketDebuggerUrl);
    await new Promise((ok, erro) => { ws.onopen = ok; ws.onerror = e => erro(new Error('não conectou ao Chrome: ' + (e.message || e.type))); });
    let n = 0; const pend = new Map();
    ws.onmessage = e => { const m = JSON.parse(e.data), p = m.id && pend.get(m.id); if (p) { pend.delete(m.id); m.error ? p.erro(new Error(m.error.message)) : p.ok(m.result); } };
    const cdp = (metodo, params) => new Promise((ok, erro) => { const id = ++n; pend.set(id, { ok, erro }); ws.send(JSON.stringify({ id, method: metodo, params: params || {} })); });
    const js = async (expr, promessa) => {
      const r = await cdp('Runtime.evaluate', { expression: expr, awaitPromise: !!promessa, returnByValue: true });
      if (r.exceptionDetails) throw new Error('na página: ' + (r.exceptionDetails.exception && r.exceptionDetails.exception.description || r.exceptionDetails.text));
      return r.result.value;
    };
    await cdp('Page.enable');
    await cdp('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: 1, mobile: false });
    await cdp('Page.navigate', { url: URL0 });
    for (let i = 0; ; i++) { await espera(250); if (await js('!!window.DiaEntrada')) break; if (i > 80) throw new Error('a página não ficou pronta'); }
    await espera(400);   // se a janela mudou de tamanho na carga, a página monta de novo
    const FIMP = await js('DiaEntrada.fim');
    if (/^fim/.test(T1)) t1 = Math.round(FIMP + (+T1.slice(3) || 0));
    console.log(`fim da entrada: ${Math.round(FIMP)} ms; grava de ${t0} a ${t1}`);
    // o grão do fundo da abertura muda de ponto em ponto e incharia o GIF: fica de fora só na gravação
    await js(`(function(){var s=document.createElement('style');s.textContent='.cena .grao{display:none!important}';document.head.appendChild(s)})()`);
    // GIF_ANTES (opcional): arquivo de script rodado na página antes de gravar; ele define window.__vai(t), que passa a levar o relógio
    const ANTES = process.env.GIF_ANTES ? fs.readFileSync(process.env.GIF_ANTES, 'utf8') : '', VAI = ANTES ? '__vai' : 'DiaEntrada.vai';
    if (ANTES) { await js(ANTES); console.log('antes: ' + JSON.stringify(await js('window.__demo||null'))); }
    const lista = []; let w = 0, h = 0;
    for (let t = t0; t <= t1 + .5; t += passo) {
      await js(`new Promise(function(r){${VAI}(${t});var f=0,ok=function(){if(!f){f=1;r(1)}};requestAnimationFrame(function(){requestAnimationFrame(ok)});setTimeout(ok,160)})`, true);
      const s = await cdp('Page.captureScreenshot', { format: 'png', clip: REC ? { x: REC[0], y: REC[1], width: REC[2], height: REC[3], scale: escala } : { x: 0, y: 0, width: W, height: H, scale: escala } });
      const im = png(Buffer.from(s.data, 'base64'));
      if (!w) { w = im.w; h = im.h; } else if (im.w !== w || im.h !== h) throw new Error('o tamanho da foto mudou no meio');
      lista.push(chaves(im));
    }
    await cdp('Browser.close').catch(() => {});
    const r = gif(lista, w, h, paleta(), Math.round(passo / 10));
    fs.writeFileSync(SAIDA, r.arquivo);
    console.log(`${SAIDA}: ${lista.length} fotos, ${r.quadros} quadros, ${w} x ${h}, ${(r.arquivo.length / 1048576).toFixed(1)} MB`);
  } finally { try { ch.kill(); } catch (e) {} }
}
main().then(() => process.exit(0), e => { console.error('ERRO: ' + e.message); process.exit(1); });
