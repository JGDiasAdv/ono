'use strict';
/* Os mesmos cinco temas da Liz. Roda antes de desenhar, para a abertura já sair no tema escolhido. */
const TEMAS = [['', 'Ai Meu Deus'], ['editorial-claro', 'Acerola'], ['editorial-escuro', 'Goiaba'], ['jg-claro', 'Morango'], ['jg-escuro', 'Abacaxi']];
function aplicarTema(id, guardar) {
  if (id) document.documentElement.dataset.tema = id; else delete document.documentElement.dataset.tema;
  document.getElementById('icone').href = id ? `icone-${id}.svg` : 'icone.svg';   // a janela usa o ícone do tema
  if (guardar) try { localStorage.setItem('ono-tema-escolhido', id); } catch { /* sem armazenamento: volta ao padrão na próxima vez */ }
}
let temaGuardado = null;
try { temaGuardado = localStorage.getItem('ono-tema-escolhido'); } catch { /* idem */ }
aplicarTema(TEMAS.some(t => t[0] === temaGuardado) ? temaGuardado : '');
