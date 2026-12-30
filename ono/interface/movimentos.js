/* Ícones: Lucide (licença ISC). Quem usa: ono.js, por blocoMov(p, processo, cliente, empresa). Edita-se aqui: não é gerado pelo montar.py. */
const MI={"sen": "<path d=\"m14 13-8.381 8.38a1 1 0 0 1-3.001-3l8.384-8.381\" /> <path d=\"m16 16 6-6\" /> <path d=\"m21.5 10.5-8-8\" /> <path d=\"m8 8 6-6\" /> <path d=\"m8.5 7.5 8 8\" />", "dec": "<path d=\"m14 13-8.381 8.38a1 1 0 0 1-3.001-3l8.384-8.381\" /> <path d=\"m16 16 6-6\" /> <path d=\"m21.5 10.5-8-8\" /> <path d=\"m8 8 6-6\" /> <path d=\"m8.5 7.5 8 8\" />", "des": "<path d=\"M6 22a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h8a2.4 2.4 0 0 1 1.704.706l3.588 3.588A2.4 2.4 0 0 1 20 8v12a2 2 0 0 1-2 2z\" /> <path d=\"M14 2v5a1 1 0 0 0 1 1h5\" /> <path d=\"M10 9H8\" /> <path d=\"M16 13H8\" /> <path d=\"M16 17H8\" />", "aud": "<path d=\"M8 2v3\" /> <path d=\"M16 2v3\" /> <rect x=\"3\" y=\"3\" width=\"18\" height=\"18\" rx=\"2\" /> <path d=\"M3 9h18\" /> <path d=\"M8 13h.01\" /> <path d=\"M12 13h.01\" /> <path d=\"M16 13h.01\" /> <path d=\"M8 17h.01\" /> <path d=\"M12 17h.01\" /> <path d=\"M16 17h.01\" />", "per": "<path d=\"M11 2v2\" /> <path d=\"M5 2v2\" /> <path d=\"M5 3H4a2 2 0 0 0-2 2v4a6 6 0 0 0 12 0V5a2 2 0 0 0-2-2h-1\" /> <path d=\"M8 15a6 6 0 0 0 12 0v-3\" /> <circle cx=\"20\" cy=\"10\" r=\"2\" />", "pet": "<path d=\"M6 22a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h8a2.4 2.4 0 0 1 1.704.706l3.588 3.588A2.4 2.4 0 0 1 20 8v12a2 2 0 0 1-2 2z\" /> <path d=\"M14 2v5a1 1 0 0 0 1 1h5\" /> <path d=\"M10 9H8\" /> <path d=\"M16 13H8\" /> <path d=\"M16 17H8\" />", "praz": "<circle cx=\"12\" cy=\"12\" r=\"10\" /> <path d=\"M12 6v6l4 2\" />", "rec": "<path d=\"M7 7h10v10\" /> <path d=\"M7 17 17 7\" />", "pag": "<rect width=\"20\" height=\"12\" x=\"2\" y=\"6\" rx=\"2\" /> <circle cx=\"12\" cy=\"12\" r=\"2\" /> <path d=\"M6 12h.01M18 12h.01\" />", "conc": "<path d=\"M12 3v18\" /> <path d=\"m19 8 3 8a5 5 0 0 1-6 0zV7\" /> <path d=\"M3 7h1a17 17 0 0 0 8-2 17 17 0 0 0 8 2h1\" /> <path d=\"m5 8 3 8a5 5 0 0 1-6 0zV7\" /> <path d=\"M7 21h10\" />", "ini": "<path d=\"M4 22V4a1 1 0 0 1 .4-.8A6 6 0 0 1 8 2c3 0 5 2 7.333 2q2 0 3.067-.8A1 1 0 0 1 20 4v10a1 1 0 0 1-.4.8A6 6 0 0 1 16 16c-3 0-5-2-8-2a6 6 0 0 0-4 1.528\" />", "out": "<circle cx=\"12\" cy=\"12\" r=\"1\" /> <circle cx=\"12\" cy=\"12\" r=\"10\" />", "seta": "<path d=\"m6 9 6 6 6-6\" />", "calc": "<rect width=\"16\" height=\"20\" x=\"4\" y=\"2\" rx=\"2\" /> <line x1=\"8\" x2=\"16\" y1=\"6\" y2=\"6\" /> <line x1=\"16\" x2=\"16\" y1=\"14\" y2=\"18\" /> <path d=\"M16 10h.01\" /> <path d=\"M12 10h.01\" /> <path d=\"M8 10h.01\" /> <path d=\"M12 14h.01\" /> <path d=\"M8 14h.01\" /> <path d=\"M12 18h.01\" /> <path d=\"M8 18h.01\" />", "aco": "<path d=\"m11 17 2 2a1 1 0 1 0 3-3\" /> <path d=\"m14 14 2.5 2.5a1 1 0 1 0 3-3l-3.88-3.88a3 3 0 0 0-4.24 0l-.88.88a1 1 0 1 1-3-3l2.81-2.81a5.79 5.79 0 0 1 7.06-.87l.47.28a2 2 0 0 0 1.42.25L21 4\" /> <path d=\"m21 3 1 11h-2\" /> <path d=\"M3 3 2 14l6.5 6.5a1 1 0 1 0 3-3\" /> <path d=\"M3 4h8\" />"};
/* Movimentações do processo: cada linha do tribunal vira tipo + frase curta. O que o ONO não reconhece aparece inteiro, nunca some. */
const Mov = (() => {
  const lim = s => (s || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/\s+/g, ' ').trim();
  const br = s => s.slice(0, 10).split('-').reverse().join('/');
  const Mai = s => s && s[0].toUpperCase() + s.slice(1);
  const hora = t => { const m = t.match(/(\d\d\/\d\d\/\d{4}) (\d\d):(\d\d)/); return m ? `${m[1]} às ${+m[2]}h${m[3] === '00' ? '' : m[3]}` : ''; };
  /* o tipo da audiência sai do texto do tribunal, inteiro: inicial, una, de instrução, de encerramento de instrução, de conciliação (execução)... */
  const TIPO = /^audi[eê]ncia\s+(.*?)\s*(por videoconfer[eê]ncia|telepresencial|virtual|h[ií]brida|presencial)?\s*(?:(?:re)?designad|cancelad|realizad|adiad|redesignad|n[aã]o realizad)/i;
  const aud = t => { const x = ((t.match(TIPO) || [])[1] || '').trim(); return 'Audiência ' + (x ? (/^(instru|concilia|julga|encerra)/i.test(x) ? 'de ' : '') + x[0].toLowerCase() + x.slice(1) : '(tipo não informado)'); };
  const modo = t => ((t.match(TIPO) || [])[2] || '').toLowerCase();
  const quem = t => { const m = t.match(/(?:\ba\(o\)|\bprazo de|\) de|(?:Revista|Ordinário|Petição|Declaração|recurso|Agravo|Instrumento) de|gratuidade da justiça a|judiciária gratuita a) (.+?)(?: em \d\d\/\d\d\/\d{4}| sem efeito suspensivo| - CP?NPJ.*| - CPF.*|: ?[\d./-]+.*)?$/i); return m ? m[1].trim() : ''; };
  const dentro = t => (t.match(/\(([^()]*(?:\([^()]*\))?[^()]*)\)\s*$/) || [])[1] || '';
  const fim = t => /nao provido/.test(t) ? 'negado' : /provido em parte/.test(t) ? 'aceito em parte' : /provido/.test(t) ? 'aceito' : '';
  const proc = t => /improcedente/.test(t) ? 'improcedente' : /procedente.*em parte|parcialmente procedente/.test(t) ? 'procedente em parte' : 'procedente';
  const incid = t => { const m = t.match(/\([^/]*\/ ?([^)]+?) ?\) de /); return m ? m[1].trim() : ''; };   // julgou um incidente (embargos à execução), não o processo
  const recurso = t => (t.match(/agravo de instrumento em recurso de revista|agravo de instrumento em recurso ordin[aá]rio|agravo de instrumento|agravo de peti[cç][aã]o|agravo interno|agravo|recurso de revista|recurso ordin[aá]rio|recurso adesivo|recurso/i) || ['Recurso'])[0];
  const de = t => { const n = recurso(t), i = t.toLowerCase().lastIndexOf(n.toLowerCase()), q = quem('prazo' + (/embargos de declara/i.test(t) ? t.replace(/^.*?declara[cç][aã]o/i, '') : t.slice(i + n.length))); return q && 'de ' + q; };   // de quem é o recurso
  const pet = t => t.replace(/^juntada a peti[cç][aã]o de /i, '');

  /* Cada regra: [como o tribunal escreve, tipo, peso, título, detalhe]. Peso 1: decide ou muda o rumo; 2: importa; 3: petição ou documento; 0: rotina, recolhida.
     Escritas sobre andamentos de verdade do PJe da Justiça do Trabalho. A primeira que bate vale. */
  const M = [
    [/^distribuid/, 'ini', 2, 'Processo protocolado'],
    [/^redistribuid/, 'ini', 2, 'Processo redistribuído', t => t.replace(/^\S+ /, '')],
    [/^audiencia.*(re)?designad/, 'aud', 2, t => aud(t) + ' marcada', t => [hora(t) && 'para ' + hora(t), modo(t)].filter(Boolean).join(', ')],
    [/^audiencia.*cancelad/, 'aud', 2, t => aud(t) + ' cancelada', t => hora(t) && 'seria em ' + hora(t)],
    [/^audiencia.*realizad/, 'aud', 2, t => aud(t) + ' realizada'],
    [/^incluid\S* em pauta/, 'aud', 2, 'Julgamento marcado', t => hora(t) && 'para ' + hora(t)],
    [/^deliberado em sessao/, 'aud', 2, 'Sessão de julgamento', dentro],
    [/^julgad/, 'sen', 1, t => incid(t) ? 'Decisão sobre ' + incid(t) : 'Sentença', t => Mai(proc(lim(t))), 9],
    [/^indeferida a peticao inicial/, 'sen', 1, 'Petição inicial recusada', '', 9],
    [/^declarada a decadencia/, 'sen', 1, 'Prescrição ou decadência reconhecida', '', 9],
    [/^(nao )?conhecid.*recurso/, 'sen', 1, t => /^nao/.test(lim(t)) ? 'Recurso não analisado' : 'Recurso julgado', t => [de(t), fim(lim(t))].filter(Boolean).join(': '), 9],
    [/^prejudicad/, 'dec', 1, 'Recurso prejudicado', de, 8],
    [/^(nao )?admitido o/, 'dec', 1, t => recurso(t) + (/^nao/.test(lim(t)) ? ' não admitido' : ' admitido'), de, 8],
    [/^(nao )?recebid\S* o\S* (recurso|agravo)/, 'rec', 2, t => recurso(t) + (/^nao/.test(lim(t)) ? ' não admitido' : ' admitido'), de],
    [/^(nao )?acolhid\S* (em parte )?os embargos de declaracao/, 'dec', 1, t => 'Embargos de declaração ' + (/^nao/.test(lim(t)) ? 'negados' : /em parte/.test(lim(t)) ? 'aceitos em parte' : 'aceitos'), de, 8],
    [/^(nao )?concedida.*(tutela|liminar)/, 'dec', 1, t => (/liminar/i.test(t) ? 'Liminar ' : 'Tutela de urgência ') + (/^nao/.test(lim(t)) ? 'negada' : 'concedida'), '', 8],
    [/^(acolhida a excecao|declarada a incompetencia)/, 'dec', 1, 'Juiz se declarou incompetente', 'o processo muda de lugar', 8],
    [/^convertido o julgamento em diligencia/, 'dec', 1, 'Juiz pediu mais uma providência', 'antes de julgar', 8],
    [/^homologad.*(acordo|transacao)/, 'aco', 1, 'Acordo homologado', '', 9],
    [/^homologad.*(calculo|liquidacao)/, 'calc', 1, 'Cálculos aprovados', '', 8],
    [/^(nao )?concedida a (gratuidade|assistencia judiciaria)/, 'dec', 2, t => 'Justiça gratuita ' + (/^nao/.test(lim(t)) ? 'negada' : 'concedida'), '', 2],
    [/^arbitradas.*custas/, 'dec', 2, 'Custas do processo', t => [(t.match(/R\$ [\d.,]+\d/) || [])[0], /nao dispensadas/.test(lim(t)) ? '' : 'dispensadas'].filter(Boolean).join(', '), 1],
    [/^transitado em julgado/, 'dec', 1, 'Trânsito em julgado', t => (t.match(/em \d\d\/\d\d\/\d{4}/) || [''])[0]],
    [/^iniciada a liquidacao/, 'calc', 1, 'Começou a fase de cálculos'],
    [/^iniciada a execucao/, 'pag', 1, 'Começou a cobrança'],
    [/^arquivad/, 'dec', 1, t => /provis/.test(lim(t)) ? 'Arquivado provisoriamente' : 'Processo arquivado'],
    [/^suspens/, 'dec', 1, 'Processo suspenso', t => t.replace(/^suspens\S* o processo /i, '')],
    [/^expedid\S* alvara/, 'pag', 1, 'Alvará expedido', t => quem(t) && 'para ' + quem(t)],
    [/^conclus.*proferir sentenca/, 'conc', 1, 'Foi para o juiz dar a sentença'],
    [/^conclus.*julgamento dos embargos/, 'conc', 2, 'Foi para o juiz decidir os embargos'],
    [/^conclus.*(\(relatar\)|julgamento do agravo)/, 'conc', 2, 'Foi para o relator'],
    [/^(autos )?conclus.*julgamento/, 'conc', 2, 'Foi para julgamento'],
    [/^conclus.*decisao (de|do|da) (.+?) a /, 'conc', 2, 'Foi para o juiz decidir', t => (t.match(/decisão (?:de|do|da) (.+?) a [^a-z]/) || [])[1]],
    [/^remetid.*(tribunal superior|processar recurso)/, 'rec', 2, t => /superior/i.test(t) ? 'Processo enviado ao TST' : 'Processo enviado ao tribunal', 'para julgar o recurso'],
    [/^remetid.*(metodos consensuais|cejusc)/, 'aco', 2, 'Processo enviado para tentativa de acordo'],
    [/^(remetid|recebid).*novo julgamento/, 'dec', 1, 'Decisão anulada: haverá novo julgamento'],
    [/^devolvido o mandado/, 'praz', 2, 'Mandado devolvido', dentro],
    [/^proferido despacho/, 'des', 2, 'Despacho do juiz', '', 0],
    [/^juntada a peticao de .*(recurso|agravo|embargos)/, 'rec', 2, t => pet(t).replace(/ \(.*\)$/, ''), dentro],
    [/^juntada a peticao de/, 'pet', 3, t => pet(t).replace(/ \(.*\)$/, ''), dentro],
    [/^expedid\S* /, 'praz', 3, t => 'Expedição de ' + t.replace(/^expedid\S*\s+/i, '').replace(/\s+a\(o\).*$/i, '').toLowerCase(), t => quem(t) && 'para ' + quem(t)],
    [/^conclus|^encerrada a conclusao|^recebidos os autos|^remetidos os autos|^(in|ex)cluidos os autos.*digital|^recebido o mandado|^alterado o tipo de peticao/, 'rot', 0, 'andamento interno'],
  ];
  const DOC = [
    [/^sentenca\b/, 'sen', 1, 'Sentença', '', 7], [/^acordao\b/, 'sen', 1, 'Acórdão', '', 7], [/^decisao\b/, 'dec', 1, 'Decisão do juiz', '', 0], [/^despacho\b/, 'des', 2, 'Despacho do juiz', '', 0],
    [/^ata d[ae] audi/, 'aud', 2, 'Ata da audiência'], [/^alvara\b/, 'pag', 1, 'Alvará'], [/^(re)?designacao de audiencia$/, 'aud', 2, t => Mai(t), 'abra o documento para ver a data'],
    [/^apresentacao de laudo|^laudo pericial/, 'per', 2, 'Laudo do perito entregue'], [/^(apresentacao de )?esclarecimentos (ao laudo|peric|do perito)/, 'per', 2, 'Esclarecimentos do perito'],
    [/^indicacao de data de realizacao de diligencia/, 'per', 2, 'Perícia marcada', 'abra o documento para ver a data'], [/^apresentacao de proposta de honorarios/, 'per', 3, 'Perito pediu honorários'],
    [/^certidao d[eo] oficial/, 'praz', 2, 'Certidão do oficial de justiça'], [/^certidao (de |do )?transito/, 'dec', 2, 'Certidão de trânsito em julgado'],
    [/^certidao (automatica|de ciencia|de distribuicao|de redistribuicao|de autuacao|de inclusao em pauta|de decurso|e-?carta)/, 'rot', 0, 'andamento interno'],
  ];
  const TIT = [[/julgad\S* .*(procedente)/, 'sen'], [/pericia.*(designad|marcad)/, 'per'], [/alvara/, 'pag'], [/acordo.*homologad|homologad.*acordo/, 'aco'], [/sentenca/, 'sen'], [/acordao/, 'sen'], [/^decisao/, 'dec'], [/audiencia/, 'aud'], [/recurso|agravo|embargos/, 'rec'], [/peticao|contestacao/, 'pet']];   // outros sistemas: só o ícone; o texto fica como está
  const TITD = [[/^(agravo|recurso|embargos)/, 'rec'], [/^(peticao|contestacao|manifestacao|replica|razoes|contrarrazoes|contraminuta|impugnacao|habilitacao|emenda)/, 'pet']];
  const RX = {exp: /^expedid\S* (intimacao|notificacao)/, pub: /^(publicad|disponibilizad)\S* (?:\(a\) )?o\(a\) (intimacao|notificacao|acordao|edital|pauta de julgamento|\S+)/, cert: /^certidao de publicacao/, dec: /^decorrido o prazo/};
  const AVISO = /^(intimacao|notificacao|ciencia|e-?carta)\b/;   // o texto do aviso, que o tribunal junta à parte
  const PUB = {acordao: ['Acórdão publicado', 'pode abrir prazo'], edital: ['Edital publicado', ''], 'pauta de julgamento': ['Pauta de julgamento publicada', 'veja a data no texto']};
  /* de quem é a intimação ou o prazo. Só vai para a rotina o que é da outra parte com certeza; na dúvida, aparece. */
  const VAZIAS = /^(ltda|sociedade|empresa|companhia|brasil|servicos|comercio|industria|eireli|anonima|banco|grupo|nacional|transportes?|santos|silva|souza|oliveira|pereira|costa)$/;
  function deQuem(t, cli, emp) {
    const x = lim(t), c = lim(cli); if (c.includes(' ') && x.includes(c)) return 'nosso';
    return c && lim(emp).split(/[^a-z0-9]+/).some(p => p.length > 3 && !VAZIAS.test(p) && !c.split(' ').includes(p) && new RegExp('\\b' + p + '\\b').test(x)) ? 'outra' : 'nao sei';
  }
  const lista = ns => { ns = ns.filter(Boolean); return ns.length > 2 ? `${ns.length} pessoas: abra para ver` : ns.join(', '); };
  const seg = (a, b) => Math.abs(new Date(a.data) - new Date(b.data)) / 1000;

  function arrumar(movs, cli, emp) {
    const out = [], ls = movs.map((m, i) => ({...m, i, titulo: m.titulo.replace(/\s+/g, ' ').trim(), t: lim(m.titulo)})).sort((a, b) => a.data < b.data ? -1 : a.data > b.data ? 1 : a.i - b.i);
    let ult = null, pub = null;
    const copia = new Map();   // o 2º grau repete as peças do 1º: a cópia entra no original
    const item = (m, k, peso, titulo, det, forca) => { const o = {k, peso, titulo, det: det || '', forca, data: m.data.slice(0, 10), orig: [m], anexos: 0}; out.push(o); return o; };
    const grau = (o, m) => o.orig[0].grau === m.grau;
    for (const m of ls) {
      const dia = m.data.slice(0, 10), rec = out.slice(-6).reverse().filter(o => grau(o, m));
      const ch = m.documento && m.data + '|' + (m.id_unico || '') + '|' + m.t, irmao = ch && copia.get(ch);
      if (irmao && irmao.m.grau !== m.grau) { const o = out.find(o => o.orig.includes(irmao.m)); if (o) { o.orig.push(m); continue; } }
      if (ch && !irmao) copia.set(ch, {m});
      if (m.anexo) {   // anexo entra no documento que o trouxe: sentença de outro processo, juntada como prova, não é sentença deste
        const o = rec.find(o => o.orig.some(x => x.documento && x.data === m.data)) || rec[0];
        if (o) { o.orig.push(m); o.anexos++; } else item(m, 'out', 3, m.titulo);
      } else if (RX.exp.test(m.t)) {   // intimações do mesmo dia são um fato só; o documento, a publicação e a certidão entram nela
        if (!ult || ult.data !== dia || !grau(ult, m)) { ult = item(m, 'praz', 0, ''); ult.orig = []; ult.n = []; ult.t0 = m; }
        for (let i = out.length - 1; i >= 0 && i > out.length - 8; i--) if (out[i] !== ult && out[i].solto && grau(out[i], m) && (seg(out[i].orig[0], m) <= 10 || out[i].data === dia && AVISO.test(lim(out[i].titulo)))) { ult.orig.push(...out[i].orig); ult.anexos += out[i].anexos; out.splice(i, 1); }
        ult.orig.push(m); ult.ult = m; ult.n.push([deQuem(m.titulo, cli, emp), quem(m.titulo)]);
      } else if (RX.pub.test(m.t) || RX.cert.test(m.t)) {
        const q = RX.cert.test(m.t) ? 'intimacao' : m.t.match(RX.pub)[2], saiu = /^publicad/.test(m.t) ? dia : '', perto = o => o && grau(o, m) && (new Date(dia) - new Date(o.data)) / 864e5 <= 15;
        if (/^(intimacao|notificacao)$/.test(q)) {
          if (perto(ult)) { ult.orig.push(m); ult.pub ||= saiu; } else if (perto(pub) && pub.q === q) pub.orig.push(m);
          else if (RX.cert.test(m.t)) item(m, 'rot', 0, 'andamento interno'); else { pub = item(m, 'praz', 2, 'Intimação publicada', 'não sei para quem: confira'); pub.q = q; }
        } else if (perto(pub) && pub.q === q) pub.orig.push(m);
        else { pub = item(m, q.startsWith('pauta') ? 'aud' : 'praz', 2, ...(PUB[q] || [m.titulo, ''])); pub.q = q; }
      } else if (RX.dec.test(m.t)) {
        const n = deQuem(m.titulo, cli, emp), ja = rec.find(o => o.prazo === n && o.data === dia), nome = quem(m.titulo);
        if (ja) { ja.orig.push(m); if (n === 'nao sei') { ja.nomes.add(nome); ja.det = lista([...ja.nomes]); } }
        else Object.assign(n === 'nosso' ? item(m, 'praz', 2, 'Acabou um prazo do nosso cliente', 'confira se foi cumprido') : n === 'outra' ? item(m, 'rot', 0, 'prazo da outra parte encerrado') : item(m, 'praz', 2, 'Acabou um prazo', nome), {prazo: n, nomes: new Set([nome])});
      } else {
        const r = (m.documento && !/^juntada a peticao/.test(m.t) ? DOC : M).find(r => r[0].test(m.t)), f = x => typeof x === 'function' ? x(m.titulo) || '' : x || '';
        if (m.documento && !r && ult && ult.ult && grau(ult, m) && (seg(ult.ult, m) <= 1 || ult.data === dia && AVISO.test(m.t))) { ult.orig.push(m); continue; }
        const o = r ? item(m, r[1], r[2], f(r[3]), f(r[4]), r[5]) : item(m, ((m.documento ? TITD : TIT).find(x => x[0].test(m.t)) || [0, 'out'])[1], m.documento ? 3 : 2, m.titulo);
        if (m.documento && !r) o.solto = true;   // pode ser o texto de uma petição ou intimação que o tribunal registra em seguida
        const junta = (a, titulo) => { a.orig.push(...o.orig); if (titulo) a.titulo = titulo; out.splice(out.indexOf(o), 1); };
        if (/^juntada a peticao/.test(m.t)) {   // o tribunal registra a petição segundos depois do documento
          const a = rec.find(a => a !== o && a.solto && seg(a.orig[0], m) <= 90);
          if (a) { const nome = a.titulo; junta(a, o.titulo); Object.assign(a, {k: o.k, peso: o.peso, solto: false, det: lim(nome) === lim(o.titulo) ? o.det : nome}); }
        } else if (o.forca !== undefined) {   // o texto da decisão e o resultado dela são um fato só
          const a = rec.find(a => a !== o && a.forca !== undefined && a.data === dia && seg(a.orig[0], m) <= 600 && !(a.forca >= 8 && o.forca >= 8));
          if (a) {
            const res = [...(a.res || [a]), o].map(({k, peso, titulo, det, forca}) => ({k, peso, titulo, det, forca})).sort((x, y) => y.forca - x.forca), g = res[0];
            const menores = res.filter(x => x !== g && [1, 2].includes(x.forca)).map(x => x.titulo + (x.det ? ' ' + x.det : ''));   // custas e justiça gratuita vão no detalhe
            const novo = {res, k: g.k, peso: Math.min(...res.map(x => x.peso)), titulo: g.titulo, forca: g.forca, det: [...new Set([g.det, ...menores])].filter(Boolean).join(' · ')};
            junta(a); Object.assign(a, novo);
          }
        } else { const a = rec.find(a => a !== o && a.data === dia && a.k === o.k && a.titulo === o.titulo && (a.det === o.det || o.peso === 0)); if (a) junta(a); }
      }
    }
    for (const o of out) if (o.n) {
      const q = o.n.map(x => x[0]), nomes = [...new Set(o.n.filter(x => x[0] === 'nao sei').map(x => x[1]).filter(Boolean))];
      if (q.includes('nosso')) { o.peso = 2; o.titulo = 'Intimação para o nosso cliente'; o.det = o.pub ? 'publicada em ' + br(o.pub) : 'pode abrir prazo'; }
      else if (q.includes('nao sei')) { o.peso = 2; o.titulo = 'Intimação'; o.det = lista(nomes); }
      else { o.k = 'rot'; o.titulo = 'intimação da outra parte'; }
    }
    for (const o of out) {
      if (/^(Ata da audiência|(Red|D)esignação de audiência)$/.test(o.titulo)) {   // o documento não diz o tipo; o movimento do mesmo dia diz
        const q = /^Ata/.test(o.titulo) ? ' realizada' : ' marcada', a = [...new Set(out.filter(a => a.k === 'aud' && a.data === o.data && grau(a, o.orig[0]) && a.titulo.endsWith(q)).map(a => a.titulo.slice(0, -q.length)))];
        if (a.length === 1 && !a[0].includes('(tipo não')) o.titulo = o.titulo.replace('audiência', a[0].replace('Audiência', 'audiência'));
      }
      const ms = o.orig.filter(m => !m.anexo), p = ms.find(m => m.parte && !m.pelo_tipo) || ms.find(m => m.parte);   // quem juntou a peça
      if (/^(pet|rec|per|out|sen|dec)$/.test(o.k) && ms.some(m => m.documento || /^juntada/.test(lim(m.titulo)))) o.parte = p && !/^(sen|dec)$/.test(o.k) ? p.parte : /^(pet|rec)$/.test(o.k) ? 'parte não informada' : '';
    }
    return out.sort((a, b) => a.data < b.data ? 1 : a.data > b.data ? -1 : b.orig[0].i - a.orig[0].i);
  }
  const primeiraAudiencia = movs => {
    const a = movs.filter(m => !m.documento && TIPO.test(m.titulo)).sort((a, b) => a.data < b.data ? -1 : 1).map(m => aud(m.titulo)).find(t => !/\(tipo não|concilia/.test(t));
    return a || '';
  };
  return {arrumar, br, deQuem, primeiraAudiencia};
})();

