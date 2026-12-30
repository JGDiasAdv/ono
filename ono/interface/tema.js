'use strict';
/* Os mesmos cinco temas da Liz. Roda antes de desenhar, para a abertura já sair no tema escolhido. */
const TEMAS = [['claro', 'Claro'], ['escuro', 'Escuro'], ['', 'Ai Meu Deus'], ['editorial-claro', 'Acerola'], ['editorial-escuro', 'Goiaba'], ['jg-claro', 'Morango'], ['jg-escuro', 'Abacaxi']];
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
