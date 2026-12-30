exec(open('/tmp/ono/n/p2.py').read().split("R='/tmp")[0])
B='/tmp/ono/interface_107/'
s=open(B+'index.html',encoding='utf-8').read()
def troca(ini,fim,novo):
    global s
    i=s.index(ini); j=s.index(fim,i); s=s[:i]+novo+s[j:]
troca('  <section class="cd trib"','\n  <main>','')
s=s.replace('data-aba="rotinas">Rotinas</button>\n','data-aba="rotinas">Rotinas</button>\n    <button class="pl" role="tab" data-aba="aovivo">Ao vivo</button>\n')
s=s.replace('''      <div class="linha-b" id="sugestoes"></div>
      <div class="linha-b fim"><button class="pl on" type="submit">Pesquisar</button><span class="erro" role="alert"></span></div>''',
'''      <div class="linha-b"><div class="linha-b junta" id="sugestoes"></div><span class="erro" role="alert"></span><button class="pl on ponta" type="submit">Pesquisar</button></div>''')
troca('    <div class="lista" id="l-rotinas-form">','  <section data-tela="precisa"','''    <div class="lista" id="l-rotinas-form">
      <form class="cd" data-rotina="pauta"><h2>Pauta de audiências</h2>
        <div class="fila"><div><label for="p-ini">De</label><input type="date" id="p-ini" name="inicio"></div>
          <div><label for="p-fim">Até</label><input type="date" id="p-fim" name="fim"></div>
          <button class="pl on">Buscar pauta</button><span id="pauta-arq" class="junta linha-b"></span></div>
        <label class="marca"><input type="checkbox" name="todas"> Incluir canceladas e realizadas</label>
        <div id="pauta-r"></div><span class="erro" role="alert"></span></form>
      <form class="cd" data-rotina="movimentacoes"><h2>Por número de processo</h2>
        <textarea id="m-proc" name="processos" rows="1" aria-label="Números dos processos" placeholder="Um ou mais números de processo"></textarea>
        <div class="linha-b"><button class="pl on" title="TRTs e eproc">Movimentações</button><button class="pl" data-nome="audiencias" title="Só TRTs, 1º grau">Audiências</button>
          <label class="marca"><input type="checkbox" name="baixar"> Baixar atas, sentenças e decisões</label></div><span class="erro" role="alert"></span></form>
      <div class="par">
        <form class="cd" data-rotina="novidades"><h2>Novidades por cliente</h2>
          <p class="c pq">O que mudou no eproc, no TJPE e no TRF5 desde a última vez.</p>
          <div class="linha-b"><button class="pl on">Buscar novidades</button><label class="marca"><input type="checkbox" name="baixar"> Baixar decisões</label></div><span class="erro" role="alert"></span></form>
        <form class="cd" data-rotina="eproc"><h2>Todos os processos do eproc</h2>
          <p class="c pq">A relação completa nos tribunais marcados em Configurações.</p>
          <div class="linha-b"><button class="pl on">Montar relação</button></div><span class="erro" role="alert"></span></form></div>
      <div class="cd"><h2>Execuções</h2><div class="linhas" id="l-rotinas"></div></div>
    </div>
  </section>

  <!-- Ao vivo, na linha da tela Ao vivo da Liz: o ONO à esquerda, a página do tribunal à direita e, embaixo, o que ele está fazendo. -->
  <section data-tela="aovivo" hidden><div class="lista">
    <div class="cd av calma" id="av">
      <div class="cab"><strong><i class="av-ponto"></i>Ao vivo</strong><span class="c" id="av-sobre"></span><button class="pl" id="trib-b" type="button" aria-pressed="false" aria-controls="trib-q" hidden>Ampliar</button></div>
      <div class="nota" id="trib-t" role="alert" hidden></div>
      <div class="av-cena">
        <div class="av-ono" id="av-ono" aria-hidden="true"></div>
        <svg class="sinapse" viewBox="0 0 72 40" aria-hidden="true"><path class="fio" d="M0 20C24 4 48 36 72 20"/><path class="pulso" pathLength="100" d="M0 20C24 4 48 36 72 20"/></svg>
        <div class="av-jan" id="av-jan"><div class="av-bar"><i></i><i></i><i></i><span id="av-site"></span></div>
          <div class="quadro" id="trib-q" role="application" aria-label="Página do tribunal"><img id="trib-i" alt="" draggable="false">
            <div class="av-c" data-c="calma"><span class="varre"></span><span class="lin"></span><span class="lin"></span><span class="lin"></span><span class="lin"></span></div>
            <div class="av-c" data-c="entrar"><span class="campo"><i></i></span><span class="campo"><i></i></span><span class="bt"></span></div>
            <div class="av-c" data-c="ler"><span class="scan"></span><span class="lin"></span><span class="lin"></span><span class="lin"></span><span class="lin"></span><span class="lin"></span><span class="lin"></span></div>
            <div class="av-c" data-c="docs"><span class="arq"></span></div>
            <div class="av-c" data-c="converter"><span class="arq"></span><span class="seta">›</span><span class="md"><i></i><i></i><i></i><i></i></span></div>
            <div class="av-c" data-c="planilha"><span class="grade"></span></div>
            <div class="av-c" data-c="pensar"><svg viewBox="-50 -50 100 100"><path d="M0-7C.5-1 1-.5 7 0C1 .5.5 1 0 7C-.5 1-1 .5-7 0C-1-.5-.5-1 0-7Z" transform="translate(0-34)"/><path d="M0-7C.5-1 1-.5 7 0C1 .5.5 1 0 7C-.5 1-1 .5-7 0C-1-.5-.5-1 0-7Z" transform="translate(29.4 17)" opacity=".6"/><path d="M0-7C.5-1 1-.5 7 0C1 .5.5 1 0 7C-.5 1-1 .5-7 0C-1-.5-.5-1 0-7Z" transform="translate(-29.4 17)" opacity=".35"/></svg></div>
          </div></div>
      </div>
      <p class="c pq" id="trib-d" hidden>Clique e digite na página acima. Para sair dela pelo teclado, aperte Esc.</p>
      <div class="av-barra" id="av-p" role="progressbar" aria-label="Andamento" aria-valuemin="0" aria-valuemax="100"><i></i></div>
    </div>
    <div class="cd terminal" id="av-term" role="log" aria-label="O que o ONO está fazendo"></div>
  </div></section>

''')
troca('    <div class="cd"><h2>Tribunais das rotinas</h2>','  </div></section>\n  </main>','''    <div class="cd"><h2>Tribunais das rotinas</h2>
      <div class="rot">TRTs da pauta <button class="lk" data-acao="trts-todos">marcar todos</button> <button class="lk" data-acao="trts-nenhum">limpar</button></div>
      <div class="chips" id="k-trts"></div>
      <div class="rot">eproc</div><div class="chips" id="k-eproc"></div>
      <div class="rot">Justiça comum e federal, só 1º grau</div><div class="chips" id="k-pje2"></div>
      <div class="linha-b"><button class="pl on" data-acao="salvar-tribunais">Guardar tribunais</button>
        <label class="marca"><input type="checkbox" id="lembrar" data-liga="lembrar_dispositivo"> Marcar este computador como confiável no eproc</label><span class="erro" role="alert"></span></div>
    </div>
    <div class="par">
      <div class="cd"><h2>Onde achar o cliente <span class="est" id="e-busca"></span></h2>
        <label class="marca"><input type="checkbox" id="u-infinitum" data-liga="usar_infinitum"> Infinitum, pela sua conta do Claude</label>
        <label class="marca"><input type="checkbox" id="u-astrea" data-liga="usar_astrea"> Astrea, por uma lista neste computador</label>
        <div class="linha-b"><button class="pl" data-acao="astrea">Atualizar lista do Astrea</button><span class="c pq" id="r-astrea" role="status"></span><span class="erro" role="alert"></span></div></div>
      <div class="cd"><h2>Claude <span class="est" id="e-claude"></span></h2>
        <p class="c pq" id="t-claude"></p>
        <div class="linha-b"><button class="pl" data-acao="claude-login" id="b-claude">Entrar na conta</button><button class="pl" data-acao="claude">Verificar de novo</button><span class="erro" role="alert"></span></div></div></div>
    <div class="cd"><h2>Pastas</h2>
      <form id="f-pastas"><div class="par">
        <div><label for="pp">Processos baixados</label><div class="com-b"><input id="pp"><button type="button" class="pl" data-pasta="pp">Escolher</button></div></div>
        <div><label for="pa">Pautas de audiência</label><div class="com-b"><input id="pa"><button type="button" class="pl" data-pasta="pa">Escolher</button></div></div></div>
        <div class="linha-b"><button class="pl on">Guardar pastas</button><span class="erro" role="alert"></span></div></form></div>
    <div class="cd"><div class="cab meio"><h2>Remover meu acesso</h2><button class="pl ponta" id="b-apagar">Remover acesso</button></div>
      <p class="c pq">Apaga deste computador o CPF, as senhas, o autenticador e as sessões. O Robô PJe antigo também perde o acesso. Os processos baixados ficam.</p><span class="erro" role="alert"></span></div>
''')
open(B+'index.html','w',encoding='utf-8').write(s)

