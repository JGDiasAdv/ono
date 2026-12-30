# -*- coding: utf-8 -*-
"""Consulta no jus.br (Portal de Serviços do Poder Judiciário), a porta nacional do CNJ: movimentações e documentos de tribunais que o ONO não abre direto.
Provado em 23/12/2026 com o TJPR (Projudi), o TJSP (e-SAJ) e o TJPE.

- Nenhuma senha é digitada no jus.br: ele aceita a entrada do PJe, que é o mesmo login nacional. Se pedir senha, termo ou captcha, para e avisa.
- A pesquisa é feita na página do portal. O resto (detalhes e documentos) é pedido ao mesmo endereço, com a mesma autorização que a página usa. Ela fica só na memória.
- O portal é uma cópia dos tribunais: pode estar atrasado, e nem todo tribunal entrega os documentos por ele.
Grava Movimentacoes/_ultima_consulta{n}.json, como o consulta_eproc. Com --autos, também <numero>-jusbr.pdf e o índice, na pasta dos processos.
Uso: py consulta_jusbr.py <numero> [--baixar-decisoes | --autos]"""
import html as H
import io, json, os, re, sys, time, traceback
import robo_pauta as rp
import baixar_processo as bp
import consultar_movimentacoes as cm
import consulta_eproc as ce

PORTAL = "https://portaldeservicos.pdpj.jus.br"
API = PORTAL + "/api/v2"
RX = re.compile(r"\d{7}-\d{2}\.\d{4}\.\d\.\d{2}\.\d{4}")
GRAU = {"G1": "1º grau", "JE": "1º grau (Juizado)", "G2": "2º grau", "TR": "Turma Recursal"}
CAMPO = "input[placeholder^='0000000-00']"
MAX_DOCS, PAUSA, DESISTE = 600, .25, 4   # DESISTE: tantos documentos seguidos sem vir nenhum quer dizer que o tribunal não os entrega por aqui


class Parou(RuntimeError):
    """O portal pediu algo que só a pessoa pode fazer, ou não abriu."""


def log(m):
    rp.log("[JUSBR] " + m)


