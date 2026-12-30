# Pedido ao projeto DEV do ONO

**Levar a identidade nova do ONO para o programa.**
30/12/2026 · vem da sessão de design, a pedido do Ian: "MANDA O PROJETO DEV DO ONO FAZER".

Este arquivo é o pedido inteiro. A referência de desenho e de movimento é a pasta
[proposta-com-oculos](proposta-com-oculos). A sessão de design não mexeu em nada do programa.

## 1. O que o Ian pediu (palavras dele, na ordem)

Depois de ver três propostas de identidade (A · Autos, B · Leitora, C · Linha):

> eu quero as 3. O ONU, ele tem algumas abas, né? [...] Ele tem ali a parte de pauta, ao vivo, tribunal, senha e tal.
> Eu quero que ele mude a interface entre esses 3 propostas que você deu, de acordo com essas abas. Ele mude assim
> completamente. Eu quero que nessa de pedidos, aqui que você fez, essa frontal, eu gostei dessa pasta e tal, ele
> lendo os processos. E eu quero que você traga, em vez dessa pastinha que você colocou, eu quero que você traga
> aquela identidade visual do ONU mesmo com óculos, tá?

A sessão de design então redesenhou as seis abas por conta própria. Ele recusou:

> NÃO PO SÓ NA PRIMEIRA ABA
>
> AS OUTRAS MANTEM
>
> MANTENHA TUDO IGUAL APENAS O QUE ESTÁ NO CANTO DA PRIMEIRA PAGINA VOCÊ ALTERA COMO ESTAVA O RESTANTE IGUAL A
> PROPOSTA INICIAL

A pasta `proposta-com-oculos` é o resultado disso: a proposta inicial igual, e só o símbolo do canto da primeira
tela trocado pelos óculos.

## 2. O que está decidido

- As três caras ficam, e o programa muda de cara conforme a aba:
  - **A · Autos**: papel. Pasta de autos na mesa, folhas, marca-texto.
  - **B · Leitora**: máquina. Leitora de filme, um quadro por documento.
  - **C · Linha**: mapa. Cada pedido é uma linha de metrô.
- A aba **Pedidos** usa a cara A, do jeito que está na prévia: a pasta, as folhas chegando e sendo numeradas, o maço
  folheado, o marca-texto no trecho que responde, a resposta presa por cima.
- No canto de cima, à esquerda, da cara A, a marca é **os óculos do ONO**, no lugar da folhinha.
- B e C ficam como estão na prévia, cada uma com o símbolo dela.
- Fora isso, nada muda. Ele reclamou quando o desenho mudou além do que pediu: mexa só no pedido.

## 3. O que não está decidido (pergunte ao Ian antes de construir)

1. **Qual aba usa qual cara**, fora Pedidos. Ele citou "pauta, ao vivo, tribunal, senha". A sessão de design chegou a
   sugerir Ao vivo na Leitora e Tribunais na Linha, mas ele não confirmou.
2. **Como ficam as outras abas.** A prévia só desenha a tela de Pedidos, uma vez em cada cara. Pauta, Ao vivo,
   Tribunais, Senhas e Configurações não foram desenhadas em nenhuma das três. A tentativa de desenhar as seis foi a
   que ele recusou (pasta `uma-cara-por-aba-recusada`, só registro). O caminho mais seguro: pôr o conteúdo real de
   cada aba na cara escolhida para ela, mudando o mínimo, e mostrar imagem a ele antes de seguir.
3. **Os cinco temas** (Ai Meu Deus, Acerola, Goiaba, Morango, Abacaxi). A prévia traz cada cara só no claro e no
   escuro.
4. **Movimento na troca de aba.** Ele não pediu.

## 4. Onde está cada coisa

| Caminho | O que é |
| --- | --- |
| `proposta-com-oculos/Propostas.html` | A prévia viva. Embaixo: "As três", A, B, C, Claro, Escuro. |
| `proposta-com-oculos/A - Autos.gif` | A tela de Pedidos na cara A, com os óculos no canto (12 segundos, em laço). |
| `proposta-com-oculos/B - Leitora.gif`, `C - Linha.gif` | As outras duas caras em movimento. |
| `proposta-com-oculos/imagens/` | Fotos de cada cara, no claro e no escuro, e "O canto, antes e depois". |
| `proposta-com-oculos/estatico/` | Cores, medidas e movimentos: `a-autos`, `b-leitora` e `c-linha` (`.css` e `.js`). `comum.*` é o que as três dividem; `resumo.*` é o quadro "As três". |
| `proposta-com-oculos/fontes/` | Inter, Lora e JetBrains Mono, com as licenças (OFL, livres para embutir). |

As cores de cada cara estão no começo do `.css` dela, em variáveis, no claro e no escuro.
A cena de 12 segundos (localizar, baixar, ler, responder, pronto) está em `estatico/comum.js`, na função `cena`.

## 5. Cuidados

- **A prévia é referência, não código para colar.** Ela usa `innerHTML` e script dentro do HTML, que a página do ONO
  não aceita. No ONO a interface é gerada: o desenho entra por lá.
- **Os óculos da prévia são os do ONO.** O desenho foi copiado de `desenho/oculos.py` (função `linear`, ONO 1.17.0),
  sem mudar medida, no tamanho do topo do programa (70 por 28). Só as cores são da proposta: traço na cor da tinta,
  lente na cor da folha, estrela na cor do marca-texto. No programa, use o desenho que já existe, não o da prévia.
- **A estrela é a assinatura do Ian.** Ele pediu que ela nunca fique deslocada. Na prévia os olhos ficam parados, a
  estrela está sempre inteira e no centro da lente, e acende no lugar quando a resposta é achada. Se no programa o
  olhar passeia e leva a estrela junto, pergunte a ele antes de manter isso nesta cara.
- Todos os nomes, números de processo, datas e respostas da prévia são inventados. Os nomes das abas, a versão no
  topo ("v1.12.1") e os textos da tela também são de exemplo: valem os do programa.
- Nenhuma regra do ONO muda. Falha nunca vira "sem novidade"; tribunal em manutenção é espera, não erro; senha nunca
  aparece na tela.
- Não trazer de volta o que ele retirou: linhas e luz do fundo, faixa de contadores e barra lateral.
- Sem brilho e sem neon. Bonito é conta: raio = altura ÷ 2, medidas de cálculo. O avatar não pisca.
- Movimento fluido e progressivo, nunca rápido com corte seco.
- Mostre ao Ian uma imagem da tela de verdade antes de instalar qualquer mudança visual.

## 6. Pronto quando

- O Ian respondeu os pontos do item 3 que a sua parte precisar.
- Ele viu a imagem da aba Pedidos de verdade, na cara A, com os óculos no canto, e aprovou.
- Os testes do ONO passam, inclusive o de design, e a versão nova está montada.
- Você disse a ele o que foi provado em simulação e o que falta ver no programa de verdade.