c=open(B+'ono.css',encoding='utf-8').read()
i=c.index('/* a página do tribunal dentro do ONO'); j=c.index('/* ------------------------------------------------------------------ avatar')
c=c[:i]+'''/* cards enxutos: campo e botão na mesma linha, dois cards curtos lado a lado e uma linha por execução */
.par{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:var(--e)}
.fila{display:flex;flex-wrap:wrap;gap:var(--e);align-items:flex-end;margin-top:var(--e)}.fila>div{flex:0 1 168px}.fila label{margin-top:0}.fila .pl{margin-bottom:2px}
.linha-b.junta{margin-top:0}.ponta{margin-left:auto}.linha-b .marca{margin:0 0 0 var(--e)}.cab.meio{align-items:center}
form>h2+textarea{margin-top:var(--e)}.cd>.erro,.cd>form>.erro{display:block;margin-top:var(--e)}.cd>.erro:empty{display:none}
.linhas article{display:grid;grid-template-columns:minmax(0,1.1fr) minmax(0,1.6fr) auto;gap:0 calc(1.5*var(--e));align-items:center;min-height:48px;padding:var(--e) 0;border-top:1px solid var(--fio)}
.linhas article:first-child{border-top:0}.linhas strong{font-weight:500}.linhas .c{margin:0;font-size:12px}.linhas .linha-b{margin:0;justify-content:flex-end}.linhas .anda{margin:0;font-size:12px}
.linhas .vazio{padding:calc(1.5*var(--e)) 0 0;text-align:left;font-size:12px}
@media(max-width:620px){.linhas article{grid-template-columns:minmax(0,1fr)}.linhas .linha-b{justify-content:flex-start}}

/* Ao vivo: o ONO olha a janela do tribunal, ligado a ela por um fio; embaixo, linha a linha, o que está acontecendo. Só transform e opacity se mexem. */
.av .cab{align-items:center;min-height:32px}.av .cab .pl{margin-left:auto}.av strong{display:inline-flex;align-items:center;gap:var(--e)}
.av-ponto{position:relative;width:8px;height:8px;border-radius:4px;background:var(--ok)}.av-ponto::after{content:"";position:absolute;inset:0;border-radius:4px;background:var(--ok);animation:av-vivo 1.6s ease-out infinite}
@keyframes av-vivo{from{opacity:.6}to{transform:scale(3);opacity:0}}
.av.calma .av-ponto{background:var(--cinza)}.av.calma .av-ponto::after{animation:none;opacity:0}
.av-cena{position:relative;display:grid;grid-template-columns:minmax(0,1fr) 72px minmax(0,1.7fr);align-items:center;margin-top:var(--e)}
.av-ono{display:grid;place-items:center;background:radial-gradient(closest-side,color-mix(in srgb,var(--halo) 9%,transparent),transparent);aspect-ratio:1.5}
.av-ono .oculos{width:min(100%,250px);height:auto;margin:0}
.sinapse{width:72px;height:40px;overflow:visible}.sinapse path{fill:none;stroke-linecap:round}.fio{stroke:var(--cinza);stroke-width:1.4;opacity:.45;stroke-dasharray:2 5}
.pulso{stroke:var(--ok);stroke-width:2.2;stroke-dasharray:10 90;animation:av-vai 1s linear infinite}.av.volta .pulso{animation-direction:reverse}.av.calma .pulso{opacity:0}
@keyframes av-vai{from{stroke-dashoffset:100}to{stroke-dashoffset:0}}
.av-jan{border-radius:calc(var(--rc) - var(--e));overflow:hidden;border:1px solid color-mix(in srgb,var(--texto) 18%,transparent);background:var(--solido);transform-origin:0 0}
.av-bar{display:flex;align-items:center;gap:6px;height:28px;padding:0 12px;border-bottom:1px solid var(--fio);font-size:11px;color:var(--cinza)}.av-bar i{width:6px;height:6px;border-radius:3px;background:var(--cinza);opacity:.5}.av-bar span{margin-left:6px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.quadro{position:relative;aspect-ratio:1280/860;overflow:hidden;user-select:none;outline-offset:-2px}
.quadro img{position:absolute;inset:0;z-index:1;width:100%;height:100%;opacity:0;transition:opacity var(--d2)}.quadro.site img[src]{opacity:1}
.quadro.sua{touch-action:none}#trib-d{margin:var(--e) 0 0}
.av.grande .av-cena{grid-template-columns:minmax(0,1fr)}.av.grande :is(.av-ono,.sinapse){display:none}
.av-barra{height:4px;border-radius:2px;margin-top:calc(1.5*var(--e));overflow:hidden;background:color-mix(in srgb,var(--texto) 10%,transparent);opacity:0;transition:opacity var(--d2)}.av-barra.on{opacity:1}
.av-barra i{display:block;height:100%;background:var(--ok);transform:scaleX(var(--p,0));transform-origin:0 0;transition:transform var(--d3) var(--anda)}
/* cenas da janelinha, quando não há página do site para mostrar */
.av-c{position:absolute;inset:0;padding:8% 10%;display:none;flex-direction:column;justify-content:center;gap:7%}.av-c.on{display:flex;animation:aparece-c var(--d3) both}@keyframes aparece-c{from{opacity:0}}
.lin{display:block;flex:none;height:8px;border-radius:4px;background:var(--cinza);opacity:.35}.lin:nth-child(2n){width:85%}.lin:nth-child(3n){width:60%}
[data-c=calma]{gap:0;padding:0 10%;justify-content:space-evenly}.varre{position:absolute;left:6%;right:6%;top:6%;height:19%;border-radius:12px;background:color-mix(in srgb,var(--ok) 12%,transparent);box-shadow:inset 0 0 0 1px color-mix(in srgb,var(--ok) 40%,transparent);animation:av-varre 8s cubic-bezier(.65,0,.35,1) infinite}
@keyframes av-varre{0%,8%,100%{transform:none}25%,33%{transform:translateY(121%)}50%,58%{transform:translateY(242%)}75%,83%{transform:translateY(363%)}}
.scan{position:absolute;inset:0;background:linear-gradient(var(--ok),var(--ok)) 0 0/100% 2px no-repeat;opacity:.7;animation:av-scan 2.4s ease-in-out infinite}@keyframes av-scan{0%,100%{transform:translateY(4%)}50%{transform:translateY(94%)}}
[data-c=entrar]{align-items:center;gap:12px}.campo{width:52%;height:32px;border-radius:16px;border:1px solid color-mix(in srgb,var(--texto) 30%,transparent);padding:0 16px;display:flex;align-items:center}
.campo i{width:70%;height:6px;border-radius:3px;background:var(--ok);transform-origin:0 0;animation:av-digita 3s steps(12) infinite}.campo+.campo i{animation-delay:.4s}@keyframes av-digita{0%{transform:scaleX(0)}50%,100%{transform:none}}
.bt{width:30%;height:32px;border-radius:16px;background:var(--texto);animation:av-bt 3s infinite}@keyframes av-bt{0%,70%,90%,100%{transform:none}80%{transform:scale(.94)}}
.av-c:is([data-c=docs],[data-c=converter],[data-c=planilha],[data-c=pensar]){flex-direction:row;align-items:center;gap:32px}
.arq{width:84px;height:108px;border-radius:8px;border:2px solid var(--texto);background:repeating-linear-gradient(var(--cinza) 0 3px,transparent 3px 14px) 14px 26px/52px 60px no-repeat}
[data-c=docs] .arq{animation:av-desce 2.4s cubic-bezier(.45,0,.55,1) infinite}@keyframes av-desce{0%{transform:translateY(-28px);opacity:0}25%,70%{transform:none;opacity:1}100%{transform:translateY(28px);opacity:0}}
.seta{font-size:32px;line-height:1;color:var(--ok)}.md{display:grid;gap:12px;width:108px}.md i{height:6px;border-radius:3px;background:var(--ok);transform-origin:0 0;animation:av-escreve 3s steps(10) infinite backwards}.md i:nth-child(2){animation-delay:.3s;width:80%}.md i:nth-child(3){animation-delay:.6s}.md i:nth-child(4){animation-delay:.9s;width:60%}
@keyframes av-escreve{0%{transform:scaleX(0)}40%,100%{transform:none}}
.grade{display:grid;grid-template-columns:repeat(4,48px);gap:6px}.grade i{height:20px;border-radius:4px;background:var(--texto);animation:av-cela 3.2s calc(var(--n)*90ms) infinite both}@keyframes av-cela{0%{opacity:.1}20%,80%{opacity:.6}100%{opacity:.1}}
[data-c=pensar] svg{width:150px;height:150px;fill:var(--ok);animation:av-gira 5s linear infinite}@keyframes av-gira{to{transform:rotate(360deg)}}
.terminal{height:224px;overflow-y:auto;font:400 12px/20px "JetBrains Mono",Consolas,"Cascadia Mono",monospace;scrollbar-width:thin}
.ln{display:grid;grid-template-columns:64px 12px minmax(0,1fr);gap:4px;color:var(--cinza);overflow-wrap:anywhere}.ln .p{color:var(--ok)}.ln:is(.atual,.fl) .t{color:var(--texto)}.ln .cv{color:var(--cinza)}
.ln .cur{display:inline-block;width:.55em;height:1.05em;margin-left:2px;vertical-align:-.15em;background:var(--ok);animation:av-pisca 1s steps(1) infinite}@keyframes av-pisca{50%{opacity:0}}
@media(max-width:620px){.av-cena{grid-template-columns:minmax(0,1fr)}.av :is(.av-ono,.sinapse){display:none}}

'''+c[j:]
open(B+'ono.css','w',encoding='utf-8').write(c)