class Portal:
    def __init__(self, ctx, page):
        self.ctx, self.page, self.ficha, self.numero = ctx, page, "", ""
        ctx.on("request", self._ouvir)

    def _ouvir(self, r):
        if r.url.startswith(API):
            a = r.headers.get("authorization") or ""
            if a.lower().startswith("bearer "):
                self.ficha = a

    # ---------------------------------------------------------------- entrada
    def _abriu(self, segundos):
        """'dentro', 'senha' (a tela de login ficou parada) ou 'nada'."""
        senha = 0
        for _ in range(segundos * 2):
            self.page.wait_for_timeout(500)
            try:
                if self.page.locator(CAMPO).filter(visible=True).count():
                    return "dentro"
                senha = senha + 1 if self.page.locator("input[type=password]:visible").count() else 0
            except Exception:   # a página está trocando de endereço
                if self.page.is_closed():
                    raise
            if senha > 8:
                return "senha"
        return "nada"

    def _ir(self):
        r = self.page.goto(PORTAL + "/consulta", wait_until="domcontentloaded", timeout=60000)
        if r and r.status >= 400:
            raise Parou(f"o jus.br respondeu com o erro {r.status}")

    def entrar(self, entrar_no_pje):
        self._ir()
        onde = self._abriu(20)
        if onde != "dentro":
            motivo = entrar_no_pje(self.page)
            if motivo:
                raise Parou(f"o jus.br usa a entrada do PJe, e o login não foi concluído: {motivo}")
            self._ir()
            onde = self._abriu(30)
        if onde != "dentro":
            raise Parou("o jus.br pediu senha mesmo depois da entrada no PJe, e o ONO não digita senha nele" if onde == "senha" else "a consulta do jus.br não abriu")
        self._termo()

    def _termo(self):
        """Janela de termo por cima da página. O link "termos de uso" do rodapé não conta."""
        janela = self.page.locator("[role=dialog], mat-dialog-container, .modal-dialog").filter(visible=True).filter(has_text=re.compile(r"termos? de|li e (?:aceito|concordo)", re.I))
        if janela.filter(has=self.page.get_by_role("button", name=re.compile("aceit|concord", re.I))).count():
            raise Parou("o jus.br mostrou um termo que só você pode aceitar. Entre em jus.br uma vez, leia e decida")

    def _sem_visita(self, espera=0):
        """Fecha a visita guiada, que fica por cima da página e aparece um pouco depois dela."""
        pular = self.page.get_by_role("button", name=re.compile(r"^\s*Pular\s*$", re.I)).filter(visible=True)
        for _ in range(espera * 2 + 1):
            if pular.count():
                pular.first.click(timeout=5000)
                self.page.wait_for_timeout(600)
                return
            self.page.wait_for_timeout(500)

    # ---------------------------------------------------------------- pesquisa
    def procurar(self, numero):
        """Digita o número na página e pesquisa, como a pessoa faria. É daí que vem a autorização para o resto."""
        self.numero, self.ficha = numero, ""
        page = self.page
        self._sem_visita(2)
        page.locator(CAMPO).filter(visible=True).first.fill(numero)
        page.wait_for_timeout(300)
        buscar = page.get_by_role("button", name=re.compile("Buscar", re.I)).filter(has_not_text=re.compile("Limpar", re.I)).filter(visible=True).last
        try:
            buscar.click(timeout=8000)
        except Exception:
            self._termo()
            self._sem_visita()
            buscar.click(timeout=8000)
        for _ in range(80):
            if self.ficha:
                return
            page.wait_for_timeout(500)
        if page.locator("iframe[src*=captcha], iframe[src*=turnstile]").filter(visible=True).count():
            raise Parou("o jus.br pediu captcha, e o ONO não resolve captcha")
        raise Parou("o jus.br não fez a pesquisa")

    def pedir(self, url, vezes=3):
        """GET com a autorização da página. Autorização vencida: pesquisa de novo na página e repete."""
        r = None
        for vez in range(vezes):
            r = self.ctx.request.get(url, headers={"authorization": self.ficha}, timeout=60000)
            if r.status == 401 and vez == 0:
                self._ir(); self._abriu(20); self.procurar(self.numero)
            elif r.status in (429, 500, 504) and vez + 1 < vezes:
                time.sleep(4 * (vez + 1))
            else:
                break
        return r

    def detalhes(self, numero):
        """Lista de tramitações, ou [] se o portal não tem o processo."""
        self.procurar(numero)
        r = self.pedir(f"{API}/processos/{numero}")
        if r.status == 404:
            return []
        if r.status == 403:
            raise Parou("o jus.br tem o processo, mas não deixa este login ver (sigilo ou restrição)")
        if r.status != 200:
            raise Parou(f"o jus.br respondeu com o erro {r.status}")
        d = r.json()
        vistas, saida = set(), []
        for p in d if isinstance(d, list) else [d]:
            if re.sub(r"\D", "", str(p.get("numeroProcesso") or numero)) != re.sub(r"\D", "", numero):
                continue
            for t in [p.get("tramitacaoAtual") or {}, *(p.get("tramitacoes") or [])]:
                chave = (t.get("instancia"), t.get("idOrigem"))
                if t and chave not in vistas and (t.get("movimentos") or t.get("documentos")):
                    vistas.add(chave)
                    saida.append(t)
        return saida


# ---------------------------------------------------------------- leitura
def _nome(x):
    return " ".join(str((x.get("nome") or x.get("descricao") or "") if isinstance(x, dict) else x or "").split())


def grau_de(t):
    g = t.get("grau") or {}
    sigla = (g.get("sigla") if isinstance(g, dict) else str(g)) or ""
    return GRAU.get(sigla) or {"PRIMEIRO_GRAU": "1º grau", "SEGUNDO_GRAU": "2º grau"}.get(str(t.get("instancia"))) or _nome(g) or "grau não informado"


def capa(t, grau):
    dist = (t.get("distribuicao") or [{}])[0]
    orgao = _nome((dist.get("orgaoJulgador") or [{}])[0]) or _nome(dist.get("orgaoJulgadorLocal"))
    return {k: v for k, v in {
        "grau": grau, "tribunal": (t.get("tribunal") or {}).get("sigla"), "classe": ", ".join(_nome(c) for c in t.get("classe") or []), "assunto": ", ".join(_nome(a) for a in (t.get("assunto") or [])[:4]),
        "orgao": orgao, "distribuicao": str(dist.get("dataHora") or t.get("dataHoraAjuizamento") or "")[:10],
        "partes": [{"polo": p.get("polo"), "nome": _nome(p)} for p in (t.get("partes") or [])[:20] if not p.get("sigilosa")]}.items() if v}


