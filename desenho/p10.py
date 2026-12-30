"""1.2.0: o layout da Liz no programa inteiro (medidas tiradas da tela dela com liz_viva.py)."""
import math
import random
import re
B = '/tmp/ono/interface_107/'
LIZ = '/mnt/user-data/uploads/Liz/liz-python/liz/recursos/interface/index.html'
LUC = '/tmp/lizmat/Liz - Material completo/06 Interface completa (código)/icones/'


def sub(f, pares):
    s = open(f, encoding='utf-8').read()
    for a, b in pares:
        assert s.count(a) == 1, (f, s.count(a), a[:110])
        s = s.replace(a, b)
    open(f, 'w', encoding='utf-8').write(s)


# ---------------------------------------------------------------- fundo: as três linhas da Liz
CURVAS = [((520, -20), (470, 120), (640, 200), (590, 340), (520, 500), (600, 600)), ((600, -20), (680, 110), (520, 220), (610, 350), (690, 480), (560, 600)), ((650, -20), (600, 150), (700, 240), (640, 370), (600, 520), (660, 600))]


def lisa(c):
    return 'M%d %d C %d %d, %d %d, %d %d S %d %d, %d %d' % tuple(v for p in c for v in p)


def mao(c, semente):   # o mesmo caminho, com o tremor do lápis
    a, b1, b2, m, d2, e = c
    refl = (2 * m[0] - b2[0], 2 * m[1] - b2[1])
    rnd, pts = random.Random(semente), []
    fase = [(rnd.uniform(0, 6.3), rnd.uniform(.02, .11), rnd.uniform(.5, 1.5)) for _ in range(5)]
    for p in ((a, b1, b2, m), (m, refl, d2, e)):
        for k in range(0, 41):
            t = k / 40
            w = ((1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3)
            x, y = (sum(w[i] * p[i][j] for i in range(4)) for j in (0, 1))
            pts.append((x + sum(z * math.sin(f * y * 2 + g) for g, f, z in fase) * .8, y))
    return 'M' + 'L'.join(f'{x:.1f} {y:.0f}' for x, y in pts)


fx = '<div class="fundo" aria-hidden="true"><div class="luz-f"></div>'
for i, c in enumerate(CURVAS):
    fx += f'<svg class="fx f{i}" viewBox="0 0 680 560" preserveAspectRatio="xMidYMid slice"><path class="fx-l" d="{lisa(c)}"/><g class="fx-m">' + ''.join(f'<path class="q{" q%d" % q if q else ""}" d="{mao(c, i * 10 + q)}"/>' for q in range(3)) + '</g></svg>'
fx += '<div class="grao"></div></div>\n'

# ---------------------------------------------------------------- o bonequinho da barra, de óculos
L = open(LIZ, encoding='utf-8').read()
i = L.index('<svg class="bon" id="lc-bon"')
bon = L[i:L.index('</svg>', i) + 6]
i = bon.index('<g class="bon-iris">')
j = bon.index('<g class="bon-feliz">')
q = lambda x, y, w, h, c, o='': f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="var(--bon-{c})"{o}/>'
bon = bon[:i] + '<g class="bon-iris">' + q(5, 7, 2, 2, 'iris') + q(5, 7, 1, 1, 'brilho') + q(9, 7, 2, 2, 'iris') + q(9, 7, 1, 1, 'brilho') + '</g>' + q(7, 7, 2, 1, 'iris', ' opacity=".4"') + bon[j:]
bon = re.sub(r'<g class="bon-palp">.*?</g>', '', bon)   # o ONO não pisca
bon = re.sub(r' role="img" aria-label="[^"]*"', ' aria-hidden="true"', bon)

barra = f'''<aside class="lc" id="lc" aria-label="ONO and Claude: peça e acompanhe de qualquer aba">
  <div class="lc-cab">{bon.replace('id="lc-bon"', 'id="lc-bon"')}
    <div class="lc-tt"><div class="lc-tit">ONO <b>AND</b> CLAUDE</div><div class="lc-sub">Pergunte sobre um processo sem sair da aba</div></div>
    <button class="lc-ocultar" id="lc-ocultar" type="button" title="Ocultar a barra" aria-label="Ocultar a barra"></button></div>
  <div class="lc-lista" id="lc-lista" role="log" aria-live="polite"></div>
  <form class="lc-pe" id="lc-form">
    <input id="lc-busca" maxlength="300" autocomplete="off" placeholder="Cliente ou número do processo" aria-label="Cliente ou número do processo">
    <textarea id="lc-texto" maxlength="4000" placeholder="O que você quer saber" aria-label="O que você quer saber"></textarea>
    <span class="erro" role="alert"></span>
    <div class="lc-acoes"><span class="lc-dica">Enter envia · Shift+Enter quebra a linha</span><button class="pl on" type="submit">Enviar</button></div>
  </form>
</aside>
<button class="lc-trilho" id="lc-trilho" type="button" title="Mostrar a barra ONO and Claude" aria-label="Mostrar a barra ONO and Claude">{bon.replace(' id="lc-bon"', '')}<span class="lc-vt">ONO AND CLAUDE</span><span class="lc-novo" id="lc-novo" hidden></span></button>
'''
conta = lambda t, i, d, f='': f'<div><div class="rot{f}">{t}</div><div class="n" id="{i}">–</div><div class="c pq">{d}</div></div>'
sub(B + 'index.html', [
    ('<div class="tela" id="tela">', fx + '<div class="tela" id="tela">'),
    ('    <span class="c linha" id="linha" role="status"></span>', '''    <button class="pl cx" id="situacao" type="button" data-v="abr"><span class="i" id="cx-i"></span><span id="cx-t">Ligando</span></button>
    <span class="c linha" id="linha" role="status"></span>'''),
    ('  <div class="aviso" id="aviso" role="alert" hidden></div>\n', ''),
    ('  </header>\n', '''  </header>
  <div class="aviso" id="aviso" role="alert" hidden></div>
  <section class="contadores" aria-label="Resumo">
    ''' + conta('Em andamento', 'n-agora', 'consultando agora') + conta('Na fila', 'n-fila', 'esperando a vez') + conta('Você', 'n-voce', 'precisa de você', ' forte') + conta('Hoje', 'n-hoje', 'respostas prontas') + '''
  </section>
'''),
    ('<label for="busca">', '<label class="so-leitor" for="busca">'), ('<label for="pergunta">', '<label class="so-leitor" for="pergunta">'),
    ('<textarea id="pergunta" rows="2" maxlength="4000" placeholder="Escreva a pergunta ou escolha uma opção abaixo">', '<textarea class="msg" id="pergunta" rows="1" maxlength="4000" placeholder="O que você quer saber">'),
    ('<span class="c" id="av-sobre"></span>', '<span class="pl mot" id="av-sobre"></span>'),
    ('<strong><i class="av-ponto"></i>Ao vivo</strong>', '<strong class="rot forte"><i class="av-ponto"></i>Ao vivo</strong>'),
    ('<script src="linha.js"></script>', barra + '<script src="linha.js"></script>'),
])

# ---------------------------------------------------------------- linha.js: a próxima etapa certa ganha um anel, como na Liz
sub('/tmp/ono_v1/ono/interface/linha.js', [
    ('w?"voltou":tal?"talvez":"falta"', 'w?"voltou":["per","ins","trt","tst"].includes(f)&&tal?"talvez":"falta"'),
    ('function vista(x){', 'function vista(x){const r=ver(x),i=r.pontos.findIndex(o=>o.tipo==="falta");if(i>0)r.pontos[i].tipo="falta prox";return r}\nfunction ver(x){'),
])

nomes = {'x': 'x', 'procurar': 'search', 'pauta': 'calendar-search', 'girar': 'refresh-cw', 'agenda': 'calendar', 'sino': 'bell', 'lista': 'list', 'entrar': 'log-in', 'lixo': 'trash-2', 'qr': 'qr-code', 'chave': 'key-round', 'pasta': 'folder', 'copiar': 'copy', 'enviar': 'send',
         'pdf': 'file-text', 'perguntar': 'message-circle', 'abrir': 'chevron-down', 'fechar': 'chevron-up', 'ajustes': 'settings', 'tv': 'monitor', 'tomada': 'plug', 'espera': 'loader-circle', 'todos': 'layers', 'voce': 'hand', 'fecharbarra': 'panel-right-close'}


def luc(n):
    s = open(LUC + n + '.svg', encoding='utf-8').read()
    return re.sub(r'\s*\n\s*', '', s[s.index('>', s.index('<svg')) + 1:s.index('</svg>')]).replace(' />', '/>')


novos = ', '.join(f"{k}: '{luc(v)}'" for k, v in nomes.items())
sub(B + 'ono.js', [
    ("const ICONES = Object.fromEntries(Object.entries({", "const ICONES = Object.fromEntries(Object.entries({" + novos + ", "),
    # nome do cliente, a pergunta na cápsula e a hora à direita, na mesma linha
    ("h('div', {class: 'cab'}, h('h2', {}, titulo), recolhido && l1 && selo(l1.selo),", "h('div', {class: 'cab'}, h('h2', {}, titulo), h('span', {class: 'pl mot'}, p.pergunta), recolhido && l1 && selo(l1.selo),"),
    ("quando(p.criado))),\n    h('p', {class: 'c perg'}, p.pergunta));", "quando(p.criado))));"),
    ("  acoes.append(h('span', {class: 'erro', role: 'alert'}));\n  el.append(acoes);\n  return el;", "  acoes.append(h('span', {class: 'erro', role: 'alert'}));\n  el.append(acoes);\n  return enfeitar(el);"),
    ("  if ((r.linhas || []).length) el.push(mensagem(p));\n", ''),
    ("      el.append(...resposta(p));\n", "      el.append(...resposta(p));\n      if ((r.linhas || []).length) { const m = mensagem(p); el.append(m.caixa); acoes.append(...m.botoes); }\n"),
    ("  if (E.agora.precisa) l.push(h('article'", "  if (E.agora.precisa) l.push(h('article'"),
    ("  E.pedidos.filter(p => p.etapa === 'escolher' ||", "  l.forEach(enfeitar);\n  E.pedidos.filter(p => p.etapa === 'escolher' ||"),
    ("copiar('Copiar resposta', () => emTexto(r)),", "copiar('Copiar resposta', () => emTexto(r)),"),
    ("const b = ev.currentTarget; navigator.clipboard.writeText(oque()).then(() => { b.textContent = 'Copiado'; setTimeout(() => { b.textContent = t; }, 1500); });", "const b = ev.currentTarget; navigator.clipboard.writeText(oque()).then(() => { b.lastChild.textContent = 'Copiado'; setTimeout(() => { b.lastChild.textContent = t; }, 1500); });"),
    ("  const viva = E.vivo.ativas[E.vivo.ativas.length - 1]; $('#linha').textContent = E.agora.precisa || aba === 'aovivo' || !viva ? '' : viva.texto;\n", "  topo(pr.length);\n"),
    ("  window.scrollTo(0, 0); desenhar(true);\n", "  $('#tela').scrollTo(0, 0); desenhar(true);\n"),
    ("$('#av-sobre').textContent = ativa ?", "$('#av-sobre').textContent = ativa ?"),
])
s = open(B + 'ono.js', encoding='utf-8').read()
i = s.index("  const botoes = Linha.PERGUNTAS.map(")
j = s.index("function copiar(t, oque, cl)")
s = s[:i] + '''  caixa.className = 'msg'; caixa.rows = 1;
  const qual = xs.length > 1 && h('select', {class: 'pl', 'aria-label': 'Processo da mensagem', onchange: () => { guardado.qual = +qual.value; delete guardado.texto; pintar(); }}, xs.map((x, i) => h('option', {value: i, ...(i === guardado.qual ? {selected: true} : {})}, 'x ' + x.e)));
  const perg = h('select', {class: 'pl', 'aria-label': 'Pergunta do cliente', onchange: () => { guardado.perg = perg.value; delete guardado.texto; pintar(); }}, Linha.PERGUNTAS.map(([q, t]) => h('option', {value: q, ...(q === guardado.perg ? {selected: true} : {})}, t)));
  function pintar() { escritos.set(k, guardado); caixa.value = guardado.texto || Linha.mensagem(xs[guardado.qual], xs, guardado.perg); }
  pintar();
  const c = copiar('Copiar mensagem', () => caixa.value, 'on'); c.title = 'Confira CPF ou telefone antes de enviar. O ONO não envia nada.';
  return {caixa, botoes: [qual, perg, c].filter(Boolean)};
}
''' + s[j:]
a = 'let antes = \'\';\nfunction desenhar('
assert s.count(a) == 1
s = s.replace(a, '''/* ---------------------------------------------------------------- topo, contadores e barra: o mesmo lugar de tudo na Liz */
const ICO = {'Pesquisar': 'procurar', 'Buscar pauta': 'pauta', 'Movimentações': 'girar', 'Audiências': 'agenda', 'Buscar novidades': 'sino', 'Montar relação': 'lista', 'Guardar': 'certo', 'Guardar chave': 'certo', 'Guardar tribunais': 'certo', 'Guardar pastas': 'certo',
  'Testar login': 'entrar', 'Remover': 'lixo', 'Remover acesso': 'lixo', 'Enviar QR code': 'qr', 'Digitar chave': 'chave', 'Escolher': 'pasta', 'Copiar configurações': 'copiar', 'Atualizar lista do Astrea': 'girar', 'Entrar na conta': 'entrar', 'Verificar de novo': 'girar',
  'Cancelar': 'x', 'Usar este': 'certo', 'Nenhum destes': 'x', 'Ver resposta': 'abrir', 'Recolher': 'fechar', 'Perguntar mais': 'perguntar', 'Copiar resposta': 'copiar', 'Copiar mensagem': 'copiar', 'Tentar de novo': 'girar', 'Dispensar': 'x', 'Confirmar etapa': 'certo',
  'Abrir Configurações': 'ajustes', 'Abrir Acessos': 'chave', 'Abrir Ao vivo': 'tv', 'A senha guardada está certa': 'certo', 'Enviar': 'enviar'};
const icone = n => { const i = h('span', {class: 'i', 'aria-hidden': 'true'}); i.innerHTML = ICONES[n]; return i; };
function enfeitar(el) {   // botão de ação leva o ícone no começo da cápsula; opção de escolha fica só com o texto
  el.querySelectorAll('button.pl,label.pl').forEach(b => { const t = b.textContent.trim(), n = ICO[t] || (t.startsWith('Abrir PDF') ? 'pdf' : t.startsWith('Consultar ') && b.classList.contains('on') ? 'todos' : ''); if (n && !b.querySelector('.i')) b.prepend(icone(n)); });
  return el;
}
let irPara = 'acessos', cxAntes = '';
function topo(pend) {
  const v = E.situacao, viva = E.vivo.ativas[E.vivo.ativas.length - 1], hoje = new Date().toLocaleDateString('sv'), rot = E.rotinas.filter(r => ['fila', 'rodando'].includes(r.estado)), ped = E.pedidos.filter(p => ATIVOS.includes(p.etapa));
  const agora = rot.filter(r => r.estado === 'rodando').length + ped.filter(p => E.agora.navegador === p.id || E.agora.claude === p.id).length;
  const põe = (id, n) => { const e = $(id); if (e.textContent !== String(n)) e.textContent = n; };
  põe('#n-agora', agora); põe('#n-fila', rot.length + ped.length - agora); põe('#n-voce', pend); põe('#n-hoje', E.pedidos.filter(p => p.etapa === 'pronto' && p.criado.startsWith(hoje)).length);
  const [est, txt, ic, onde] = E.agora.precisa ? ['ver', 'O site espera você', 'voce', 'aovivo'] : viva || agora ? ['tra', 'Trabalhando', 'espera', 'aovivo'] : v.bloqueio ? ['off', 'Login suspenso', 'tomada', 'precisa']
    : !v.pronto ? ['off', 'Falta o acesso', 'tomada', 'acessos'] : E.claude.instalado != null && !E.claude.login ? ['off', 'Falta o Claude', 'tomada', 'config'] : ['con', 'Pronto para consultar', 'certo', 'acessos'];
  irPara = onde;
  if (cxAntes !== txt) { cxAntes = txt; $('#situacao').dataset.v = est; $('#cx-t').textContent = txt; $('#cx-i').innerHTML = ICONES[ic]; $('#situacao').title = {aovivo: 'Abrir a aba Ao vivo', precisa: 'Ver o que precisa de você', acessos: 'Abrir a aba Acessos', config: 'Abrir as Configurações'}[onde]; }
  const ult = E.pedidos.map(p => p.resposta && p.resposta.consultadoEm || '').concat(E.rotinas.filter(r => r.estado === 'pronta').map(r => r.quando.replace(' ', 'T'))).sort().pop();
  const l = E.agora.precisa || aba === 'aovivo' ? '' : viva ? viva.texto : ult ? 'última consulta ' + (ult.startsWith(hoje) ? 'às ' + ult.slice(11, 16) : quando(ult)) : '';
  $('#linha').textContent = l; $('#linha').title = l;
  barra();
}
$('#situacao').addEventListener('click', () => ir(irPara));
let barraAntes = '', barraVistos = null;
function balao(p) {
  const r = p.resposta, m = h('div', {class: 'lc-m cl'}, h('span', {class: 'q'}, 'ONO')), ver = (t, a) => h('button', {class: 'lk', type: 'button', onclick: () => { if (a === 'historico' || a === 'consultar') abertos.add(p.id); ir(a); const c = $(`[data-tela="${a}"] [data-id="${p.id}"]`); if (c) c.scrollIntoView({block: 'start'}); if (innerWidth - 56 < 844) esconder(true); }}, t);
  if (ATIVOS.includes(p.etapa)) m.append(h('div', {}, p.andamento || ETAPA[p.etapa]), h('span', {class: 'lc-pensa'}, h('i'), h('i'), h('i')));
  else if (p.etapa === 'escolher') m.append(h('div', {}, `Achei ${p.candidatos.length === 1 ? '1 processo' : p.candidatos.length + ' processos'}. Escolha qual consultar.`), h('span', {class: 'extra'}, ver('Escolher', 'precisa')));
  else if (p.etapa === 'pronto' && r) m.append(h('div', {}, emLinha(r.resposta.length > 420 ? r.resposta.slice(0, 400).trimEnd() + '…' : r.resposta)), h('span', {class: 'extra'}, ver('Ver a resposta completa', 'historico')));
  else { m.classList.add('falha'); m.append(h('div', {}, p.motivo || ETAPA[p.etapa])); if (p.etapa === 'falhou') m.append(h('span', {class: 'extra'}, ver('Ver o que fazer', p.dispensado ? 'historico' : 'precisa'))); }
  return m;
}
function barra() {
  const hoje = new Date().toLocaleDateString('sv'), ps = E.pedidos.filter(p => p.criado.startsWith(hoje) || ATIVOS.includes(p.etapa)).slice(0, 20).reverse(), marca = JSON.stringify(ps), L = $('#lc-lista');
  const pensa = ps.some(p => ATIVOS.includes(p.etapa)) || E.agora.rodando; $$('.bon').forEach(b => b.classList.toggle('pensa', !!pensa));
  if (marca === barraAntes) return;
  barraAntes = marca;
  const fim = L.scrollHeight - L.scrollTop - L.clientHeight < 40, feitos = new Set(ps.filter(p => p.etapa === 'pronto').map(p => p.id)), acabou = barraVistos && [...feitos].some(i => !barraVistos.has(i)); barraVistos = feitos;
  L.replaceChildren(...(ps.length ? ps.flatMap(p => [h('div', {class: 'lc-m eu'}, h('span', {class: 'q'}, 'Você · ' + p.criado.slice(11, 16)), h('strong', {}, p.busca), h('div', {}, p.pergunta)), balao(p)])
    : [h('div', {class: 'lc-vazio'}, 'Nenhuma pergunta hoje. Escreva abaixo o cliente e o que você quer saber. A resposta aparece aqui e fica no Histórico.')]));
  if (acabou) { $$('.bon').forEach(b => { b.classList.add('feito'); setTimeout(() => b.classList.remove('feito'), 1300); }); if (corpoLc.contains('lc-oculta')) $('#lc-novo').hidden = false; }
  if (fim || acabou) L.scrollTop = L.scrollHeight;
}
const corpoLc = document.body.classList;
function esconder(v, foco) {
  corpoLc.toggle('lc-oculta', v);
  try { localStorage.setItem('ono-barra-oculta', v ? '1' : '0'); } catch { /* sem armazenamento: a barra só não lembra */ }
  if (!v) { $('#lc-novo').hidden = true; $('#lc-lista').scrollTop = 1e6; if (foco) $('#lc-busca').focus(); }
}
{ let v = '1'; try { v = localStorage.getItem('ono-barra-oculta') || '1'; } catch { /* idem */ } esconder(v === '1'); }
$('#lc-ocultar').addEventListener('click', () => { esconder(true); $('#lc-trilho').focus(); });
$('#lc-trilho').addEventListener('click', () => esconder(false, true));
$('#lc').addEventListener('keydown', ev => { if (ev.key === 'Escape') { esconder(true); $('#lc-trilho').focus(); } });
$('#lc-texto').addEventListener('keydown', ev => { if (ev.key === 'Enter' && !ev.shiftKey && !ev.isComposing) { ev.preventDefault(); $('#lc-form').requestSubmit(); } });
$('#lc-form').addEventListener('submit', async ev => {
  ev.preventDefault();
  const r = await fazer(ev.target.querySelector('.pl'), 'pedido', {busca: $('#lc-busca').value, pergunta: $('#lc-texto').value});
  if (r) { $('#lc-texto').value = ''; $('#lc-lista').scrollTop = 1e6; }   // o cliente fica, para perguntar mais
});

''' + a)
a = "$('#abas').addEventListener('click'"
s = s.replace(a, "setTimeout(() => { enfeitar(document.body); $('#lc-ocultar').append(icone('fecharbarra')); });\n" + a, 1)
open(B + 'ono.js', 'w', encoding='utf-8').write(s)

# ---------------------------------------------------------------- medidas
CSS = '''/* ------------------------------------------------------------------ LAYOUT DA LIZ (22/12/2026). Medidas tiradas da tela dela, na mesma janela.
   Tela que rola por dentro, trilho de 56 à direita (340 aberto), topo de 48, quatro contadores, abas de 30, cartões de raio 16. */
:root{--lc-l:340px;--lc-t:56px;--bon-corpo:#e6e6e6;--bon-olho:#060606;--bon-iris:#e6e6e6;--bon-brilho:#fff;--bon-sombra:rgba(255,255,255,.12);--aceso:var(--ok)}
[data-tema="editorial-claro"]{--bon-corpo:#d97757;--bon-olho:#141413;--bon-iris:#faf9f5;--bon-brilho:#d97757;--bon-sombra:rgba(20,20,19,.12)}
[data-tema="editorial-escuro"]{--bon-corpo:#d97757;--bon-olho:#141413;--bon-iris:#faf9f5;--bon-brilho:#faf9f5;--bon-sombra:rgba(250,249,245,.12)}
[data-tema="jg-claro"]{--bon-corpo:#233954;--bon-olho:#faf8f2;--bon-iris:#233954;--bon-brilho:#bea152;--bon-sombra:rgba(35,57,84,.14)}
[data-tema="jg-escuro"]{--bon-corpo:#bea152;--bon-olho:#121b2b;--bon-iris:#faf8f2;--bon-brilho:#faf8f2;--bon-sombra:rgba(250,248,242,.12)}
.fundo{position:fixed;inset:0;z-index:0;overflow:hidden;pointer-events:none;transition:opacity var(--d3)}body.abrindo .fundo{opacity:0}
.luz-f{position:absolute;inset:0;background:radial-gradient(circle at 82% 11%,color-mix(in srgb,var(--halo) 12%,transparent),transparent 46vmax)}[data-tema] .luz-f{background:radial-gradient(circle at 82% 11%,color-mix(in srgb,var(--halo) 22%,transparent),transparent 46vmax)}
.fx{position:absolute;inset:0;width:100%;height:100%;fill:none;stroke:#fff;stroke-width:1.2;stroke-linecap:round;opacity:.22;will-change:transform;animation:fx-anda 9s ease-in-out infinite alternate}.fx.f1{animation-duration:11s;animation-direction:alternate-reverse}.fx.f2{animation-duration:13s;opacity:.11}
[data-tema] .fx{stroke:var(--m-tinta);stroke-width:1.4;opacity:.12}[data-tema] .fx.f2{opacity:.06}.fx-m,[data-tema] .fx-l{display:none}[data-tema] .fx-m{display:inline}
@keyframes fx-anda{from{transform:translateX(-14px) rotate(-1.2deg)}to{transform:translateX(14px) rotate(1.2deg)}}
.fundo .grao{position:absolute;inset:0;animation:none}
.topo{gap:calc(2*var(--e));padding:var(--e);min-height:48px;flex-wrap:nowrap}.topo .versao{margin:0}.topo>:is(h1,.pl,.versao){flex:none}
.cx .i{color:var(--cinza)}.cx[data-v=con] .i,.cx[data-v=tra] .i,.cx[data-v=ver] .i{color:var(--aceso);background:color-mix(in srgb,var(--aceso) 16%,transparent);box-shadow:0 0 0 1px color-mix(in srgb,var(--aceso) 55%,transparent),0 0 8px color-mix(in srgb,var(--aceso) 50%,transparent)}
:root:not([data-tema]) .cx[data-v=con] .i{box-shadow:0 0 0 1px rgba(57,255,20,.55),0 0 8px rgba(57,255,20,.7),0 0 18px rgba(57,255,20,.35)}.cx[data-v=tra] .i svg{animation:g 1.4s linear infinite}
.rot.forte{color:var(--texto)}.contadores .rot,.av .rot,.prs>.rot{font-size:11px;line-height:16.5px;letter-spacing:.14em;text-transform:uppercase;margin:0}[data-tema] :is(.contadores,.av,.prs) .rot{font-family:"JetBrains Mono",Consolas,monospace;font-weight:400}
.contadores{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));margin:calc(3*var(--e)) var(--e)}.contadores>div{padding:0 calc(1.5*var(--e));border-left:1px solid var(--fio);min-width:0}.contadores>div:first-child{padding-left:0;border-left:0}.contadores>div:last-child{padding-right:0}
.contadores .n{font-size:40px;font-weight:300;line-height:48px;letter-spacing:-.02em;font-variant-numeric:tabular-nums}[data-tema] .contadores .n{font-family:Lora,Georgia,serif;font-weight:400;letter-spacing:-.01em}.contadores .pq{line-height:18px}
.tela:has(.av.grande) .contadores{display:none}
.abas{margin:-4px -4px calc(2*var(--e) - 8px)}.abas.rola{mask-image:linear-gradient(90deg,transparent 0,#000 24px,#000 calc(100% - 24px),transparent)}
.lista{padding-bottom:calc(4*var(--e))}#l-recentes:not(:empty),#l-historico:not(:empty){margin-top:var(--e)}
.cab{align-items:center}h2,.cab strong,.linhas strong{font-weight:500}h2{font-size:14px;line-height:21px}[data-tema] h2{font-size:16px;line-height:24px}.ped h2,[data-tema] .ped h2{font-size:inherit;line-height:inherit}.ped .cab{font-size:14px;line-height:21px}[data-tema] .ped .cab{font-size:16px;line-height:24px}
.cab .quando{line-height:18px}
/* cápsula que só informa: quebra a linha dentro dela, como o motivo do chamado na Liz */
.mot{flex:0 1 auto;min-width:0;justify-content:flex-start;text-align:left;overflow-wrap:anywhere;cursor:default}.mot:hover{border-color:color-mix(in srgb,var(--texto) 20%,transparent)}.mot:active:not(:disabled){transform:none}
textarea.msg{field-sizing:content;height:auto;min-height:36px;max-height:144px;resize:none;font-size:12px;line-height:18px}.ped textarea.msg{margin-top:calc(2*var(--e))}
input:not([type=checkbox]):not([type=file]){font-size:12px}#f-pedido input+label+textarea{margin-top:var(--e)}
.resp.direta{font-size:14px;line-height:22px;margin-top:calc(1.5*var(--e));max-width:none}
.prs{padding:var(--e) calc(1.5*var(--e)) 0;margin-top:calc(1.5*var(--e));margin-bottom:calc(1.5*var(--e))}.prs>.rot{margin-bottom:calc(.5*var(--e))}.pr{padding:calc(1.5*var(--e)) 0}.prs>.rot+.pr{padding-top:calc(.5*var(--e))}.pr+.pr{padding-top:calc(1.5*var(--e))}
.pr-t{margin-bottom:2px}.pr-t strong{font-size:13px;line-height:20px}.pr-t .num{line-height:16px}.pr>.c{line-height:20px}.pr .diz{font-size:13px;line-height:20px}.pr p.pq{font-size:11px;line-height:16px;margin-top:4px}.fatos span{font-size:11px;line-height:16px}.pr .al{font-size:11px;line-height:16px;grid-template-columns:16px minmax(0,1fr);margin-top:6px}.pr .al>:first-child{width:16px;height:16px;border-radius:8px;font-size:10px}
.selo{height:20px;border-radius:10px;padding:0 calc(7px + 10px*var(--corte) - 1px) 0 6px;font-size:11px;letter-spacing:.02em;background:color-mix(in srgb,var(--texto) 7%,transparent);border-color:color-mix(in srgb,var(--texto) 14%,transparent)}
.selo[data-s=vai]::before{box-shadow:0 0 0 3px color-mix(in srgb,var(--texto) 18%,transparent)}
.lt{margin-top:calc(1.5*var(--e));padding:8px 0 2px;grid-auto-columns:minmax(64px,1fr)}.lt li{padding:0 2px;font-size:10px;line-height:13px}.lt li+li::before{top:6px}.lt i{margin-bottom:6px;border-width:1.5px;border-color:color-mix(in srgb,var(--texto) 22%,transparent);background:color-mix(in srgb,var(--texto) 4%,var(--fundo))}.lt b{font-size:11px;line-height:14px}
.lt .prox i{border-color:color-mix(in srgb,var(--texto) 60%,transparent);box-shadow:0 0 0 3px color-mix(in srgb,var(--texto) 8%,transparent)}.lt .prox b{color:var(--texto)}
.lt .atual i{position:relative;box-shadow:0 0 0 4px color-mix(in srgb,var(--texto) 16%,transparent),0 0 14px 2px color-mix(in srgb,var(--texto) 35%,transparent)}
.av .cab{align-items:center;line-height:18px}.av strong{align-items:center;font-weight:400}#av-sobre{--h:28px;font-size:11px}
@media(max-width:560px){.contadores{grid-template-columns:repeat(2,minmax(0,1fr));row-gap:calc(2*var(--e))}.contadores>div:nth-child(3){padding-left:0;border-left:0}.topo .linha{display:none}.lt li{padding:0 0 var(--e)}.lt i{margin:0}}
@media(max-width:700px){.topo #cx-t{display:none}.topo .cx{padding-right:5px}}
/* barra ONO and Claude: a mesma da Liz. Abaixo de 900 abre por cima, sem empurrar a tela */
.lc,.lc-trilho{position:fixed;top:0;right:0;bottom:0;z-index:5;flex-direction:column;border-left:1px solid var(--fio);background:color-mix(in srgb,var(--fundo) 90%,var(--texto));transition:opacity var(--d2)}body.abrindo :is(.lc,.lc-trilho){opacity:0;pointer-events:none}
.lc{display:flex;width:var(--lc-l);gap:calc(2*var(--e));padding:calc(2*var(--e))}.lc-oculta .lc{display:none}.lc-trilho{display:none}.lc-oculta .lc-trilho{display:flex}
.lc-cab{display:flex;align-items:center;gap:calc(1.5*var(--e))}.lc-cab .bon{width:48px;height:48px;flex:none}.lc-tt{flex:1;min-width:0}.lc-tit{font:700 13px/16px "JetBrains Mono",Consolas,monospace;letter-spacing:.12em}.lc-tit b{color:var(--cinza);font-weight:400}.lc-sub{font-size:11px;line-height:16px;color:var(--cinza)}
.lc-ocultar{flex:none;width:32px;height:32px;border-radius:16px;display:grid;place-items:center;background:none;color:var(--cinza);border:1px solid var(--fio);cursor:pointer;padding:0}.lc-ocultar:hover{color:var(--texto)}.lc-ocultar svg{display:block;width:16px;height:16px}
.lc-lista{flex:1;min-height:0;overflow-y:auto;display:flex;flex-direction:column;gap:calc(1.5*var(--e));padding-right:4px;scrollbar-width:thin}.lc-vazio{margin:auto 0;text-align:center;color:var(--cinza);font-size:12px;line-height:18px;padding:0 calc(2*var(--e))}
.lc-m{max-width:88%;padding:var(--e) calc(1.5*var(--e));border-radius:calc(var(--rc) - var(--e));font-size:12.5px;line-height:18px;overflow-wrap:anywhere}.lc-m strong{font-weight:500}.lc-m.eu{align-self:flex-end;background:color-mix(in srgb,var(--texto) 12%,transparent)}.lc-m.cl{align-self:flex-start;border:1px solid var(--fio)}.lc-m.falha{border-style:dashed;color:var(--cinza)}
.lc-m .q{display:block;font-size:10.5px;letter-spacing:.08em;text-transform:uppercase;color:var(--cinza);margin-bottom:2px}.lc-m .extra{display:block;margin-top:var(--e);padding-top:var(--e);border-top:1px solid var(--fio)}.lc-m .lk{padding:0}
.lc-pensa{display:inline-flex;gap:4px;padding:4px 0}.lc-pensa i{width:5px;height:5px;border-radius:2.5px;background:var(--cinza);animation:lc-ponto 1.2s ease-in-out infinite}.lc-pensa i:nth-child(2){animation-delay:.15s}.lc-pensa i:nth-child(3){animation-delay:.3s}@keyframes lc-ponto{0%,60%,100%{opacity:.25;transform:none}30%{opacity:1;transform:translateY(-2px)}}
.lc-pe{display:flex;flex-direction:column;gap:var(--e)}.lc-pe textarea{height:92px;resize:none;border-radius:calc(var(--rc) - var(--e));padding:calc(1.5*var(--e));font-size:12.5px}.lc-acoes{display:flex;align-items:center;justify-content:space-between;gap:var(--e)}.lc-dica{font-size:11px;line-height:14px;color:var(--cinza)}
.lc-trilho{width:var(--lc-t);align-items:center;gap:calc(2*var(--e));padding:calc(2*var(--e)) 0;border-width:0 0 0 1px;color:var(--cinza);cursor:pointer;font:inherit}.lc-trilho:hover{color:var(--texto)}.lc-trilho .bon{width:40px;height:40px;flex:none}.lc-vt{writing-mode:vertical-rl;transform:rotate(180deg);font:700 11px/1 "JetBrains Mono",Consolas,monospace;letter-spacing:.3em}.lc-novo{width:8px;height:8px;border-radius:4px;background:var(--texto)}
@media(max-width:900px){.lc{box-shadow:-16px 0 48px rgba(0,0,0,.35);max-width:100%}}
.bon{overflow:visible}.bon g,.bon rect{transform-box:fill-box}.bon-iris{animation:bon-olhar 6s steps(1) infinite}@keyframes bon-olhar{0%,30%,46%,60%,76%,100%{transform:none}31%,45%{transform:translateX(-1px)}61%,75%{transform:translateX(1px)}}
.bon-ant{transform-origin:center bottom;animation:bon-ant 2.4s ease-in-out infinite}@keyframes bon-ant{0%,100%{transform:rotate(-8deg)}50%{transform:rotate(8deg)}}
.bon-feliz,.bon-brilhos,.bon-pontos{opacity:0}.bon.feito .bon-feliz{opacity:1}.bon.feito .bon-iris{opacity:0}.bon-tudo{transform-origin:center bottom}.bon.feito .bon-tudo{animation:bon-pula .6s cubic-bezier(.3,1.6,.5,1) 2}@keyframes bon-pula{30%{transform:translateY(-3px)}60%,100%{transform:none}}
.bon.pensa .bon-pontos{opacity:1}.bon.pensa .bon-pontos rect{animation:bon-ponto 1.2s steps(1) infinite}.bon.pensa .p2{animation-delay:.2s!important}.bon.pensa .p3{animation-delay:.4s!important}@keyframes bon-ponto{0%,60%{opacity:1}61%,100%{opacity:0}}

'''
sub(B + 'ono.css', [('/* ------------------------------------------------------------------ avatar: O-N-O', CSS + '/* ------------------------------------------------------------------ avatar: O-N-O')])

sub('/tmp/ono/n/montar.py', [
    ('--corte:.2146;--texto-p:16px;', '--corte:.2146;--texto-p:13px;   /* 13 + 3,2 da curva = 16,2 até a letra, como na cápsula da Liz */'),
    ("c=c[:i]+'''.pl{--h:32px;", "c=c[:i]+'''.pl{--h:30px;"), ('justify-content:center;gap:var(--e);flex:none;min-height:var(--h)', 'justify-content:center;gap:6px;flex:none;min-height:var(--h)'),
    ('(32 - 18) ÷ 2 = 7', '(30 - 18) ÷ 2 = 6'), ('round 16px)}\n.ind .pl', 'round 15px)}\n.ind .pl'),
    ('html{scrollbar-gutter:stable;interpolate-size:allow-keywords}', 'html{interpolate-size:allow-keywords;overflow:hidden}'),
    ('.tela{position:relative;z-index:1;min-height:100vh;padding:var(--P)}', '''.tela{position:fixed;inset:0;z-index:1;overflow:hidden auto;scrollbar-gutter:stable;padding:var(--P);right:var(--lc-l)}.lc-oculta .tela{right:var(--lc-t)}@media(max-width:900px){.tela{right:var(--lc-t)}}
body.abrindo .tela{overflow:visible}'''),
    ('display:block;overflow:visible;margin-right:var(--e)}', 'display:block;overflow:visible}'),
    ('body.abrindo :is(h1,#versao,#linha,#tema,.abas,.aviso,main)', 'body.abrindo :is(h1,#versao,#linha,#tema,#situacao,.contadores,.abas,.aviso,main)'),
    ("  window.scrollTo(0, 0); trocando = true;", "  $('#tela').scrollTo(0, 0); trocando = true;"),
    ("surge([$('#h-dp'), $('#h-nome'), $('#versao')", "surge([$('#h-dp'), $('#h-nome'), $('#situacao'), $('#versao')"),
    ("surge([$('#abas'), $('#aviso')", "surge([$('.contadores'), $('#abas'), $('#aviso')"),
    ("  nav.classList.add('pronta');\n  const l", "  nav.classList.add('pronta'); nav.classList.toggle('rola', nav.scrollWidth > nav.clientWidth + 1);\n  const l"),
])
for f in ('ono/__init__.py', 'LEIA-ME.txt'):
    b = open('/tmp/ono_v1/' + f, 'rb').read()
    assert b.count(b'1.1.0') == 1, f
    open('/tmp/ono_v1/' + f, 'wb').write(b.replace(b'1.1.0', b'1.2.0'))
