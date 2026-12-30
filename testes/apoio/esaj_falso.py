"""Um e-SAJ de mentira, com a forma das páginas do de verdade: formulário, processo direto, listagem, "Exibir movimentações" em partes e pasta digital."""
import http.server, threading
from urllib.parse import parse_qs, urlparse

CAMPOS = "<form action='/{s}/search.do'><input id=numeroDigitoAnoUnificado name=numeroDigitoAnoUnificado maxlength=15><input id=foroNumeroUnificado name=foroNumeroUnificado maxlength=4>{b}</form>"
CAPA = ("<div class='unj-entity-header'><span class='unj-larger' id=numeroProcesso>{n}</span><span class=unj-tag>{sit}</span><span id=classeProcesso>Procedimento Comum</span><span id=assuntoProcesso>Auxílio-Acidente</span>"
        "<span id=foroProcesso>Foro Central</span><span id=varaProcesso>2ª Vara</span></div><input name=cdProcesso value='{c}'><button id=btnExibirMovimentacoes>Exibir movimentações</button><div id=containerMovimentacoes></div>")


def linha(data, titulo, obs="", doc="", publico=True, classe="containerMovimentacao"):
    link = (f"<a class=linkMovVincProc id='linkMovVincProc-2-{doc}' href='{'/cpopg/abrirDocumentoVinculadoMovimentacao.do?cdDocumento=' + doc if publico else '#liberarAutoPorSenha'}'>{titulo}</a>" if doc else titulo)
    return f"<tr class='{classe}'><td class=dataMovimentacao>{data}</td><td></td><td>{link}<br><span style='font-style: italic;'>{obs}</span></td></tr>"


class Esaj:
    """primeiro e segundo: {numero: [codigo, ...]}. captcha/erro mudam a resposta."""
    def __init__(self, primeiro=(), segundo=(), captcha=False, erro=0, senha=False):
        self.p, self.s, self.captcha, self.erro, self.senha, self.pedidos = dict(primeiro), dict(segundo), captcha, erro, senha, []
        eu = self

        class H(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a): pass

            def sai(self, t, tipo="text/html; charset=utf-8", c=200):
                b = t if isinstance(t, bytes) else t.encode()
                self.send_response(c); self.send_header("Content-Type", tipo); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

            def do_GET(self):
                u = urlparse(self.path); q = {k: v[0] for k, v in parse_qs(u.query).items()}; eu.pedidos.append(self.path)
                s, _, rota = u.path.strip("/").partition("/")
                if eu.erro: return self.sai("erro", c=eu.erro)
                if rota == "open.do": return self.sai(CAMPOS.format(s=s, b="<input type=submit value=Consultar id=botaoConsultarProcessos>" if s == "cpopg" else "<input type=submit name=pbEnviar value=Pesquisar>"))
                if rota == "search.do":
                    n = f"{q['numeroDigitoAnoUnificado']}.8.26.{q['foroNumeroUnificado']}"; cods = (eu.p if s == "cpopg" else eu.s).get(n, [])
                    if eu.captcha: return self.sai("<div class='g-recaptcha' style='height:80px;width:300px'>não sou um robô</div>")
                    if eu.senha: return self.sai("<div id=popupSenha><input id=senhaProcesso></div>")
                    if not cods: return self.sai("<table id=mensagemRetorno><tr><td>Não existem informações disponíveis para os parâmetros informados.</td></tr></table>")
                    if len(cods) == 1: return self.sai(CAPA.format(n=n, c=cods[0], sit="Em grau de recurso"))
                    return self.sai("<div id=listagemDeProcessos>" + "".join(f"<a class=linkProcesso href='/{s}/show.do?processo.codigo={c}'>{n}</a>" for c in cods) + "</div>")
                if rota == "show.do": return self.sai(CAPA.format(n="x", c=q["processo.codigo"], sit="Extinto"))
                if rota == "carregarMovimentacoesAjax.do":
                    if s == "cpopg":
                        if q.get("cursor"): return self.sai(linha("02/01/2026", "Distribuído Livremente", "por sorteio"))
                        return self.sai("<table><tbody id=tabelaMov>" + linha("10/11/2026", "Sentença Registrada", "Julgo procedente em parte.", "77") + linha("09/11/2026", "Decisão", "Vistos.", "78", False) + linha("05/03/2026", "Juntada de Petição") + "</tbody></table><input id=cursorMovimentacoesPaginado value=abc><div id=divLinkMovimentacoesPaginado></div>")
                    if q.get("cursor"): return self.sai("<table id=tabelaMovimentacoesAjax>" + linha("01/02/2026", "Distribuído", classe="movimentacaoProcesso") + "<tr id=metaPaginaMovimentacoes data-tem-mais-paginas=false data-cursor=z></tr></table>")
                    return self.sai("<table id=tabelaMovimentacoesAjax>" + linha("20/12/2026", "Conclusos ao Relator", classe="movimentacaoProcesso") + "</table><a id=linkMaisRecolherMovimentacoes data-cursor=k>Mais</a>") if q.get("cdProcesso") else self.sai("mensagemErroMovimentacoes")
                if rota == "abrirDocumentoVinculadoMovimentacao.do": return self.sai('<script>var x=[{"parametros":"nuSeqRecurso=0&cdDocumento=' + q["cdDocumento"] + '"}]</script>')
                if rota == "getPDF.do": return self.sai(b"%PDF-1.4 " + q["cdDocumento"].encode(), "application/pdf")
                self.sai("nada", c=404)
        self.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.base = f"http://127.0.0.1:{self.srv.server_address[1]}/"

    def fechar(self): self.srv.shutdown()