def linhas_de(t, numero, grau, pre):
    trib = (t.get("tribunal") or {}).get("sigla") or ""
    base = {"anexo_de": None, "processo": numero, "grau": grau, "tribunal": trib}
    linhas = [{"id": f"{pre}m{k}", "id_unico": "", "titulo": _nome(m), "tipo": "movimento", "data": str(m.get("dataHora") or "")[:19], "documento": False, "categoria": ce.categoria(_nome(m)), **base}
              for k, m in enumerate(t.get("movimentos") or [], 1)]
    for k, d in enumerate(t.get("documentos") or [], 1):
        nome, tipo = _nome(d), _nome(d.get("tipo"))
        titulo = nome if not tipo or tipo.lower() in ("outros", nome.lower()) or tipo.lower() in nome.lower() else f"{tipo} - {nome}" if nome else tipo
        ident = str(d.get("idOrigem") or f"{pre}d{k}")
        linhas.append({"id": f"{pre}d{k}", "id_unico": ident, "titulo": titulo or "Documento", "tipo": tipo or nome, "data": str(d.get("dataHoraJuntada") or "")[:19], "documento": True, **base,
                       "categoria": cm.categoria_do_item({"titulo": titulo, "tipo": tipo, "documento": True, "anexo_de": None}), "_doc": d})
    return sorted([l for l in linhas if l["data"] and l["titulo"]], key=lambda l: l["data"])


FORA_RTF = {"fonttbl", "colortbl", "stylesheet", "info", "pict", "object", "header", "footer", "headerl", "headerr", "headerf", "footerl", "footerr", "footerf", "listtable", "listoverridetable", "rsidtbl", "themedata", "datastore", "generator", "fldinst"}
SINAL_RTF = {"par": "\n", "line": "\n", "row": "\n", "page": "\n", "tab": "\t", "cell": "\t", "endash": "–", "emdash": "—", "lquote": "‘", "rquote": "’", "ldblquote": "“", "rdblquote": "”", "bullet": "•"}


def texto_do_rtf(rtf):
    """O texto de um documento RTF, que é como parte dos tribunais guarda despacho e decisão. Só o texto: sem figura, fonte ou cabeçalho."""
    saida, pilha, fora, pular, depois = [], [], False, 0, 1
    for m in re.finditer(r"\\([a-z]+)(-?\d+)? ?|\\'([0-9a-f]{2})|\\([^a-z'])|([{}])|[\r\n]+|([^\\{}\r\n]+)", rtf, re.I):
        palavra, num, hexa, simbolo, chave, texto = m.groups()
        if chave == "{":
            pilha.append((fora, depois))
        elif chave == "}":
            fora, depois = pilha.pop() if pilha else (False, 1)
        elif palavra in FORA_RTF or simbolo == "*":
            fora = True
        elif fora:
            continue
        elif palavra == "u" and num:   # letra Unicode, seguida de 'depois' letras para programa antigo
            saida.append(chr(int(num) % 65536))
            pular = depois
        elif palavra == "uc":
            depois = int(num or 1)
        elif palavra:
            saida.append(SINAL_RTF.get(palavra, ""))
        elif hexa:
            if pular:
                pular -= 1
            else:
                saida.append(bytes.fromhex(hexa).decode("cp1252", "replace"))
        elif simbolo:
            saida.append({"~": " ", "_": "-", "\n": "\n", "\r": "\n"}.get(simbolo, simbolo if simbolo in "\\{}" else ""))
        elif texto:
            saida.append(texto[pular:])
            pular = max(0, pular - len(texto))
    return re.sub(r"\n{3,}", "\n\n", "".join(saida)).strip()


