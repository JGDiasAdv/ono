"""1.6.0: os três navegadores na aba Ao vivo."""
exec(open('/tmp/ono/n/p20.py').read().split("R, B =")[0])
B = '/tmp/ono/interface_107/'
sub(B + 'index.html', [('    <div class="cd terminal" id="av-term"', '''    <div class="cd navs">
      <div class="cab"><strong class="rot forte">Navegadores</strong><span class="c" id="navs-t"></span></div>
      <div class="navs-l" id="navs" role="group" aria-label="Escolha qual navegador ver na janela grande"></div>
    </div>
    <div class="cd terminal" id="av-term"''')])
s = open(B + 'ono.css', encoding='utf-8').read()
s = s.replace("form .par{gap:0 calc(2*var(--e))}\n", '''form .par{gap:0 calc(2*var(--e))}
/* os três navegadores: cada um na sua janelinha; clicar põe a dele na janela grande */
.navs{padding:calc(1.5*var(--e)) calc(2*var(--e)) calc(2*var(--e))}.navs>.cab{margin:0 0 var(--e)}.navs .rot{font-size:11px;line-height:16.5px;letter-spacing:.14em;text-transform:uppercase;margin:0}[data-tema] .navs .rot{font-family:"JetBrains Mono",Consolas,monospace;font-weight:400}#navs-t{font-size:11px;line-height:16.5px}
.navs-l{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:calc(1.5*var(--e))}
.nv{display:grid;grid-template-rows:24px 72px auto;min-width:0;padding:0;overflow:hidden;text-align:left;font:inherit;color:inherit;cursor:pointer;background:var(--solido);border:1px solid color-mix(in srgb,var(--texto) 18%,transparent);border-radius:calc(var(--rc) - var(--e));transition:border-color var(--d2),transform var(--d1)}
.nv:hover{border-color:color-mix(in srgb,var(--texto) 40%,transparent)}.nv:active{transform:scale(.985)}.nv[aria-pressed=true]{border-color:var(--ok)}.nv .av-bar i.ativo{background:var(--ok);opacity:1}
.nv-q{position:relative;overflow:hidden;display:grid;align-content:center;gap:10px;padding:0 10%}.nv-q img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:0 0;opacity:0;transition:opacity var(--d2)}.nv-q img[src]{opacity:1}.nv:not(.on) .lin{opacity:.16}
.nv-t{display:grid;gap:2px;padding:6px 10px 8px;border-top:1px solid var(--fio);font-size:11px;line-height:16.5px;min-width:0}.nv-t span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.nv-t .c{font-size:11px}
''', 1); assert '.navs-l' in s
open(B + 'ono.css', 'w', encoding='utf-8', newline='').write(s)
s = open(B + 'ono.js', encoding='utf-8').read()
assert s.count("E.agora.navegador === p.id || E.agora.claude === p.id") == 3
s = s.replace("E.agora.navegador === p.id || E.agora.claude === p.id", "E.agora.pedidos.includes(p.id)"); open(B + 'ono.js', 'w', encoding='utf-8', newline='').write(s)
sub(B + 'ono.js', [
    ("let olhando = false, pedia = false, quadro = 0, grande = false, cena = '';", "let pedia = false, grande = false, cena = '', escolhido = 0, foco = 1;\nconst NAV = {};   // um por navegador: a janelinha dele e o último quadro que chegou"),
    ("const QUEM = {navegador: 'Navegador do ONO', claude: 'Claude'}", "const QUEM = new Proxy({}, {get: (_, q) => q.startsWith('claude') ? 'Claude' : 'Navegador ' + (q.replace(/\\D/g, '') || 1)})"),
    ("function tribunal() {\n  const a = E.agora, sua", '''function navegadorEmFoco() {   // quem espera a pessoa; senão o que ela escolheu; senão fica no mesmo enquanto ele trabalha
  const l = E.agora.navegadores, viva = [...E.vivo.ativas].reverse().map(v => l.find(x => x.quem === v.quem)).find(Boolean);
  return l.find(x => x.precisa && x.tela) || l.find(x => x.n === escolhido) || l.find(x => x.n === foco && (x.rodando || x.usando)) || viva || l[0];
}
function navegadores(f) {
  const l = E.agora.navegadores, lendo = E.vivo.ativas.filter(v => v.quem.startsWith('claude')).length, n = l.filter(x => x.rodando || x.usando).length;
  $('#navs-t').textContent = (n ? `${n} de ${l.length} trabalhando` : 'Todos livres') + (lendo ? ` · Claude em ${lendo} ${lendo > 1 ? 'pedidos' : 'pedido'}` : '');
  l.forEach(x => {
    let v = NAV[x.n];
    if (!v) {
      const img = h('img', {alt: '', draggable: 'false'}), site = h('span', {}), ponto = h('i', {}), t = h('span', {}), d = h('span', {class: 'c'});
      const b = h('button', {class: 'nv', type: 'button', onclick: () => { escolhido = escolhido === x.n ? 0 : x.n; foco = escolhido || foco; tribunal(); }}, h('span', {class: 'av-bar'}, ponto, h('i', {}), h('i', {}), site),
        h('span', {class: 'nv-q'}, h('span', {class: 'lin'}), h('span', {class: 'lin'}), h('span', {class: 'lin'}), img), h('span', {class: 'nv-t'}, t, d));
      v = NAV[x.n] = {b, img, site, ponto, t, d, url: '', nome: '', olha: false, corre: false}; $('#navs').append(b);
    }
    const viva = E.vivo.ativas.find(q => q.quem === x.quem), on = x.rodando || x.usando;
    v.b.classList.toggle('on', on); v.ponto.classList.toggle('ativo', on); v.b.setAttribute('aria-pressed', x.n === f.n);
    v.t.textContent = QUEM[x.quem] + (viva && viva.sobre ? ' · ' + viva.sobre : ''); v.d.textContent = x.precisa ? 'Espera você: ' + x.precisa : viva ? viva.texto : on ? 'Terminando' : 'Livre'; v.b.title = v.t.textContent + '\\n' + v.d.textContent;
    v.site.textContent = x.tela ? v.nome || 'Abrindo a página' : '';
    v.olha = x.tela && aba === 'aovivo'; if (v.olha) assistir(x.n);
  });
}
function mostrarQuadro() {   // a janela grande usa a mesma imagem da janelinha escolhida
  const v = NAV[foco], img = $('#trib-i'); if (!v) return;
  if (v.url) { if (img.src !== v.url) img.src = v.url; img.alt = 'Imagem de ' + (v.nome || 'uma página em branco'); } else img.removeAttribute('src');
}
function tribunal() {
  const f = navegadorEmFoco(), a = f; foco = f.n;
  const sua'''),
    ("  olhando = a.tela && aba === 'aovivo';\n  if (aba !== 'aovivo') return;\n  const ativa = E.vivo.ativas[E.vivo.ativas.length - 1], nova",
     "  navegadores(f);\n  if (aba !== 'aovivo') return;\n  mostrarQuadro();\n  const ativa = E.vivo.ativas.find(v => v.quem === f.quem) || (escolhido ? null : E.vivo.ativas[E.vivo.ativas.length - 1]), nova"),
    ("  if (!a.tela) $('#av-site').textContent = ativa ?", "  $('#av-site').textContent = a.tela ? NAV[f.n].nome || 'Abrindo a página' : ativa ?"),
    ("  terminal();\n  if (olhando) assistir();\n", "  terminal();\n"),
])
s = open(B + 'ono.js', encoding='utf-8').read(); i = s.index("let assistindo = false;"); j = s.index("$('#trib-b').addEventListener")
s = s[:i] + '''async function assistir(n) {
  const v = NAV[n];
  if (v.corre) return;
  v.corre = true; let quadro = 0;
  while (v.olha) {
    try {
      const r = await fetch(`/api/tela?nav=${n}&n=${quadro}`, {headers: {'X-ONO-Chave': CHAVE}});
      if (r.status !== 200) { await new Promise(ok => setTimeout(ok, 400)); continue; }
      const k = +r.headers.get('X-Quadro'), novo = k !== quadro; quadro = k;
      if (!novo) continue;
      const velho = v.url; v.url = URL.createObjectURL(await r.blob()); v.nome = r.headers.get('X-Site') || ''; v.img.src = v.url;
      v.site.textContent = v.nome || 'Abrindo a página';
      if (foco === n) { mostrarQuadro(); $('#av-site').textContent = v.nome || 'Abrindo a página'; }
      if (velho) URL.revokeObjectURL(velho);
    } catch { await new Promise(ok => setTimeout(ok, 1000)); }
  }
  if (v.url) URL.revokeObjectURL(v.url);
  v.url = v.nome = ''; v.img.removeAttribute('src'); if (foco === n) mostrarQuadro();
  v.corre = false;
}
''' + s[j:]
s = s.replace("vez.then(() => api('tela', d))", "vez.then(() => api('tela', {...d, nav: foco}))"); assert "nav: foco" in s
open(B + 'ono.js', 'w', encoding='utf-8', newline='').write(s)
