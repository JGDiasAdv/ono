'use strict';
/* Os mesmos cinco temas da Liz. Roda antes de desenhar, para a abertura já sair no tema escolhido. */
const TEMAS = [['jg-escuro', 'Abacaxi'], ['', 'Ai Meu Deus'], ['editorial-claro', 'Acerola'], ['editorial-escuro', 'Goiaba'], ['jg-claro', 'Morango']];
function aplicarTema(id) {
  if (id) document.documentElement.dataset.tema = id; else delete document.documentElement.dataset.tema;
  try { localStorage.setItem('ono-tema', id); } catch { /* sem armazenamento: volta ao primeiro tema na próxima vez */ }
}
let temaGuardado = null;
try { temaGuardado = localStorage.getItem('ono-tema'); } catch { /* idem */ }
aplicarTema(TEMAS.some(t => t[0] === temaGuardado) ? temaGuardado : TEMAS[0][0]);