def pdf_do_documento(portal, d, titulo, pdfpage):
    """O documento em PDF. Quando o original não é PDF (ou não vem), imprime o texto que o próprio portal oferece."""
    if str(d.get("nivelSigilo") or "PUBLICO").upper() not in ("PUBLICO", "0"):
        raise RuntimeError("documento com sigilo")
    erros, mime = [], str((d.get("arquivo") or {}).get("tipo") or "").lower()
    ordem = ["hrefBinario", "hrefTexto"] if "pdf" in mime or not d.get("hrefTexto") else ["hrefTexto", "hrefBinario"]
    for campo in ordem:
        h = str(d.get(campo) or "")
        u = API + h if h.startswith("/") else h
        if not u.startswith(API + "/"):   # a autorização só vai para o próprio portal
            continue
        r = portal.pedir(u, 2)
        if r.status != 200:
            erros.append(f"erro {r.status}")
            continue
        corpo, ct = r.body(), (r.headers.get("content-type") or "").lower()
        if corpo[:4] == b"%PDF":
            return corpo
        rtf = corpo[:5] == b"{\\rtf"
        if rtf or campo == "hrefTexto" or "text/plain" in ct:
            texto = texto_do_rtf(corpo.decode("latin-1")) if rtf else corpo.decode("utf-8", "replace").strip()
            if len(re.sub(r"\W", "", texto)) < 15:   # digitalizado sem texto: o original vale mais
                erros.append("sem texto")
                continue
            return bp.html_para_pdf(pdfpage, f"<html><head><meta charset='utf-8'></head><body style='font:12px Arial;white-space:pre-wrap'><b>{H.escape(titulo)}</b>\n\n{H.escape(texto)}</body></html>")
        if "html" in ct:
            return bp.html_para_pdf(pdfpage, corpo.decode("latin-1" if "8859" in ct else "utf-8", "replace"))
        erros.append("formato que o ONO não lê")
    raise RuntimeError(f"o jus.br não entregou o documento ({', '.join(dict.fromkeys(erros)) or 'sem endereço'})")


def baixar(portal, linhas, pdfpage, numero):
    """Põe _pdf ou _erro em cada documento. Devolve quantos vieram."""
    docs, feitos, seguidos = [l for l in linhas if l["documento"]][:MAX_DOCS], 0, 0
    for i, l in enumerate(docs, 1):
        try:
            l["_pdf"] = pdf_do_documento(portal, l["_doc"], f"{l['titulo']} ({l['data'][:10]})", pdfpage)
            feitos, seguidos = feitos + 1, 0
        except Parou:
            raise
        except Exception as e:
            l["_erro"] = str(e).splitlines()[0][:120] if isinstance(e, RuntimeError) else e.__class__.__name__
            seguidos += l["_erro"].startswith("o jus.br não entregou")
            if not feitos and seguidos >= DESISTE:
                break
        if i % 10 == 0 or i == len(docs):
            log(f"{numero}: baixando documentos, {i} de {len(docs)}")
        time.sleep(PAUSA)
    return feitos


def guardar_decisoes(linhas, numero):
    pasta = os.path.join(cm.SAIDA, numero)
    os.makedirs(pasta, exist_ok=True)
    for l in linhas:
        if "_pdf" in l:
            nome = re.sub(r'[\\/:*?"<>|]', "-", f"{l['data'][:10]} - {l['grau']} - {l['categoria']} - {l['titulo'][:50]} - {l['id_unico'][:30]}.pdf")
            l["arquivo"] = os.path.join(pasta, nome)
            with open(l["arquivo"], "wb") as f:
                f.write(l["_pdf"])
        elif "_erro" in l:
            l["arquivo"] = "falhou: " + l["_erro"]


def montar(linhas, numero):
    """Um PDF só, com marcador por documento, e o índice que o ONO usa para separar tudo em Markdown."""
    from pypdf import PdfReader, PdfWriter
    w, indice, falhas = PdfWriter(), [], []
    for i, l in enumerate([l for l in linhas if l["documento"]], 1):
        try:
            if "_pdf" not in l:
                raise RuntimeError(l.get("_erro") or "não baixado")
            r, ini = PdfReader(io.BytesIO(l["_pdf"])), len(w.pages) + 1
            for p in r.pages:
                w.add_page(p)
            w.add_outline_item(f"{l['data'][:10]} - {l['grau']} - {l['titulo'][:80]}", ini - 1)
            indice.append({"ordem": i, "id_unico": l["id_unico"], "titulo": l["titulo"], "tipo": l["tipo"], "grau": l["grau"], "data": l["data"].replace("T", " ")[:16],
                           "anexo_de": None, "fls_inicio": ini, "fls_fim": len(w.pages)})
        except Exception as e:
            falhas.append({"id": l["id_unico"], "titulo": l["titulo"], "erro": str(e)[:120]})
    alvo = os.path.join(bp.SAIDA, f"{numero}-jusbr.pdf")
    os.makedirs(bp.SAIDA, exist_ok=True)
    with open(alvo + ".parcial", "wb") as f:
        w.write(f)
    os.replace(alvo + ".parcial", alvo)
    with open(os.path.join(bp.SAIDA, f"{numero}-jusbr_indice.json"), "w", encoding="utf-8") as f:
        json.dump({"processo": numero, "sistema": "jus.br", "documentos": indice, "falhas": falhas}, f, ensure_ascii=False, indent=1)
    return alvo, falhas


