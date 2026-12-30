# Comandos

Tudo o que foi usado para fazer e conferir o design do ONO. Os comandos são de PowerShell, no Windows, a partir da
pasta do repositório.

## 1. Pegar esta pasta

Quem já tem o repositório:

```powershell
git pull
```

Quem ainda não tem:

```powershell
git clone https://github.com/JGDiasAdv/ono.git
```

Depois, ler `design/PEDIDO.md`.

Mensagem para colar no projeto DEV do ONO:

```text
Atualize o repositório (git pull), leia design/PEDIDO.md e faça o que ele pede. Antes de construir, me pergunte o que está no item 3.
```

## 2. Abrir as prévias

Dois cliques no arquivo. Não precisa de servidor nem de internet.

| Prévia | Arquivo |
| --- | --- |
| A que vale | `design/proposta-com-oculos/Propostas.html` |
| A inicial | `design/proposta-inicial/Propostas.html` |
| A recusada | `design/uma-cara-por-aba-recusada/ONO.html` |

O que vem depois do `#` no endereço escolhe o que aparece. Junte os pedaços com `&`.

`Propostas.html`:

| Pedaço | O que faz |
| --- | --- |
| `r`, `a`, `b`, `c` | Abre em "As três", A · Autos, B · Leitora ou C · Linha. |
| `claro`, `escuro` | Escolhe a luz. |
| `gif` | Esconde a barra de baixo, para fotografar ou gravar. |
| `t8400` | Para a cena nesse instante, em milésimos de segundo. A cena inteira tem 12000. |

Exemplo: `Propostas.html#a&escuro&gif&t8400`

`ONO.html` (a recusada):

| Pedaço | O que faz |
| --- | --- |
| `pedidos`, `pauta`, `aovivo`, `tribunais`, `senhas`, `config` | Abre nessa aba. |
| `claro`, `escuro`, `gif`, `t6600` | Como acima. |
| `tour` | Passeia sozinho pelas seis abas, em laço de 36 segundos. |
| `lente34&de=pedidos` | Mostra a troca de aba parada em 34%, vindo de Pedidos. |

## 3. As ferramentas

Ficam em `design/ferramentas`. Precisam de:

- Node 22 ou mais novo. Não instalam pacote nenhum.
- Google Chrome em `C:\Program Files\Google\Chrome\Application\chrome.exe`. Em outro lugar, troque a linha `CHROME`
  no começo de `foto.js`, `gravar.js` e `gravar-gif.js`.
- Uma porta livre e uma pasta vazia para o Chrome usar de perfil. Use uma porta e uma pasta diferentes a cada vez.

Elas abrem um Chrome sem janela só para isso e fecham no fim.

### Tirar uma foto

```text
node design/ferramentas/foto.js <endereço> <saida.png> <largura> <altura> <escala> <porta> <pasta do perfil> [transparente] [espera em ms]
```

Se a página der erro, a linha de saída termina com `ERROS:` e o erro.

```powershell
node design/ferramentas/foto.js "file:///C:/ono/design/proposta-com-oculos/Propostas.html#a&gif&t8400" "A - Autos.png" 1366 768 1 48900 "$env:TEMP\perfil-ono-1" x 900
```

Extras, por variável de ambiente: `REDUZ=1` liga o "movimento reduzido"; `ANTES=arquivo.js` roda antes da página;
`DEPOIS=arquivo.js` roda depois de carregar (serve para clicar e conferir).

### Gravar um GIF

```text
node design/ferramentas/gravar.js <endereço> <saida.gif ou -> <t0> <t1> <passo em ms> <escala> <porta> <pasta do perfil> [tema ou padrao] [largura] [altura]
```

A ferramenta para o relógio da página e leva o tempo por fora, um passo de cada vez, então o GIF sai sempre igual.
Só funciona assim com movimento feito em JavaScript a partir de `performance.now()`, como o destas prévias.
No fim ela diz `erros na página: nenhum` ou mostra os erros.

Os GIFs desta pasta foram gravados assim (a cena se repete a cada 12 segundos; grava-se a segunda volta):

```powershell
node design/ferramentas/gravar.js "file:///C:/ono/design/proposta-com-oculos/Propostas.html#a&gif" "A - Autos.gif" 12000 23920 80 0.6 48920 "$env:TEMP\perfil-ono-2" padrao 1366 768
```

```powershell
node design/ferramentas/gravar.js "file:///C:/ono/design/uma-cara-por-aba-recusada/ONO.html#pedidos&gif&tour" "Passeio pelas abas.gif" 36000 71910 90 0.6 48850 "$env:TEMP\perfil-ono-3" padrao 1366 768
```

Extras: `FOTOS=<pasta>` guarda também um PNG de cada instante (`q-000000.png`); `CADA=<n>` guarda um a cada n;
`RECORTE=x,y,largura,altura` grava só um pedaço da tela; com `-` no lugar do GIF, só as fotos são guardadas.

### Ver muitas fotos numa folha só

```powershell
powershell -File design/ferramentas/folha.ps1 -Pasta "<pasta com q-000000.png>" -Saida "folha.png" -Colunas 4 -Reduz 0.5
```

### Comparar antes e depois, ponto a ponto

```powershell
powershell -File design/ferramentas/difere.ps1 -A "antes.png" -B "depois.png"
```

Responde `iguais, ponto a ponto` ou quantos pontos mudaram e em que parte da tela. Foi assim que se conferiu que, da
proposta inicial para a dos óculos, as telas B e C não mudaram nada e a tela A só mudou na faixa do topo.

### Fazer um zip

```powershell
powershell -File design/ferramentas/zipar.ps1 -Pasta "<pasta>" -Destino "<arquivo.zip>" -Raiz "<nome da pasta dentro do zip>"
```

O `.gitignore` deste repositório não deixa subir arquivo `.zip`.
