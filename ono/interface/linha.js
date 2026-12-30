/* Linha do tempo do processo trabalhista. Situações, textos, caminho e mensagens ao cliente: protótipo do escritório, de 22/12/2026.
   x = {n: cliente, p: número, e: empresa, aud, per, pm, rj, susp, c: conferido em, h: [[data, situação, marcada]]}
   Quem usa: ono.js, por Linha.vista(x), Linha.mensagem(x, todos, pergunta) e Linha.avisos(x). */
const Linha = (() => {
const S={
prot:["prot","Aguardando a empresa ser notificada","Justiça do Trabalho","Sua ação foi protocolada e já tem número. A Justiça vai notificar a empresa para se defender.","Marcação da audiência ou prazo para a defesa"],
emenda:["prot","Juiz pediu complemento da petição","Escritório","O juiz pediu um complemento na petição inicial. O escritório está cuidando dessa resposta.","Análise do complemento pelo juiz"],
audm:["aud","Audiência marcada","Cliente e escritório","A audiência do seu processo está marcada. O escritório confirma com você a data, o horário e a forma de participação.","Realização da audiência"],
conc:["aud","Audiência de conciliação marcada","Cliente e escritório","Foi marcada uma audiência para tentativa de acordo. Ninguém é obrigado a aceitar proposta.","Tentativa de acordo"],
audp:["aud","Prazo para responder à defesa e aos documentos","Escritório","A empresa apresentou a defesa e os documentos. O juiz deu prazo para o escritório analisar tudo e responder.","Perícia, se for o caso, ou nova audiência"],
perm:["per","Perícia marcada","Cliente e perito","A perícia do seu processo está marcada. O escritório confirma com você a data, o local e o que levar.","Entrega do laudo pelo perito"],
laudoa:["per","Aguardando o laudo do perito","Perito","A perícia foi feita e o perito está preparando o laudo, que é o relatório técnico usado pelo juiz.","Entrega do laudo e manifestação das partes"],
laudo:["per","Laudo entregue, em análise","Escritório","O laudo da perícia foi entregue. O escritório está analisando o documento para se manifestar no processo.","{POSLAUDO}"],
escl:["per","Esclarecimentos pedidos ao perito","Perito","Foi pedido ao perito que explique ou complete pontos do laudo. O processo aguarda essa resposta.","{POSLAUDO}"],
instm:["ins","Audiência de instrução marcada","Cliente, testemunhas e escritório","A audiência em que as partes e as testemunhas são ouvidas está marcada. O escritório vai preparar você antes dela.","Realização da audiência"],
concl:["sen","Aguardando a sentença","Juiz","As provas foram encerradas e o processo está com o juiz para a sentença.","Publicação da sentença"],
sdat:["sen","Sentença com data marcada","Juiz","O juiz marcou o dia em que vai dar a sentença. Ela pode sair até as 23h59 desse dia. Por isso, o escritório verifica o processo no dia útil seguinte e avisa você.","Publicação da sentença na data marcada"],
sent:["sen","Sentença publicada","Escritório e empresa","A sentença saiu. O escritório está analisando a decisão e vai explicar o resultado a você. Ainda pode haver recurso.","Recurso ou fim do prazo para recorrer"],
ed:["sen","Pedido de esclarecimento da sentença","Juiz","Foi pedido ao juiz que esclareça ou complete pontos da sentença. O processo aguarda essa resposta.","Decisão do juiz sobre o pedido"],
rotrt:["trt","Recurso aguardando julgamento no TRT","Tribunal (TRT)","Houve recurso contra a sentença. O processo será julgado por desembargadores no {TRT}.","Inclusão na pauta de julgamento"],
pauta:["trt","Julgamento marcado no TRT","Tribunal (TRT)","O julgamento do recurso já está marcado no {TRT}.","Publicação da decisão do Tribunal"],
acord:["trt","Decisão do TRT publicada","Escritório e empresa","O recurso foi julgado no {TRT}. O escritório está analisando a decisão. Ainda pode haver recurso.","Novo recurso ou retorno à Vara de origem"],
rr:["tst","Recurso de revista em análise","Tribunal","Foi apresentado recurso para o Tribunal Superior do Trabalho, em Brasília. Primeiro é analisado se ele pode ser aceito.","Decisão sobre a aceitação do recurso"],
tst:["tst","Aguardando decisão no TST","Tribunal Superior do Trabalho","O processo está no Tribunal Superior do Trabalho, em Brasília, aguardando decisão.","Decisão do TST"],
trans:["calc","De volta à Vara para os cálculos","Justiça do Trabalho","Não cabe mais recurso contra a decisão e o processo voltou para a Vara de origem. Agora será calculado o valor dos pedidos reconhecidos.","Início dos cálculos"],
calc:["calc","Cálculos em elaboração ou discussão","Partes e contador","Os valores dos pedidos reconhecidos estão sendo calculados. As partes podem discordar da conta antes de o juiz decidir.","Decisão do juiz sobre os cálculos"],
homol:["calc","Cálculos aprovados pelo juiz","Justiça do Trabalho e empresa","O juiz aprovou os cálculos. A empresa ainda pode discutir os valores.","{POSCALC}"],
exec:["cob","Cobrança em andamento","Empresa e Justiça do Trabalho","O processo está na fase de cobrança. A empresa foi chamada a pagar ou estão sendo buscados bens e valores dela.","Pagamento, bloqueio ou discussão da dívida"],
emb:["cob","Empresa discute a cobrança","Juiz ou Tribunal","A empresa contestou a cobrança. É preciso aguardar a decisão da Justiça sobre essa discussão.","Decisão sobre a contestação"],
rpv:["cob","Aguardando RPV ou precatório","Órgão público","O pagamento é devido por órgão público e segue a fila de RPV ou de precatório.","Depósito pelo órgão público"],
acordo:["cob","Acordo homologado, pagamento em curso","Empresa","O acordo foi aprovado pelo juiz. O escritório acompanha o pagamento nas datas combinadas.","Pagamento das parcelas do acordo"],
arqp:["cob","Arquivado provisoriamente","Escritório","O processo está parado porque ainda não foram encontrados bens ou valores da empresa. Ele não terminou: a cobrança pode voltar a andar.","Indicação de novos bens ou meios de cobrança"],
alv:["cob","Valor depositado, aguardando liberação","Justiça do Trabalho","Há valor depositado no processo. Falta a Justiça liberar o pagamento por alvará.","Expedição do alvará"],
cert:["cheq","Certidão de crédito em emissão","Vara do Trabalho","{CHEQUE}","Emissão da certidão pela Vara"],
certok:["cheq","Certidão de crédito emitida","Escritório","A certidão já foi emitida pela Vara. {CHEQUE}","Apresentação da certidão na recuperação judicial"],
hab:["rj","Crédito apresentado na recuperação judicial","Administrador judicial e juiz da recuperação","A certidão já foi apresentada no processo de recuperação judicial da empresa{ONDE}. Lá o valor é conferido e incluído na lista de credores.","Inclusão do crédito na lista de credores"],
rjpag:["rj","Crédito aceito, aguardando pagamento","Empresa em recuperação judicial","O seu crédito já está na lista de credores da recuperação judicial{ONDE}. O pagamento segue as regras do plano aprovado lá.","Pagamento conforme o plano de recuperação"],
fim:["fim","Processo encerrado","Ninguém","O processo foi encerrado e arquivado. Se tiver dúvida sobre o resultado ou os valores, fale com o escritório.","Nenhum"],
arq:["fim","Arquivado sem julgamento do pedido","Escritório","O processo foi arquivado sem que o juiz decidisse sobre os pedidos. O escritório vai explicar o motivo e o que pode ser feito.","Orientação do escritório"]};
// de quem depende o próximo passo (evita dizer que a sentença depende das partes)
const DEP={concl:"A movimentação depende apenas do juiz.",ed:"A movimentação depende apenas do juiz.",laudoa:"A movimentação depende do perito.",escl:"A movimentação depende do perito.",rotrt:"A movimentação depende do Tribunal.",rr:"A movimentação depende do Tribunal.",tst:"A movimentação depende do TST.",emb:"A movimentação depende da decisão da Justiça.",alv:"A movimentação depende da Vara.",cert:"A movimentação depende da Vara.",hab:"A movimentação depende do juízo da recuperação judicial.",rjpag:"A data segue o plano de recuperação judicial.",rpv:"A movimentação depende do órgão público.",prot:"A movimentação depende da Vara.",calc:"A movimentação depende da conclusão dos cálculos e da decisão do juiz.",trans:"A movimentação depende da Vara.",homol:"A movimentação depende da Vara e das medidas que a empresa ainda pode apresentar.",exec:"A movimentação depende do pagamento pela empresa ou de a Justiça encontrar bens e valores."};
const NOME={prot:"Protocolo",aud:"Audiência",per:"Perícia",ins:"Audiência de instrução",sen:"Sentença",trt:"Recurso no TRT",tst:"Recurso no TST",calc:"Cálculos",cob:"Cobrança e pagamento",cheq:"“Cheque” (certidão)",rj:"Recuperação judicial",fim:"Encerrado"};
const ORD=Object.keys(NOME);
const TRT=[,"Rio de Janeiro","São Paulo (Grande São Paulo e Baixada Santista)","Minas Gerais","Rio Grande do Sul","Bahia","Pernambuco","Ceará","Pará e Amapá","Paraná","Distrito Federal e Tocantins","Amazonas e Roraima","Santa Catarina","Paraíba","Rondônia e Acre","São Paulo (Campinas e interior)","Maranhão","Espírito Santo","Goiás","Alagoas","Sergipe","Rio Grande do Norte","Piauí","Mato Grosso","Mato Grosso do Sul"];
const PER={med:["médica","verifica a doença ou o acidente e se há ligação com o trabalho"],erg:["ergonômica","analisa o posto de trabalho, as posturas e os esforços"],ins:["de insalubridade","verifica o contato com agentes que fazem mal à saúde, como ruído, calor ou produtos químicos"],pic:["de periculosidade","verifica a exposição a risco grave, como energia elétrica ou inflamáveis"]};
const norm=s=>s.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g,"").replace(/º/g,"o").replace(/\s+/g," ");
const z=n=>String(n).padStart(2,"0"),iso=d=>d.getFullYear()+"-"+z(d.getMonth()+1)+"-"+z(d.getDate());
const D=s=>new Date(s+"T12:00"),br=s=>s.split("-").reverse().join("/"),mes=s=>s.slice(5,7)+"/"+s.slice(0,4),hoje=()=>iso(new Date()),agora=()=>hoje()+"T"+z(new Date().getHours())+":"+z(new Date().getMinutes());
const quandoS=(c,s)=>s==="sdat"||c.length<11?br(c.slice(0,10)):quando(c);
const quando=c=>c.length<11?br(c):br(c.slice(0,10))+" às "+(+c.slice(11,13))+"h"+c.slice(14,16).replace("00","");
const dias=(a,b)=>Math.max(0,Math.round((D(b)-D(a))/864e5));
const dur=(a,b)=>{const d=dias(a,b);if(d<1)return"menos de 1 dia";if(d<60)return d+(d===1?" dia":" dias");const m=Math.round(d/30.44);if(m<24)return m+" meses";const y=Math.floor(m/12),r=m%12;return y+" anos"+(r?" e "+r+(r===1?" mês":" meses"):"")};
const util=(d,n,so)=>{const x=D(d);while(n>0){x.setDate(x.getDate()+1);const m=iso(x).slice(5);if(x.getDay()%6&&(so||!(m>="12-20"||m<="01-20")))n--}return iso(x)};
const junta=a=>a.length<2?a.join(""):a.slice(0,-1).join(", ")+" e "+a.at(-1);
let P=[],perg="fase";
const seus=x=>P.length?P:[x];
const etiq=x=>{const s=x.h.at(-1)[1];return S[s][0]==="fim"?"Arquivado":s==="arqp"||x.susp?"Parado":""};
const petro=x=>/petropolis/.test(norm(x.e)),regiao=x=>+(x.p.match(/\.5\.(\d\d)\./)||[])[1]||0;
const fase=s=>S[s][0];
const visitas=h=>{const v=[];for(const[d,s]of h){const f=fase(s),u=v.at(-1);if(u&&u.f===f)continue;if(u)u.b=d;v.push({f,a:d})}return v};
const cheque=x=>`${petro(x)?"A Cervejaria Petrópolis":"A empresa"} está em recuperação judicial. Por isso, a Vara emite um documento que funciona como um “cheque”: ele comprova quanto a empresa deve a você. O nome técnico é certidão de habilitação de crédito. Ele não é descontado no banco nem pago na hora: é apresentado no processo de recuperação judicial${onde(x)}, e o pagamento segue as regras de lá.`;
const onde=x=>petro(x)?", no Rio de Janeiro":"";
const trtx=x=>{const r=regiao(x);return TRT[r]?`Tribunal Regional do Trabalho da ${r}ª Região (${TRT[r]})`:"Tribunal Regional do Trabalho do estado onde corre a ação"};
const poscalc=x=>x.rj==="nao"?"Cobrança da empresa e pagamento":x.rj==="parte"?"Cobrança da parte fora da recuperação e emissão da certidão da outra parte":"Emissão da certidão de habilitação de crédito, o “cheque”";
const venceu=x=>{const[,s,c]=x.h.at(-1);return s==="sdat"&&c&&c.slice(0,10)<hoje()?c.slice(0,10):""};
const txt=(t,x)=>venceu(x)&&t===S.sdat[3]?`A sentença estava marcada para ${br(venceu(x))}. O escritório está verificando se ela saiu. Se não tiver saído, pedimos ao juiz a publicação e a intimação das partes.`:t.replace("{TRT}",trtx(x)).replace("{CHEQUE}",cheque(x)).replace("{ONDE}",onde(x)).replace("{POSCALC}",poscalc(x)).replace("{POSLAUDO}",{antes:"Audiência, em que as testemunhas podem ajudar a esclarecer pontos do laudo",depois:"Encerramento das provas e sentença, salvo se o juiz marcar nova audiência",indef:"Audiência ou encerramento das provas, conforme decidir o juiz"}[x.pm]);
// caminho do processo: [fase, nome, detalhe, é possibilidade?]
function caminho(x){const tem=new Set(x.h.map(e=>fase(e[1]))),r=regiao(x),o=[],a=(f,n,t,q)=>o.push([f,n,t,q]);
a("prot",NOME.prot,"");
a("aud",{indef:"Audiência (tipo a confirmar)",una:"Audiência una",frac:"Audiência inicial",conv:"Audiência una"}[x.aud],{indef:"pode ser única ou a primeira de duas",una:"tudo em um só dia",frac:"a primeira de duas",conv:"foi dividida pelo juiz"}[x.aud]);
if(!x.per||x.per.length||tem.has("per"))a("per",x.per?.length===1?"Perícia "+PER[x.per[0]][0]:"Perícia",x.per?.length>1?junta(x.per.map(i=>PER[i][0])):x.per?"":"nem todo processo tem",!x.per);
if(x.aud!=="una"||tem.has("ins"))a("ins",NOME.ins,x.aud==="indef"?"depende do juiz":x.aud==="conv"?"a segunda, depois da divisão":"",x.aud==="indef");
a("sen",NOME.sen,"");
a("trt",NOME.trt,TRT[r]?`TRT-${r}, ${TRT[r].replace(/ \(.*/,"")}`:"do estado da ação",true);
a("tst",NOME.tst,"Brasília",true);
a("calc",NOME.calc,"se algum pedido for reconhecido",true);
if(x.rj==="nao"||x.rj==="parte"||tem.has("cob"))a("cob",NOME.cob,x.rj==="parte"?"parte fora da recuperação":"",true);
if(x.rj!=="nao"||tem.has("cheq"))a("cheq",NOME.cheq,"habilitação de crédito",true);
if(x.rj!=="nao"||tem.has("rj"))a("rj",NOME.rj,petro(x)?"Rio de Janeiro":"",true);
a("fim",NOME.fim,"");
const j=o.findIndex(c=>c[0]==="per");if(j>-1){const[pe]=o.splice(j,1),pos=f=>o.findIndex(c=>c[0]===f),alvo=pos("ins")>-1?"ins":"aud";
if(x.per)pe[2]=[pe[2],{antes:"antes da audiência",depois:"depois da audiência",indef:"antes ou depois da audiência"}[x.pm]].filter(Boolean).join(", ");
o.splice(x.pm==="depois"?pos(alvo)+1:x.pm==="antes"?pos(alvo):pos("aud")+1,0,pe)}
return o}
// a audiência com testemunhas já ficou para trás? a perícia já ficou para trás?
const atras=(x,f)=>{const C=caminho(x),p=C.findIndex(c=>c[0]===fase(x.h.at(-1)[1])),q=C.findIndex(c=>c[0]===f);return q>-1&&q<p};
const idx=x=>ORD.indexOf(fase(x.h.at(-1)[1]));
function resposta(x){const[d,s,comp]=x.h.at(-1),q=S[s],h=hoje(),i=idx(x),fut=comp&&comp.slice(0,10)>=h,par=[];
const L=seus(x),oi0=`Olá, ${x.n.split(" ")[0]}! `,oi=oi0+(L.length>1?`Sobre o processo contra ${x.e} (${x.p}): `:"");
const md=h.slice(5),rec=md>="12-20"||md<="01-20",avrec="Entre 20/12 e 20/01 os prazos ficam suspensos e não há audiências, então é normal não haver novidade nesse período.";
const dep=s=>DEP[s]?" "+DEP[s]:"";
if(perg==="print")return oi0+"Recebi, obrigado por enviar. Essa movimentação pode trazer data de audiência, de perícia ou algum prazo. Por isso, o escritório vai ler o documento completo no processo antes de responder a você.\n\nAssim que a leitura for feita, explico por aqui o que significa e se você precisa fazer alguma coisa.";
if(perg==="fase"&&L.length>1){
par.push(oi0+`Você tem ${L.length} processos com o escritório. Veja como está cada um:`);
L.forEach((y,j)=>{const[d,s,c]=y.h.at(-1),f=c&&c.slice(0,10)>=h;par.push(`*Processo ${j+1}: ${etiq(y)==="Arquivado"?"arquivado":S[s][1].toLowerCase().replace(/trt|tst|rpv/g,m=>m.toUpperCase())}*\nContra ${y.e}, nº ${y.p}\n${etiq(y)==="Arquivado"?`Encerrado em ${br(d)}.`:f?`Data marcada: ${quandoS(c,s)}.`:venceu(y)?`Estava marcada para ${br(venceu(y))}. O escritório está verificando se saiu.`:"Desde "+br(d)+"."+dep(s)}\nConferido em ${quando(y.c)}.`)});
if(rec)par.push(avrec)}
else if(perg==="fase"){
par.push(oi0+`Sobre o seu processo ${x.p}:`,`*Situação atual:* ${q[1]} (desde ${br(d)}).${fut?`\n*Data marcada:* ${quandoS(comp,s)}.`:""}\n${txt(q[3],x)}`);
if(s!=="fim"&&s!=="arq"){const p=txt(q[4],x);par.push(`*Próximo passo:* ${p[0].toLowerCase()+p.slice(1)}.${fut?"":dep(s)}`)}
if(rec&&i<8)par.push(avrec)}
if(perg==="prazo"){
if(i===11)par.push(oi+"O processo está encerrado, então não há decisão pendente.");
else if(venceu(x))par.push(oi+txt(S.sdat[3],x));
else if(s==="sdat"&&comp)par.push(oi+`O juiz marcou a sentença para ${br(comp.slice(0,10))}, e ela pode sair até as 23h59 desse dia. O escritório verifica o processo no dia útil seguinte. Se a sentença não tiver saído, pedimos ao juiz que ela seja publicada e que as partes sejam intimadas.`);
else if(i<=4&&s!=="sent")par.push(oi+(i<4?"Ainda não estamos na fase da sentença. Quando chegar, ":"")+(i<4?"a decisão dependerá":"A decisão depende")+" apenas do juiz. A lei prevê 30 dias para a sentença, mas na prática pode levar mais tempo, porque o juiz também faz audiências e analisa muitos outros processos.","Por isso não há como prometer uma data. Assim que a sentença sair, o escritório avisa você.");
else if(i===5||i===6)par.push(oi+"O julgamento do recurso depende apenas do Tribunal, que organiza a pauta. Não há como prometer uma data. Quando o julgamento for marcado, o escritório avisa você.");
else par.push(oi+`Nesta etapa não há uma data certa.${dep(s)} O escritório acompanha e avisa você quando houver novidade.`)}
if(perg==="aud"){
if(i===2&&x.pm==="depois")par.push(oi+"No seu processo, a perícia ficou para depois da audiência. Depois do laudo, o juiz pode encerrar as provas ou marcar nova audiência, se algum ponto precisar ser esclarecido. Quem decide é o juiz.");
else if(i>3)par.push(oi+"Na fase em que o seu processo está, normalmente não há novas audiências. Se o juiz ou o Tribunal marcar alguma, o escritório avisa você.");
else{par.push(oi+"A quantidade de audiências depende do juiz que conduz o processo e do que a empresa apresentar na defesa.",
{indef:"Há juízes que resolvem tudo em uma única audiência, chamada de audiência una. Outros dividem em duas: a inicial e, depois, a de instrução, em que são ouvidas as partes e as testemunhas.\n\nMesmo quando começa como una, o juiz pode marcar outra. Isso acontece, por exemplo, quando ele dá prazo para analisarmos a defesa e os documentos da empresa.",
una:"No seu processo, a audiência é una, ou seja, a previsão é resolver tudo em um só dia. Ainda assim, o juiz pode marcar outra, por exemplo para dar prazo de analisarmos a defesa e os documentos da empresa.",
frac:"No seu processo, a previsão é de duas audiências: a inicial e, depois, a de instrução, em que são ouvidas as partes e as testemunhas.",
conv:"No seu processo, a audiência seria única. Como a empresa apresentou defesa e documentos que precisavam ser analisados, o juiz deu prazo para respondermos e dividiu a audiência em duas."}[x.aud]);
if(fut&&/^(audm|conc|instm)$/.test(s))par.push(`A próxima audiência está marcada para ${quando(comp)}.`);
par.push("Também pode ser marcada uma audiência só para tentativa de acordo.")}}
if(perg==="per"){
if(!x.per)par.push(oi+"Nem todo processo tem perícia. Ela só acontece quando o juiz precisa de uma avaliação técnica, como em casos de doença ou acidente de trabalho, insalubridade ou periculosidade.","No seu processo isso ainda não foi definido. Havendo perícia, o juiz decide se ela será feita antes ou depois da audiência. Se for marcada, o escritório avisa você.");
else if(!x.per.length)par.push(oi+"Pelos pedidos do seu processo, não há previsão de perícia. Se o juiz decidir de outra forma, o escritório avisa você.");
else{par.push(oi+`O seu processo ${atras(x,"per")||i===2?"envolve":"tem previsão de"} perícia ${junta(x.per.map(t=>PER[t][0]))}.`,x.per.map(t=>`• Perícia ${PER[t][0]}: ${PER[t][1]}.`).join("\n"));
if(!atras(x,"per"))par.push({indef:"A perícia pode ser feita antes ou depois da audiência em que as testemunhas são ouvidas. Quem decide é o juiz. As partes podem pedir que ela seja feita antes, porque as testemunhas podem ajudar a esclarecer algum ponto do laudo.",antes:"No seu processo, a perícia vem antes da audiência em que as testemunhas são ouvidas. Assim, se algum ponto do laudo ficar contraditório, elas podem ajudar a esclarecer.",depois:"No seu processo, a perícia fica depois da audiência, por decisão do juiz. Com o laudo pronto, as partes ainda podem se manifestar e pedir esclarecimentos ao perito."}[x.pm]);
if(i===2)par.push(`*Situação atual:* ${q[1].toLowerCase()}${fut?", em "+quando(comp):""}.`);else if(!atras(x,"per"))par.push("Quando a data for marcada, o escritório avisa você e explica o que levar.")}}
if(perg==="rec"){
if(s==="acordo")par.push(oi+"O seu processo terminou em acordo aprovado pelo juiz. Por isso, em regra, não há mais recurso das partes.");
else if(i>6)par.push(oi+"O seu processo já passou da fase de recursos contra a sentença. Agora as discussões possíveis são sobre os valores e a cobrança.");
else par.push(oi+(i<5?"Depois da sentença, qualquer das partes pode recorrer. ":"")+`O recurso contra a sentença é julgado no ${trtx(x)}. Depois dele, em alguns casos, ainda cabe recurso ao Tribunal Superior do Trabalho, em Brasília.`,
`Ao final dos recursos, se algum pedido for reconhecido, o processo volta para a Vara de origem. Lá o valor é calculado${x.rj==="nao"?" e cobrado da empresa, para seguir para o pagamento e o encerramento.":x.rj!=="sim"?". Como a empresa está em recuperação judicial, o valor do trabalho feito antes do pedido de recuperação é recebido lá. O valor do trabalho feito depois é cobrado na própria Justiça do Trabalho.":" e segue para a recuperação judicial da empresa."}`,"Se nenhum pedido for reconhecido, o processo é encerrado.")}
if(perg==="val"){
if(s==="acordo")par.push(oi+"O seu processo terminou em acordo. O pagamento segue as datas combinadas, e o escritório acompanha cada parcela.");
else if(i===11)par.push(oi+"O seu processo está encerrado. O escritório pode explicar a você o resultado e os valores.");
else{par.push(oi+(i<7?"Ainda não há como falar em valor ou data. Primeiro é preciso haver uma decisão definitiva reconhecendo algum pedido. Depois vêm os cálculos, na Vara de origem.":`*Situação atual:* ${q[1].toLowerCase()}.`));
if(x.rj==="nao")par.push(i<9&&i>6?txt(q[3],x):"Com os cálculos aprovados, a empresa é cobrada e o pagamento é feito dentro do processo.");
else{if(x.rj==="conferir")par.push("O escritório ainda vai confirmar quanto do seu crédito entra na recuperação judicial da empresa. Para a parte que entrar, funciona assim:");if(x.rj==="parte")par.push("Uma parte do valor é cobrada na própria Justiça do Trabalho. A outra segue o caminho abaixo.");par.push(i===10?txt(q[3],x):cheque(x))}
par.push("Por isso não há como garantir data de pagamento.")}}
if(!(perg==="fase"&&L.length>1))par.push(`Informação conferida no processo em ${quando(x.c)}.`);
par.push("Consegui esclarecer a sua dúvida? Se você viu alguma movimentação no processo e quer entender o que é, mande o print por aqui.");return par.join("\n\n")}
function avisos(x){const a=[],h=hoje(),[,s,comp]=x.h.at(-1),n=dias(x.c.slice(0,10),h),L=seus(x);
if(L.length>1)a.push(`Este cliente tem ${L.length} processos. Confirme CPF ou telefone antes de responder: há nomes repetidos no cadastro.`);
if(perg==="print")a.push("Abra o documento inteiro no PJe, mesmo que pareça só despacho. Procure data de audiência, de perícia e prazo. Não responda que é “apenas técnica” sem ler. Havendo data ou prazo, passe para a equipe e lance na agenda.");
if(perg==="fase"&&L.length>1){const v=L.filter(y=>y!==x&&!etiq(y)&&dias(y.c.slice(0,10),h)>7);if(v.length)a.push(`Outros processos deste cliente sem conferência há mais de 7 dias: ${v.map(y=>y.p).join(", ")}.`)}
if(n>7&&fase(s)!=="fim")a.push(`Última conferência há ${n} dias (${quando(x.c)}). Confira no PJe antes de responder ao cliente.`);
if(s==="sdat"&&comp){const dt=comp.slice(0,10),v=util(dt,1,true);
a.push(dt<h?`A sentença estava marcada para ${br(dt)}. Verifique agora. Se saiu, o prazo pode já estar correndo desde esse dia. Se não saiu, peticione informando a falta e pedindo a intimação da sentença.`:`Lembrete na agenda: verificar a sentença em ${br(v)}, dia útil seguinte à data marcada.`);
a.push(`Pela Súmula 197 e pelo Tema 217 do TST, o prazo de recurso pode correr dessa data, sem nova intimação. Se a sentença sair no dia: embargos de declaração até ${br(util(dt,5))} e recurso ordinário até ${br(util(dt,8))}. Conta sem descontar feriados, para conferir.`)}
else if(comp&&comp.slice(0,10)>=h)a.push(`Confirme se está na agenda: ${S[s][1].toLowerCase().replace(/trt|tst/g,m=>m.toUpperCase())} para ${quando(comp)}.`);
else if(comp)a.push(`A data marcada (${quando(comp)}) já passou. Registre o que aconteceu antes de responder.`);
if(x.per?.length&&x.pm!=="depois"&&!atras(x,"per")&&fase(s)!=="per"&&ORD.indexOf(fase(s))<4)a.push("Perícia ainda não feita: avalie pedir que ela ocorra antes da instrução, para usar as testemunhas sobre os pontos do laudo (CPC, art. 477, prevê o laudo 20 dias antes da audiência).");
if(x.pm==="depois"&&/^(laudo|escl)$/.test(s))a.push("Perícia feita depois da audiência: compare o laudo com os depoimentos. Havendo contradição, peça esclarecimentos ao perito e, se preciso, a reabertura da instrução, antes do encerramento das provas.");
if(s==="arqp")a.push("Arquivamento provisório não é fim do processo. Confira o prazo de 2 anos da prescrição intercorrente (CLT, art. 11-A) antes de marcar como arquivado.");
if(x.rj==="conferir")a.push(petro(x)?"Petrópolis: confira as datas do contrato antes de falar em “cheque”. A recuperação foi pedida em 27/03/2023, e só entra nela o crédito de trabalho prestado antes do pedido (Tema 1051 do STJ). O trabalho posterior é cobrado na própria Justiça do Trabalho.":"Recuperação judicial: confira se o trabalho foi prestado antes do pedido (Tema 1051 do STJ).");
if(petro(x)&&x.rj==="nao")a.push("A empresa é a Petrópolis, mas a recuperação judicial está marcada como “não se aplica”. Confira.");return a}

const CURTO={per:"Perícia",cheq:"“Cheque”"},DOR=["trt","tst"];
function vista(x){const r=ver(x),i=r.pontos.findIndex(o=>o.tipo==="falta");if(i>0)r.pontos[i].tipo="falta prox";return r}
function ver(x){const v=visitas(x.h),u=v.at(-1),[d,s,comp]=x.h.at(-1),q=S[s],C=caminho(x),pos=C.findIndex(c=>c[0]===u.f),fim=q[0]==="fim";
return{selo:etiq(x)||"Em andamento",situacao:q[1],texto:txt(q[3],x),quem:q[2],proximo:txt(q[4],x),marcada:comp?quandoS(comp,s):"",
ha:fim?"":"Nesta situação há "+dur(d,hoje()),dep:comp&&comp.slice(0,10)>=hoje()?"":DEP[s]||"",
pontos:C.map(([f,n,det,tal],i)=>{const w=v.findLast(y=>y.f===f);return{nome:/^(aud|ins)$/.test(f)?n:CURTO[f]||NOME[f],dica:[n,det].filter(Boolean).join(": "),
tipo:i===pos?"atual":i<pos?(w?"feita":"pulada"):w?"voltou":["per","ins","trt","tst"].includes(f)&&tal?"talvez":"falta",
data:i===pos?(fim?br(u.a):"desde "+br(u.a)):w?br(w.a):DOR.includes(f)&&i>pos?"se houver":""}})}}
function mensagem(x,todos,pergunta){P=todos||[];perg=pergunta||"fase";const t=resposta(x);P=[];return t}
const alertas=x=>{P=[];perg="fase";const s=x.h.at(-1)[1],a=avisos(x);
if(/^(laudo|escl|sent|sdat|acord|acordo)$/.test(s))a.unshift("Avise o advogado responsável antes de responder ao cliente.");return a};
const PERGUNTAS=[["fase","Como está meu processo?"],["aud","Quantas audiências?"],["per","Vai ter perícia?"],["rec","E se houver recurso?"],["prazo","Tem prazo para a decisão?"],["val","Quando vou receber?"],["print","Mandou um print"]];
return{vista,mensagem,avisos:alertas,PERGUNTAS,SITUACOES:Object.entries(S).map(([k,q])=>[k,q[1],NOME[q[0]]])};
})();