def consultar(portal, numero, modo, pdfpage=None):
    trs = portal.detalhes(numero)
    if not trs:
        return {"linhas": [], "avisos": ["não encontrado no jus.br. Processo com sigilo também não aparece lá"], "nao_achei": True}
    r = {"linhas": [], "avisos": [], "graus_nao_lidos": [], "onde": "jus.br", "capas": []}
    for i, t in enumerate(trs):
        grau = grau_de(t)
        r["linhas"] += linhas_de(t, numero, grau, f"{i}")
        r["capas"].append(capa(t, grau))
    r["linhas"].sort(key=lambda l: l["data"])
    r["mais_nova"] = r["linhas"][-1]["data"][:10] if r["linhas"] else ""
    docs = [l for l in r["linhas"] if l["documento"]]
    log(f"{numero}: {len(r['linhas']) - len(docs)} movimentações e {len(docs)} documentos ({', '.join(c['grau'] for c in r['capas'])})")
    if modo and docs:
        alvo = docs if modo == "--autos" else [l for l in docs if l["categoria"] in cm.DESTAQUE] or docs[-12:]   # sem nome que diga o que é: os mais novos
        r["pedidos"], r["vieram"] = len(alvo), baixar(portal, alvo, pdfpage, numero)
        if modo == "--autos" and r["vieram"]:
            r["pdf"], falhas = montar(r["linhas"], numero)
            r["nao_vieram"] = len(falhas)
        elif modo == "--baixar-decisoes":
            guardar_decisoes(alvo, numero)
        if alvo and not r["vieram"]:
            r["avisos"].append("o jus.br mostra a lista de documentos deste tribunal, mas não entregou nenhum")
    for l in r["linhas"]:
        for k in ("_doc", "_pdf", "_erro"):
            l.pop(k, None)
    return r


def main():
    numeros = [a for a in sys.argv[1:] if RX.fullmatch(a)]
    modo = next((a for a in sys.argv[1:] if a in ("--baixar-decisoes", "--autos")), "")
    if not numeros:
        print(__doc__); return
    import consulta_pje2 as c2
    cfg = rp.ler_config(); cpf = rp.cpf_do_config(cfg)

    def entrar_no_pje(page):
        """'' se entrou; senão, o motivo. É a entrada de sempre, com as travas de sempre."""
        _, base, url = c2.TRIBUNAIS["8.17"]
        login = rp.Login(cpf, rp.obter_senha(cpf), True)
        log("entrando no PJe, que abre também o jus.br")
        return "" if c2.entrar(page, login, url, base) else (login.motivo or "o PJe não abriu")
    res = {}
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        ctx, page = rp.abrir_contexto(pw, cfg, True)
        impressor = rp.abrir_impressor(pw) if modo else None
        portal = Portal(ctx, page)
        try:
            portal.entrar(entrar_no_pje)
            for n in numeros:
                log(f"{n}: consultando...")
                res[n] = consultar(portal, n, modo, impressor.new_page() if impressor else None)
        except Exception as e:
            for n in numeros:
                res.setdefault(n, {"erro": str(e) if isinstance(e, Parou) else f"o jus.br não respondeu ({e.__class__.__name__})"})
            log(f"ERRO: {str(e).splitlines()[0][:200] if str(e) else e.__class__.__name__}")
            if not isinstance(e, Parou):
                print("\n".join(traceback.format_exc().splitlines()[-6:]), flush=True)
        if impressor:
            impressor.close()
        ctx.close()
    os.makedirs(cm.SAIDA, exist_ok=True)
    with open(os.path.join(cm.SAIDA, f"_ultima_consulta{rp.SUFIXO}.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1, default=str)
    for n, r in res.items():
        print(f"{n}: {len(r.get('linhas') or [])} itens" + (f" • {'; '.join(r.get('avisos') or [])}" if r.get("avisos") else ""), flush=True)


if __name__ == "__main__":
    main()