g=open(B+'ono.js',encoding='utf-8').read()
i=g.index('/* ---------------------------------------------------------------- a página do tribunal'); j=g.index('let assistindo = false;')
g=g[:i]+'''/* ---------------------------------------------------------------- ao vivo: o ONO, a página do tribunal e o que está acontecendo */
let olhando = false, pedia = false, quadro = 0, grande = false, cena = '';
$('#av-ono').append((o => { o.removeAttribute('id'); o.removeAttribute('width'); o.removeAttribute('height'); return o; })($('#oculos').cloneNode(true)));
$('.grade').append(...Array.from({length: 20}, (_, n) => { const c = h('i', {}); c.style.setProperty('--n', n); return c; }));
const QUEM = {navegador: 'Navegador do ONO', claude: 'Claude'}, VOLTA = ['ler', 'docs', 'planilha'];   // nestas, a informação vem do site para o ONO
function ampliar(sim) {   // a janela cresce do lugar em que está
  const j = $('#av-jan'), a = j.getBoundingClientRect(); $('#av').classList.toggle('grande', sim);
  const b = j.getBoundingClientRect();
  if (a.width && b.width && Math.abs(a.width - b.width) > 1 && !calmo()) j.animate([{transform: `translate(${a.left - b.left}px,${a.top - b.top}px) scale(${a.width / b.width})`}, {transform: 'none'}], {duration: 400, easing: CURVA.anda});
}
function tribunal() {
  const a = E.agora, sua = !!(a.tela && a.precisa), q = $('#trib-q'), chegou = sua && !pedia;
  pedia = sua;
  // quando o site precisa da pessoa, a tela Ao vivo abre sozinha, menos se ela estiver escrevendo em outro lugar
  if (chegou && aba !== 'aovivo' && !document.activeElement.matches('input,textarea')) return ir('aovivo');
  olhando = a.tela && aba === 'aovivo';
  if (!a.tela) grande = false;
  if (aba !== 'aovivo') return;
  const ativa = E.vivo.ativas[E.vivo.ativas.length - 1], nova = sua ? 'entrar' : ativa ? ativa.cena : 'calma';
  $('#av').classList.toggle('calma', !ativa); $('#av').classList.toggle('volta', VOLTA.includes(nova));
  $('#av-sobre').textContent = ativa ? ativa.sobre || QUEM[ativa.quem] : 'Nada em andamento';
  if (nova !== cena) { cena = nova; $$('.av-c').forEach(c => c.classList.toggle('on', c.dataset.c === cena)); }
  $('#trib-t').hidden = !sua; $('#trib-t').textContent = sua ? a.precisa : ''; $('#trib-d').hidden = !sua;
  q.classList.toggle('sua', sua); q.classList.toggle('site', a.tela && (sua || grande || ['entrar', 'ler'].includes(cena)));
  if (sua) q.tabIndex = 0; else q.removeAttribute('tabindex');
  if ($('#av').classList.contains('grande') !== (sua || grande)) ampliar(sua || grande);
  $('#trib-b').hidden = !a.tela || sua; $('#trib-b').textContent = grande ? 'Reduzir' : 'Ampliar'; $('#trib-b').setAttribute('aria-pressed', grande);
  if (!a.tela) $('#av-site').textContent = ativa ? QUEM[ativa.quem] : 'O navegador abre aqui quando houver trabalho';
  const p = ativa && ativa.parte; $('#av-p').classList.toggle('on', p != null); $('#av-p i').style.setProperty('--p', p || 0); $('#av-p').setAttribute('aria-valuenow', Math.round((p || 0) * 100));
  terminal();
  if (olhando) assistir();
}
/* A linha de agora é digitada; se só o contador mudou, continua de onde o texto ainda é igual. */
let digita = {id: null, texto: '', k: 0, relogio: 0}, terminalAntes = '';
function terminal() {
  const v = E.vivo, t = $('#av-term'), marca = JSON.stringify(v);
  if (marca === terminalAntes && t.children.length) return;
  terminalAntes = marca;
  const embaixo = t.scrollHeight - t.scrollTop - t.clientHeight < 24;   // quem subiu para ler não é puxado de volta
  const linha = (x, cl) => h('div', {class: 'ln ' + cl}, h('span', {}, x.quando.slice(11)), h('span', {class: 'p'}, '>'), h('span', {class: 't'}, x.texto, x.sobre && h('span', {class: 'cv'}, ' · ' + x.sobre)));
  t.replaceChildren(...v.recentes.map(x => linha(x, x.falha ? 'fl' : '')), ...v.ativas.map(x => linha(x, 'atual')));
  const x = v.ativas[v.ativas.length - 1];
  if (!x) { t.append(h('div', {class: 'ln'}, h('span', {}), h('span', {class: 'p'}, '>'), h('span', {class: 't'}, v.recentes.length ? 'Esperando o próximo pedido' : 'Nada em andamento. Peça algo em Consultar ou em Rotinas e acompanhe aqui.', h('span', {class: 'cur'})))); digita.id = null; }
  else {
    let k = 0;
    if (digita.id === x.id) while (k < digita.k && x.texto[k] === digita.texto[k]) k++;
    digita = {...digita, id: x.id, texto: x.texto, k: calmo() ? x.texto.length : k}; digitar();
  }
  if (embaixo) t.scrollTop = t.scrollHeight;
}
function digitar() {
  clearTimeout(digita.relogio);
  const t = $('#av-term .ln:last-child .t');
  if (!t || digita.id == null) return;
  t.replaceChildren(digita.texto.slice(0, digita.k), h('span', {class: 'cur'}));
  if (digita.k < digita.texto.length) { digita.k++; digita.relogio = setTimeout(digitar, 18); }
}
'''+g[j:]
open(B+'ono.js','w',encoding='utf-8').write(g)
sub(B+'ono.js',[
("img.alt = 'Imagem de ' + (r.headers.get('X-Site') || 'uma página em branco');","const site = r.headers.get('X-Site'); img.alt = 'Imagem de ' + (site || 'uma página em branco'); if (E.agora.tela) $('#av-site').textContent = site || 'Abrindo a página';"),
("$('#trib-b').addEventListener('click', () => { olhando = !olhando; tribunal(); });","$('#trib-b').addEventListener('click', () => { grande = !grande; tribunal(); });"),
("return $('#trib-b').focus();","return $('#abas .on').focus();"),
("setInterval(atualizar, 2000);","let batida = 0;\nsetInterval(() => { if (batida++ % 2 || aba === 'aovivo') atualizar(); }, 1000);   // na tela Ao vivo, de segundo em segundo"),
("$('#linha').textContent = E.agora.precisa ? '' : E.agora.linha;","const viva = E.vivo.ativas[E.vivo.ativas.length - 1]; $('#linha').textContent = E.agora.precisa || aba === 'aovivo' || !viva ? '' : viva.texto;"),
("const av = (E.agora.tela ? '' : E.agora.precisa) ||","const av = (E.agora.tela && aba === 'aovivo' ? '' : E.agora.precisa) ||"),
("h('p', {}, E.agora.precisa)));","h('p', {}, E.agora.precisa),\n    h('div', {class: 'linha-b'}, h('button', {class: 'pl on', onclick: () => ir('aovivo')}, 'Abrir Ao vivo'))));"),
("E.agora, v, E.claude","E.agora, E.vivo, v, E.claude"),
("  const d = {nome: f.dataset.rotina};","  const quem = ev.submitter || f.querySelector('.on'), d = {nome: quem.dataset.nome || f.dataset.rotina};"),
("  fazer(f.querySelector('.on'), 'rotina', d, 'Na fila. Acompanhe abaixo, em Execuções.');","  fazer(quem, 'rotina', d, d.nome === 'pauta' ? '' : 'Na fila. Acompanhe em Ao vivo.');"),
("  if (aba === 'rotinas') trocar(","  if (aba === 'rotinas') pauta();\n  if (aba === 'rotinas') trocar("),
("/* ícones lucide-static","/* ícones lucide-static"),
("({contraste:","({baixar: '<path d=\"M12 15V3\"/><path d=\"M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4\"/><path d=\"m7 10 5 5 5-5\"/>', certo: '<path d=\"M20 6 9 17l-5-5\"/>', contraste:"),
("h('strong', {}, 'O site está","h('strong', {}, 'O site está"),
])
g=open(B+'ono.js',encoding='utf-8').read()
i=g.index('function cartaoRotina(r) {'); j=g.index('function pendencias()')
g=g[:i]+'''/* Baixar: põe uma cópia em Downloads. O botão diz o que aconteceu e passa a abrir o arquivo baixado. */
const nomeArq = f => f.split(/[\\\\/]/).pop(), baixados = {};
function baixar(f, inteiro) {
  const ja = baixados[f], i = h('span', {class: 'i', 'aria-hidden': 'true'}); i.innerHTML = ICONES[ja ? 'certo' : 'baixar'];
  return h('button', {class: 'pl', type: 'button', title: ja || f, onclick: async ev => {
    if (ja) return fazer(ev.currentTarget, 'abrir', {arquivo: f});
    const r = await fazer(ev.currentTarget, 'baixar', {arquivo: f}); if (r) { baixados[f] = r.arquivo; desenhar(true); }
  }}, i, ja ? 'Abrir planilha' : inteiro ? nomeArq(f) : 'Baixar');
}
function pauta() {   // o resultado aparece ao lado do botão que pediu
  const r = E.rotinas.find(r => r.nome === 'pauta'), viva = r && ['fila', 'rodando'].includes(r.estado), f = r && r.arquivos[0];
  $('#pauta-arq').replaceChildren(...(f ? [baixar(f, true)] : []));
  $('#pauta-r').replaceChildren(...(!r ? [] : viva ? [h('div', {class: 'linha-b'}, andando(r.texto || 'Esperando a vez'), botao('Cancelar', 'rotina-cancelar', {id: r.id}))]
    : f && baixados[f] ? [h('p', {class: 'c pq'}, 'Baixado em ' + baixados[f])] : r.texto === 'Pronto.' ? [] : [h('p', {class: 'c pq'}, r.texto)]));
}
function cartaoRotina(r) {
  const viva = ['fila', 'rodando'].includes(r.estado);
  return h('article', {}, h('div', {}, h('strong', {}, r.titulo), h('div', {class: 'c'}, quando(r.quando))),
    viva ? andando(r.texto || 'Esperando a vez') : h('p', {class: 'c'}, r.texto === 'Pronto.' ? EST[r.estado] : r.texto),
    h('div', {class: 'linha-b'}, r.arquivos.map(f => baixar(f)), viva && botao('Cancelar', 'rotina-cancelar', {id: r.id}), h('span', {class: 'erro', role: 'alert'})));
}

'''+g[j:]
open(B+'ono.js','w',encoding='utf-8').write(g)
m=open('/tmp/ono/n/montar.py',encoding='utf-8').read()
m=m.replace("$$('#oculos .olhar')","$$('.oculos .olhar')").replace('.abas,.aviso,.trib,main)','.abas,.aviso,main)')
open('/tmp/ono/n/montar.py','w',encoding='utf-8').write(m)
