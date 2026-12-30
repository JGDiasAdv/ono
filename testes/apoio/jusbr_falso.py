"""Jus.br de mentira: a página só pede os dados quando alguém pesquisa, com a autorização no cabeçalho, como o de verdade (visto em 23/12/2026)."""
import http.server, json, re, threading

PAGINA = """<html><head><meta charset=utf-8></head><body>
%(visita)s%(termo)s
<input id=mat-input-0 placeholder='0000000-00.0000.0.00.0000'><button>Limpar Busca</button><button onclick="buscar()">search Buscar</button><footer>Termos de uso</footer>
<script>function buscar(){const n=document.getElementById('mat-input-0').value.replace(/\\D/g,'');fetch('/api/v2/processos?numeroProcesso='+n,{headers:{authorization:'Bearer ficha'+Date.now()}})}
function some(id){document.getElementById(id).remove()}</script></body></html>"""
VEU = "<div id=%s role=dialog style='position:fixed;inset:0;background:#fff;z-index:9'>%s</div>"


class Jusbr:
    def __init__(self, processos=None, arquivos=None, logado=True, visita=True, termo=False, vencida=0, erro=0):
        self.processos, self.arquivos, self.logado, self.visita, self.termo, self.vencida, self.erro = processos or {}, arquivos or {}, logado, visita, termo, vencida, erro
        self.pedidos, self.sem_ficha = [], 0
        eu = self

        class H(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a): pass

            def manda(self, status, corpo, tipo="application/json"):
                corpo = corpo if isinstance(corpo, bytes) else json.dumps(corpo).encode()
                self.send_response(status); self.send_header("Content-Type", tipo); self.send_header("Content-Length", str(len(corpo))); self.end_headers(); self.wfile.write(corpo)

            def do_GET(self):
                u = self.path; eu.pedidos.append(u)
                if u.startswith("/consulta"):
                    if not eu.logado: return self.manda(200, b"<html><body>Entrar<input type=text name=username><input type=password name=password><button>Entrar</button></body></html>", "text/html")
                    h = PAGINA % {"visita": VEU % ("v", "Iniciar a Navegação Guiada <button onclick=\"some('v')\">Pular</button>") if eu.visita else "", "termo": VEU % ("t", "Termo de Uso do portal <button>Aceitar</button>") if eu.termo else ""}
                    return self.manda(200, h.encode(), "text/html; charset=utf-8")
                if not u.startswith("/api/v2/"): return self.manda(404, {})
                if not (self.headers.get("authorization") or "").startswith("Bearer ficha"): eu.sem_ficha += 1; return self.manda(401, {})
                if "numeroProcesso=" in u: return self.manda(200, {"total": 1, "content": []})
                if eu.vencida: eu.vencida -= 1; return self.manda(401, {})
                if u in eu.arquivos: s, corpo, tipo = eu.arquivos[u]; return self.manda(s, corpo, tipo)
                m = re.fullmatch(r"/api/v2/processos/([\d.-]+)", u)
                if m and eu.erro: return self.manda(eu.erro, {})
                if m and m[1] in eu.processos: return self.manda(200, eu.processos[m[1]])
                return self.manda(404, {})
        self.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.base = f"http://127.0.0.1:{self.srv.server_port}"
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def fechar(self): self.srv.shutdown(); self.srv.server_close()


def tramitacao(n, movimentos, documentos=(), grau="G1", origem="1", trib="TJPR"):
    """documentos: (nome, tipo, data, mime, sigilo)."""
    return {"numeroProcesso": n, "siglaTribunal": trib, "nivelSigilo": 0, "tramitacaoAtual": {
        "idOrigem": origem, "instancia": {"G1": "PRIMEIRO_GRAU", "G2": "SEGUNDO_GRAU"}.get(grau), "grau": {"sigla": grau, "nome": "x"}, "tribunal": {"sigla": trib}, "classe": [{"codigo": 1, "descricao": "Agravo"}],
        "assunto": [{"descricao": "Contratos"}], "distribuicao": [{"dataHora": "2026-01-02T10:00:00", "orgaoJulgador": [{"id": 1, "nome": "2ª Vara Cível"}]}],
        "partes": [{"polo": "ATIVO", "nome": "Fulana de Teste", "documentosPrincipais": [{"numero": "11111111111", "tipo": "CPF"}]}, {"polo": "PASSIVO", "nome": "Segredo", "sigilosa": True}],
        "movimentos": [{"dataHora": d, "descricao": t} for d, t in movimentos],
        "documentos": [{"sequencia": i, "dataHoraJuntada": d, "idOrigem": f"{origem}0{i}", "nome": nome, "nivelSigilo": sig, "tipo": {"nome": tipo}, "arquivo": {"tipo": mime},
                        "hrefBinario": f"/processos/{n}/documentos/{origem}-{i}/binario", "hrefTexto": f"/processos/{n}/documentos/{origem}-{i}/texto"} for i, (nome, tipo, d, mime, sig) in enumerate(documentos, 1)]}}