const mico = k => { const s = document.createElement('i'); s.className = 'mi'; s.setAttribute('aria-hidden', 'true'); s.innerHTML = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${MI[k] || ''}</svg>`; return s; };
const MES = ['Janeiro', 'Fevereiro', 'Março', 'Abril', 'Maio', 'Junho', 'Julho', 'Agosto', 'Setembro', 'Outubro', 'Novembro', 'Dezembro'], CABEM = 8;
const FILTRO = [['imp', 'O que importa', () => 1], ['dec', 'Decisões', o => /^(sen|dec|des|aco|calc|pag)$/.test(o.k)], ['aud', 'Audiências', o => o.k === 'aud'], ['per', 'Perícia', o => o.k === 'per'], ['pet', 'Petições', o => /^(pet|rec|ini)$/.test(o.k)], ['praz', 'Prazos', o => o.k === 'praz']];

/* visto = o que a pessoa escolheu neste processo; continua valendo quando o cartão é refeito */
function movimentacoes(movs, cli, emp, comparado, visto = {}) {
  const graus = new Set(movs.map(m => m.grau)).size > 1, its = Mov.arrumar(movs, cli, emp), vis = its.filter(o => o.peso), raiz = h('div', {class: 'mv', 'data-f': 'imp'}), rotina = its.filter(o => !o.peso).reduce((a, o) => a + o.orig.length, 0), novas = movs.filter(m => m.nova).length;
  const chips = FILTRO.map(([f, t, q]) => [f, t, vis.filter(q).length]).filter(x => x[2]).concat([['tudo', 'Tudo', movs.length]]);
  raiz.append(h('div', {class: 'mv-t'}, h('h3', {}, 'Movimentações'), h('span', {class: 'c'}, [movs.length === 1 ? '1 andamento no tribunal' : movs.length + ' andamentos no tribunal', rotina && rotina + ' de rotina em “Tudo”', comparado && (novas ? novas + (novas > 1 ? ' novos' : ' novo') : 'nada novo') + ' desde ' + quando(comparado)].filter(Boolean).join(' · '))),
    h('div', {class: 'mv-f', role: 'group', 'aria-label': 'Mostrar'}, chips.map(([f, t, n]) => h('button', {class: 'pl' + (f === 'imp' ? ' on' : ''), type: 'button', 'data-f': f}, t, h('b', {}, String(n))))));
  const orig = o => h('ul', {class: 'mv-o'}, o.orig.map(m => h('li', {}, h('span', {}, m.titulo), h('small', {}, [m.anexo && 'Anexo', Mov.br(m.data) + (m.data.length > 10 && !m.data.endsWith('T00:00:00') ? ' às ' + m.data.slice(11, 16) : ''), m.grau, m.id_unico && 'Id ' + m.id_unico, m.assinou && 'Assinado por ' + m.assinou, m.pelo_tipo && m.parte + ', pelo tipo da peça: o tribunal não informou quem juntou'].filter(Boolean).join(' · ')))));
  let mes = null, caixa, ant = null;
  for (let i = 0; i < its.length; i++) {
    const o = its[i], ch = o.data.slice(0, 7);
    if (ant) { const d = Math.round((new Date(ant) - new Date(o.data)) / 864e5); if (d >= 60) raiz.append(h('div', {class: 'mv-p'}, h('span', {}, `${Math.round(d / 30.4)} meses sem nenhum andamento`))); }
    if (ch !== mes) { mes = ch; caixa = h('section', {class: 'mv-m'}, h('h4', {}, h('b', {}, MES[+ch.slice(5) - 1]), ' ' + ch.slice(0, 4))); raiz.append(caixa); }
    if (o.peso) {
      const k = FILTRO.slice(1).filter(f => f[2](o)).map(f => f[0]).join(' '), doc = o.orig.find(m => m.documento);
      caixa.append(h('details', {class: 'it p' + o.peso, 'data-k': k || 'out'}, h('summary', {}, h('time', {datetime: o.data}, o.data.slice(8)), mico(o.k), h('span', {class: 'tx'}, h('b', {}, o.titulo), o.parte && h('i', {class: 'qm' + (/^(Reclamante|Autor)$/.test(o.parte) ? ' at' : /^parte/.test(o.parte) ? ' sem' : '')}, o.parte), o.det && h('span', {}, o.det), graus && o.orig[0].grau && h('span', {class: 'gr'}, o.orig[0].grau)),
        o.orig.some(m => m.nova) && h('em', {}, 'Nova'), (doc || o.anexos > 0) && h('span', {class: 'doc'}, o.anexos ? (o.anexos > 1 ? o.anexos + ' anexos' : '1 anexo') : 'documento'), h('span', {class: 'sv'}, mico('seta')))
        , orig(o)));
      ant = o.data;
    } else {   // rotina seguida, dentro do mês, vira uma linha
      const g = [o]; while (its[i + 1] && !its[i + 1].peso && its[i + 1].data.slice(0, 7) === ch) g.push(its[++i]);
      const n = g.reduce((a, x) => a + x.orig.length, 0), c = {}; g.forEach(x => c[x.titulo] = (c[x.titulo] || 0) + 1);
      const PL = {'intimação da outra parte': 'intimações da outra parte', 'prazo da outra parte encerrado': 'prazos da outra parte encerrados', 'andamento interno': 'andamentos internos'};
      caixa.append(h('details', {class: 'it p0'}, h('summary', {}, h('time', {}, ''), h('i', {class: 'mi'}), h('span', {class: 'tx'}, h('span', {}, `${n} de rotina: ` + Object.entries(c).map(([t, q]) => q > 1 ? `${q} ${PL[t]}` : t).join(', '))), h('span', {class: 'sv'}, mico('seta'))),
        h('div', {}, g.map(orig))));
      ant = g.at(-1).data;
    }
  }
  raiz.append(h('button', {class: 'pl mais', type: 'button'}, '')); raiz.visto = visto; if (visto.cheio) raiz.dataset.cheio = ''; if (visto.f) escolher(raiz, visto.f); else mostrar(raiz); return raiz;
}
/* filtro, "Tudo" e anteriores: mexem só no que aparece; nada é apagado da página */
function mostrar(r) {
  const f = r.dataset.f, tudo = f === 'tudo', cheio = 'cheio' in r.dataset; let n = 0, fora = 0;
  r.querySelectorAll('.it').forEach(x => {
    const rot = x.classList.contains('p0'), serve = tudo || !rot && (f === 'imp' || x.dataset.k.split(' ').includes(f)), cabe = f !== 'imp' || cheio || n < CABEM;
    x.hidden = !(serve && cabe); if (serve) cabe ? n++ : fora++;
  });
  r.querySelectorAll('.mv-m').forEach(m => m.hidden = ![...m.querySelectorAll('.it')].some(x => !x.hidden));
  let vivo = false; [...r.children].reverse().forEach(m => { if (m.matches('.mv-m') && !m.hidden) vivo = true; if (m.matches('.mv-p')) m.hidden = !(vivo && (f === 'imp' || tudo)); });
  const b = r.querySelector('.mais'); b.hidden = !fora; b.textContent = fora === 1 ? 'Mostrar mais 1, anterior' : `Mostrar os ${fora} anteriores`;
}
document.addEventListener('click', ev => {
  const b = ev.target.closest && ev.target.closest('.mv-f button,.mais'); if (!b) return;
  const r = b.closest('.mv');
  if (b.matches('.mais')) { r.dataset.cheio = ''; r.visto.cheio = true; mostrar(r); } else { r.visto.f = b.dataset.f; escolher(r, b.dataset.f); }
});
function escolher(r, f) {
  if (!r.querySelector(`.mv-f [data-f=${f}]`)) f = 'imp';
  r.dataset.f = f; r.querySelectorAll('.mv-f button').forEach(x => { x.classList.toggle('on', x.dataset.f === f); x.setAttribute('aria-pressed', String(x.dataset.f === f)); });
  r.querySelectorAll('.it').forEach(x => { x.open = f === 'tudo'; }); mostrar(r);
}

/* Os andamentos vêm à parte do estado, uma vez por resposta. */
const andamentos = new Map(), vistos = new Map();
function pedirAndamentos(p) {
  const k = p.id + '|' + (p.resposta && p.resposta.consultadoEm || '') + '|' + (p.leu || '');
  if (!andamentos.has(k)) andamentos.set(k, api('andamentos?id=' + encodeURIComponent(p.id)).catch(e => { andamentos.delete(k); throw e; }));
  return andamentos.get(k);
}
/* linha do tempo: quando o Claude não achou o tipo da primeira audiência, vale o que o tribunal escreveu */
function dizerTipo(cx, movs) {
  const b = cx.parentElement && [...cx.parentElement.querySelectorAll('.lt b')].find(b => b.textContent.endsWith('(tipo a confirmar)')), t = b && Mov.primeiraAudiencia(movs);
  if (t) b.textContent = t;
}
function blocoMov(p, n, cli, emp) {
  const cx = h('div', {class: 'mv-cx'}, h('p', {class: 'c pq'}, 'Abrindo os andamentos')), k = p.id + n;
  if (!vistos.has(k)) vistos.set(k, {});
  pedirAndamentos(p).then(d => { const x = d[n]; cx.replaceChildren(...(x && x.andamentos.length ? [movimentacoes(x.andamentos, cli, emp, x.comparado_com, vistos.get(k))] : [])); if (x) dizerTipo(cx, x.andamentos); },
    () => cx.replaceChildren(h('p', {class: 'c pq'}, 'Não consegui abrir a lista de andamentos deste pedido.')));
  return cx;
}
