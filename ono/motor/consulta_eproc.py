# -*- coding: utf-8 -*-
"""
Conferência de processos no EPROC (TJRS, TJSC, TJSE, TJRJ, TJMG, TJBA, TJSP, TRF2, TRF4, TRF6) —
o mesmo que o robô faz nos TRTs: movimentações (eventos), documentos (atas, sentenças, decisões,
despachos, acórdãos), audiências e, com --baixar-decisoes, os PDFs dessas peças.

O resultado sai no MESMO formato dos TRTs (Movimentacoes\\_ultima_consulta.json e a planilha
"Movimentações ...xlsx"), então TRT e TJ podem ser conferidos juntos.

Cuidado com o tribunal: o eproc devolve "ERRO 429" quando recebe páginas demais em pouco tempo.
O robô espera entre uma página e outra e, se vier 429, pausa e depois segue (não insiste).

Uso:
  py consulta_eproc.py 0000000-00.2026.8.21.0000 0000000-00.2026.8.26.0000 [--baixar-decisoes]
  py consulta_eproc.py --relacao TJRS        (confere TODOS os processos da Relação de Processos do advogado)
"""
import datetime as dt, json, os, re, sys, time, traceback
from urllib.parse import urlparse, parse_qs
import robo_pauta as rp
import tribunais_eproc as te
from robo_eproc import LoginEproc, SenhaRecusada, ForaDoAr

PAUSA = 2.0          # segundos entre páginas no mesmo tribunal
PAUSA_429 = 90       # espera quando o tribunal responde "ERRO 429"


def log(m):
    rp.log("[EPROC-CONSULTA] " + m)


class Limite429(Exception):
    pass


# código do documento no eproc (DESPADEC1, SENT1, TERMOAUD1...) -> categoria da planilha
CODIGOS = [
    ("Ata de audiência", ("TERMOAUD", "ATAAUD", "ATA")),
    ("Sentença", ("SENT",)),
    ("Acórdão", ("ACOR", "RELVOTO", "VOTO", "EMENTA")),
    ("Decisão", ("DESPADEC", "DEC", "DECLIM", "DECMONO")),
    ("Despacho", ("DESP",)),
    ("Intimação / notificação", ("INTIM", "CERT", "ATOORD", "MANDADO", "CARTA")),
    ("Petição", ("PET", "INIC", "CONT", "REPLICA", "EMENDAINIC", "APELA", "RECURSO", "CONTRAZ")),
    ("Laudo / perícia", ("LAUDO", "PERICIA")),
]


def eh_tramite(titulo):
    return bool(re.match(r"\s*(conclusos|remetidos|recebidos|redistribu|autos? (devolvid|recebid)|baixa)", titulo or "", re.I))


def categoria(titulo, codigo=""):
    import consultar_movimentacoes as cm
    cod = re.sub(r"\d+$", "", (codigo or "").upper())
    if not cod and re.match(r"\s*(expedida|confirmada|certificada|lavrada)\S*.{0,30}(intima|cita)", titulo or "", re.I):
        return "Intimação / notificação"   # "Expedida/certificada a intimação - Despacho/Decisão" não é a decisão
    if not cod and eh_tramite(titulo):
        return ""   # "Conclusos para decisão", "Remetidos os Autos com decisão" = trâmite, não decisão
    c = cm.categoria(titulo or "")
    if cod == "DESPADEC" and c in ("Despacho", "Decisão", "Sentença"):
        return c   # DESPADEC = despacho OU decisão: a descrição do evento diz qual
    if cod:
        for cat, prefixos in CODIGOS:
            if any(cod == p or (len(p) > 3 and cod.startswith(p)) for p in prefixos):
                # o código do documento é mais preciso que a descrição do evento
                return cat
    return c


def data_iso(txt):
    m = re.search(r"(\d{2})/(\d{2})/(\d{4})(?:\s+(\d{2}):(\d{2})(?::(\d{2}))?)?", txt or "")
    if not m:
        return ""
    d, mo, a, h, mi, s = m.groups()
    return f"{a}-{mo}-{d}T{h or '00'}:{mi or '00'}:{s or '00'}"


class Sessao:
    """Uma página do Chrome do robô, logada numa instância do eproc, com pausa entre acessos."""

    def __init__(self, ctx, page, login, inst):
        self.ctx, self.page, self.login, self.inst = ctx, page, login, inst
        self.base = None
        self._ult = 0
        self.pausa = PAUSA

    def esperar(self):
        falta = self.pausa - (time.time() - self._ult)
        if falta > 0:
            time.sleep(falta)
        self._ult = time.time()

    def checar_429(self):
        try:
            t = self.page.evaluate("document.body ? document.body.innerText.slice(0, 400) : ''")
        except Exception:
            return
        if "ERRO 429" in t or "Too Many Requests" in t:
            raise Limite429()

    def ir(self, url):
        for tentativa in (1, 2):
            self.esperar()
            self.page.goto(url, wait_until="domcontentloaded", timeout=60000)
            try:
                self.checar_429()
                return
            except Limite429:
                if tentativa == 2:
                    raise
                log(f"  {self.inst['nome']}: o tribunal pediu calma (ERRO 429). Esperando {PAUSA_429} s...")
                time.sleep(PAUSA_429)

    def entrar(self):
        ok = self.login.garantir(self.page, self.inst)
        if ok is not True:
            return False
        self.checar_429()
        self.base = self.page.url.split("controlador.php")[0]
        return True

    def link_menu(self, trecho):
        loc = self.page.locator(f"a[href*='{trecho}']").first
        if loc.count() == 0:
            return None
        h = loc.get_attribute("href")
        return h if h.startswith("http") else self.base + h

    def abrir_processo(self, numero):
        """Abre o processo pela Pesquisa rápida (o eproc exige o 'hash' dos links; digitar o número evita isso)."""
        dig = re.sub(r"\D", "", numero)
        campo = self.page.locator("#txtNumProcessoPesquisaRapida")
        if campo.count() == 0 or not campo.first.is_visible():
            u = self.link_menu("acao=processo_consultar&acao_origem=consultar")
            if not u:
                raise RuntimeError("não achei a pesquisa de processos")
            self.ir(u)
            campo = self.page.locator("#txtNumProcessoPesquisaRapida")
        self.esperar()
        campo.first.fill(dig)
        with self.page.expect_navigation(timeout=60000):
            campo.first.press("Enter")
        self.disse = ""
        for _ in range(16):   # até 8 s: tela lenta não é o mesmo que "não existe"
            self.page.wait_for_timeout(500)
            self.checar_429()
            if self.page.locator("#tblEventos").count() > 0:
                return True
            self.disse = self.aviso(numero)
            if self.disse:
                break
        return False

    def aviso(self, numero):
        """O que o site escreveu quando não abriu o processo, sem o número."""
        try:
            t = self.page.evaluate("""() => [...document.querySelectorAll('#divInfraExcecao, .infraExcecao, #divInfraMensagens, .infraMensagem, .alert-danger, .alert-warning, .swal2-html-container')]
              .filter(e => e.offsetParent !== null).map(e => e.innerText).join(' ')""")
        except Exception:   # a tela ainda está trocando
            return ""
        t = " ".join((t or "").split()).replace(numero, "").replace(re.sub(r"\D", "", numero), "").replace("[]", " ")
        frases = dict.fromkeys(f.strip(" -:;") for f in re.split(r"(?<=[.!?])\s+", " ".join(t.split())))   # o eproc escreve o mesmo aviso em dois lugares
        return " ".join(f for f in frases if re.search(r"\w", f))[:160].rstrip(" .")

    def ler_processo(self):
        return self.page.evaluate(r"""() => {
          const T = s => (s||'').trim().replace(/\s+/g,' ');
          const capa = {};
          const fs = document.querySelector('#fldCapa') || document.querySelector('fieldset');
          const txt = fs ? fs.innerText : '';
          for (const [k, rx] of [['classe', /Classe da ação:\s*(.+)/], ['orgao', /Órgão Julgador:\s*(.+)/], ['juiz', /Juiz\(a\):\s*(.+)/],
                                 ['situacao', /Situação\s*:?\s*\n?\s*(.+)/], ['autuacao', /Data de autuação:\s*(.+)/]]) {
            const m = txt.match(rx); if (m) capa[k] = T(m[1]);
          }
          const partes = [];
          const tp = document.querySelector('#tblPartesERepresentantes');
          if (tp && tp.rows.length > 1) {
            const cab = [...tp.rows[0].cells].map(c => T(c.innerText));
            [...tp.rows[1].cells].forEach((c, i) => partes.push([cab[i] || '', T(c.innerText).slice(0, 300)]));
          }
          const ev = document.querySelector('#tblEventos');
          const eventos = [];
          if (ev) for (const r of [...ev.rows].slice(1)) {
            const c = [...r.cells];
            if (c.length < 4) continue;
            eventos.push({num: T(c[0].innerText), data: T(c[1].innerText), descricao: T(c[2].innerText), usuario: T(c[3].innerText),
              docs: [...r.querySelectorAll('a.infraLinkDocumento')].map(a => ({nome: T(a.innerText), href: a.getAttribute('href') || '',
                     titulo: T(a.getAttribute('title') || '')}))});
          }
          const aud = [...document.querySelectorAll('a')].find(a => T(a.innerText) === 'Audiência');
          return {capa, partes, eventos, aud: aud ? aud.getAttribute('href') : null};
        }""")

    def ler_audiencias(self, href):
        if not href:
            return []
        self.ir(href if href.startswith("http") else self.base + href)
        linhas = self.page.evaluate(r"""() => {
          const T = s => (s||'').trim().replace(/\s+/g,' ');
          const out = [];
          for (const t of document.querySelectorAll('table')) {
            if (t.rows.length < 2) continue;
            const cab = [...t.rows[0].cells].map(c => T(c.innerText));
            if (!cab.some(x => /data|hora/i.test(x))) continue;
            for (const r of [...t.rows].slice(1)) {
              const o = {}; [...r.cells].forEach((c, i) => o[cab[i] || ('c' + i)] = T(c.innerText).slice(0, 200));
              if (Object.values(o).some(v => v)) out.push(o);
            }
          }
          return out;
        }""")
        res = []
        for o in linhas:
            chave_data = next((k for k in o if re.search(r"data", k, re.I)), None)
            chave_tipo = next((k for k in o if re.search(r"tipo|audi", k, re.I) and k != chave_data), None)
            chave_sit = next((k for k in o if re.search(r"situa|status", k, re.I)), None)
            res.append({**o, "dataInicio": data_iso(o.get(chave_data, "")) if chave_data else "",
                        "tipo": o.get(chave_tipo, "") if chave_tipo else "",
                        "statusDescricao": o.get(chave_sit, "") if chave_sit else ""})
        return res

    def baixar_documento(self, href, pdfpage):
        """PDF do documento. O acessar_documento pode devolver o PDF direto ou uma página com o PDF/HTML num iframe."""
        import baixar_processo as bp
        url = href if href.startswith("http") else self.base + href
        self.esperar()
        r = self.ctx.request.get(url, timeout=120000)
        corpo, ct = r.body(), (r.headers.get("content-type") or "").lower()
        if r.status == 429:
            raise Limite429()
        if corpo[:4] == b"%PDF" or "pdf" in ct:
            return corpo
        html = corpo.decode("latin-1" if "8859" in ct else "utf-8", "replace")
        if "ERRO 429" in html[:1000]:
            raise Limite429()
        # a página de visualização carrega o conteúdo por script em "acessar_documento_implementacao"
        m = (re.search(r'["\'](controlador\.php\?acao=acessar_documento_implementacao[^"\']+)', html)
             or re.search(r'<(?:iframe|embed|object)[^>]+(?:src|data)\s*=\s*["\']([^"\']+)', html, re.I))
        if m:
            src = m.group(1).replace("&amp;", "&")
            if not src.startswith("http"):
                p = urlparse(self.base)
                src = (f"{p.scheme}://{p.netloc}{src}" if src.startswith("/") else self.base + src)
            self.esperar()
            r2 = self.ctx.request.get(src, timeout=120000)
            c2, ct2 = r2.body(), (r2.headers.get("content-type") or "").lower()
            if c2[:4] == b"%PDF" or "pdf" in ct2:
                return c2
            html = c2.decode("latin-1" if "8859" in ct2 else "utf-8", "replace")
            # o conteúdo pode ainda embutir o PDF num iframe/embed
            m2 = re.search(r'<(?:iframe|embed|object)[^>]+(?:src|data)\s*=\s*["\']([^"\']+)', html, re.I)
            if m2 and "acessar_documento" in m2.group(1):
                src2 = m2.group(1).replace("&amp;", "&")
                src2 = src2 if src2.startswith("http") else self.base + src2.lstrip("/")
                self.esperar()
                r3 = self.ctx.request.get(src2, timeout=120000)
                if r3.body()[:4] == b"%PDF":
                    return r3.body()
            if "Sem acesso ao documento" in html[:3000]:
                raise RuntimeError("o tribunal negou acesso ao documento")
            if not re.search(r"<base\s", html, re.I):
                html = html.replace("<head>", f'<head><base href="{self.base}">', 1)
        if pdfpage is None:
            return None
        return bp.html_para_pdf(pdfpage, html)

    def relacao_processos(self):
        """Números da 'Relação de Processos' do advogado nesta instância."""
        u = self.link_menu("acao=relatorio_processo_procurador_listar")
        if not u:
            return []
        self.ir(u)
        nums = self.page.evaluate(r"""() => [...document.querySelectorAll('a[href*="processo_selecionar"]')].map(a => a.innerText.trim())""")
        return list(dict.fromkeys(n for n in (te.numero_cnj(x) for x in nums) if n))


def itens_do_processo(numero, inst, dados):
    """Converte eventos/documentos do eproc no formato de linhas dos TRTs."""
    rotulo = f"{inst['grau']}º grau"
    linhas = []
    for ev in dados["eventos"]:
        data = data_iso(ev["data"])
        linhas.append({"id": f"ev{ev['num']}", "id_unico": "", "titulo": ev["descricao"], "tipo": "evento",
                       "data": data, "documento": False, "anexo_de": None, "processo": numero, "grau": rotulo,
                       "categoria": categoria(ev["descricao"]), "evento": ev["num"], "tribunal": inst["tribunal"]})
        for d in ev["docs"]:
            q = parse_qs(urlparse(d["href"]).query)
            did = (q.get("doc") or [""])[0]
            linhas.append({"id": did or d["nome"], "id_unico": f"ev{ev['num']}-{d['nome']}",
                           "titulo": f"{d['nome']} - {ev['descricao']}", "tipo": d["nome"], "data": data,
                           "documento": True, "anexo_de": f"ev{ev['num']}", "processo": numero, "grau": rotulo,
                           "categoria": categoria(ev["descricao"], d["nome"]), "evento": ev["num"],
                           "tribunal": inst["tribunal"], "_href": d["href"]})
    return linhas


def consultar_lote(ctx, page, numeros, baixar=False, pdfpage=None, cfg=None, aud_saida=None, corte=None):
    """corte = {numero: 'AAAA-MM-DD'}: com baixar=True, só baixa os documentos com data DEPOIS do corte
    (usado na comparação com a base do escritório: baixa só o que é novidade)."""
    global _CORTE
    _CORTE = corte or {}
    return _consultar_lote(ctx, page, numeros, baixar, pdfpage, cfg, aud_saida)


_CORTE = {}


def _consultar_lote(ctx, page, numeros, baixar=False, pdfpage=None, cfg=None, aud_saida=None):
    """Confere vários processos do eproc. Um login por instância, na ordem do número CNJ.
    Devolve {numero: {"linhas": [...], "avisos": [...], "capa": {...}, "partes": [...]}}."""
    import consultar_movimentacoes as cm
    cfg = cfg or rp.ler_config()
    cpf = rp.cpf_do_config(cfg)
    login = LoginEproc(cfg, cpf, rp.obter_senha(cpf), True)
    res = {n: {"linhas": [], "avisos": []} for n in numeros}
    aud = aud_saida if aud_saida is not None else {}
    pendentes = {n: te.instancias_do_numero(n) for n in numeros}
    vistos, disse = {n: [] for n in numeros}, {}
    sessoes, bloqueadas = {}, set()
    for n in numeros:
        if not pendentes[n]:
            res[n]["avisos"].append("não é processo do eproc")
    # percorre instância por instância (todas as consultas de um tribunal juntas = um login só)
    while True:
        fila = {}
        for n, insts in pendentes.items():
            while insts and insts[0]["id"] in bloqueadas:
                insts.pop(0)
            if insts:
                fila.setdefault(insts[0]["id"], []).append(n)
        if not fila:
            break
        iid, lista = next(iter(fila.items()))
        inst = te.instancia(iid)
        s = sessoes.get(iid) or Sessao(ctx, page, login, inst)
        sessoes[iid] = s
        try:
            if not s.entrar():
                raise RuntimeError(f"login não concluído: {login.motivo}")
        except (SenhaRecusada, ForaDoAr, RuntimeError, Limite429) as e:
            motivo = {ForaDoAr: f"fora do ar ({e})", Limite429: "tribunal bloqueou por excesso de acessos (429)"}.get(type(e), str(e))
            log(f"{inst['nome']}: sem acesso — {motivo}")
            bloqueadas.add(iid)
            for n in lista:
                res[n]["avisos"].append(f"{inst['nome']}: sem acesso ({motivo})")
                res[n].setdefault("graus_nao_lidos", []).append(inst["nome"])
            continue
        for n in lista:
            pendentes[n].pop(0)
            try:
                if not s.abrir_processo(n):
                    vistos[n].append(inst["nome"])
                    disse[n] = getattr(s, "disse", "") or disse.get(n, "")
                    log(f"{inst['nome']}: o processo não abriu" + (f" (o site disse: {disse[n]})" if disse[n] else ""))
                    if not pendentes[n] and not res[n]["linhas"]:
                        res[n]["avisos"].append(te.nao_achei(inst["tribunal"], vistos[n], disse[n]))
                    continue
                dados = s.ler_processo()
                linhas = itens_do_processo(n, inst, dados)
                res[n]["linhas"].extend(linhas)
                res[n].setdefault("capa", {}).update({k: v for k, v in dados["capa"].items() if v})
                res[n]["partes"] = dados["partes"]
                res[n]["instancia"] = inst["nome"]
                log(f"{n}: {inst['nome']} — {len(dados['eventos'])} eventos")
                if dados.get("aud"):
                    try:
                        a = s.ler_audiencias(dados["aud"])
                        if a:
                            aud.setdefault(n, []).append({"id": inst["id"], "rota": "eproc audiencia_listar", "audiencias": a})
                    except Limite429:
                        raise
                    except Exception as e:
                        res[n]["avisos"].append(f"audiências: {e.__class__.__name__}")
                if baixar:
                    baixar_pdfs(s, n, inst, linhas, pdfpage)
                # achou: não precisa procurar nas outras instâncias do tribunal
                pendentes[n] = []
            except Limite429:
                log(f"{inst['nome']}: ERRO 429 persistente — parei este tribunal para não bloquear a conta")
                bloqueadas.add(iid)
                res[n]["avisos"].append(f"{inst['nome']}: tribunal limitou os acessos (429); rode de novo mais tarde")
                for m in lista:
                    if pendentes[m] and pendentes[m][0]["id"] == iid:
                        pendentes[m].pop(0)
                break
            except Exception as e:
                res[n]["avisos"].append(f"{inst['nome']}: {e.__class__.__name__}: {str(e)[:150]}")
                log(f"{n}: ERRO\n{traceback.format_exc()[-700:]}")
    for n in numeros:
        res[n]["linhas"].sort(key=lambda l: (l["data"][:10], int(l.get("evento") or 0), l["documento"]))
    return res, aud


def baixar_pdfs(s, numero, inst, linhas, pdfpage):
    import consultar_movimentacoes as cm
    pasta = os.path.join(cm.SAIDA, numero)
    os.makedirs(pasta, exist_ok=True)
    for it in linhas:
        if not (it["documento"] and it["categoria"] in cm.DESTAQUE and it.get("_href")):
            continue
        if _CORTE.get(numero) and it["data"][:10] < _CORTE[numero]:
            continue
        if "mesmoGrau=S" not in it["_href"]:
            # referência a documento de outro grau/processo (ex.: decisão do 1º grau citada no agravo)
            it["arquivo"] = "documento do processo de origem (baixe consultando o processo de origem)"
            continue
        nome = re.sub(r'[\\/:*?"<>|]', "-", f"{it['data'][:10]} - {it['grau']} - {it['categoria']} - "
                                             f"Evento {it['evento']} {it['tipo']} - {it['titulo'][len(it['tipo']) + 3:][:50]}.pdf")
        destino = os.path.join(pasta, nome)
        if os.path.exists(destino):
            it["arquivo"] = destino
            continue
        try:
            pdf = s.baixar_documento(it["_href"], pdfpage)
            if pdf:
                open(destino, "wb").write(pdf)
                it["arquivo"] = destino
            else:
                it["arquivo"] = "falhou: documento sem PDF"
        except Limite429:
            raise
        except Exception as e:
            it["arquivo"] = f"falhou: {str(e)[:80]}"


# ------------------------------------------------------------------ processo completo
PAUSA_DOC = 1.0      # segundos entre documentos no download do processo completo


def baixar_completo_lote(ctx, page, pdfpage, numeros, cfg=None, forcar=False, avisar=print):
    """PROCESSO COMPLETO do eproc (todos os documentos de todos os eventos, 1º e 2º grau com o mesmo
    número), em ordem cronológica, com marcadores e sumário — igual ao dos TRTs. Grava
    'Processos completos\\<numero>.pdf', '<numero>_indice.json' e a situação em _status.json."""
    import baixar_processo as bp
    cfg = cfg or rp.ler_config()
    cpf = rp.cpf_do_config(cfg)
    login = LoginEproc(cfg, cpf, rp.obter_senha(cpf), True)
    st = bp.ler_status()
    hoje = dt.date.today().isoformat()
    sessoes, bloqueadas = {}, set()
    # agrupa por tribunal (um login por instância)
    for n in sorted(numeros, key=lambda x: te.tribunal_do_numero(x) or ""):
        if not forcar and st.get(n, {}).get("situacao") == "OK" and str(st[n].get("fim", ""))[:10] == hoje \
                and os.path.exists(os.path.join(bp.SAIDA, f"{n}.pdf")):
            log(f"{n}: já baixado hoje — pulando (use --forcar para baixar de novo)")
            continue
        st[n] = {"situacao": "BAIXANDO", "inicio": dt.datetime.now().isoformat()}; bp.gravar_status(st)
        try:
            st[n] = {**baixar_completo_um(ctx, page, pdfpage, login, n, sessoes, bloqueadas), "fim": dt.datetime.now().isoformat()}
        except Exception as e:
            st[n] = {"situacao": "ERRO", "erro": f"{e.__class__.__name__}: {str(e)[:600]}", "fim": dt.datetime.now().isoformat()}
            log(f"{n}: ERRO no processo completo\n{traceback.format_exc()[-900:]}")
        bp.gravar_status(st)
        avisar(f"  -> {n}: {st[n].get('situacao')}" + (f" — {st[n].get('erro')}" if st[n].get("erro") else
                                                         f" — {st[n].get('folhas')} folhas, {st[n].get('documentos')} documentos"))
    return st


def baixar_completo_um(ctx, page, pdfpage, login, numero, sessoes, bloqueadas):
    import baixar_processo as bp
    docs, sem_acesso, achou_em, movs = [], [], [], []
    vistos, disse, porque = [], "", ""
    for inst in te.instancias_do_numero(numero):
        if inst["id"] in bloqueadas:
            sem_acesso.append(inst["nome"]); continue
        s = sessoes.get(inst["id"]) or Sessao(ctx, page, login, inst)
        sessoes[inst["id"]] = s
        try:
            if not s.entrar():
                raise RuntimeError(f"login não concluído: {login.motivo}")
        except Exception as e:
            log(f"{inst['nome']}: sem acesso — {e}")
            porque = porque or f" ({str(e).splitlines()[0][:160]})"
            bloqueadas.add(inst["id"]); sem_acesso.append(inst["nome"]); continue
        if not s.abrir_processo(numero):
            vistos.append(inst["nome"])
            disse = getattr(s, "disse", "") or disse
            log(f"{inst['nome']}: o processo não abriu" + (f" (o site disse: {disse})" if disse else ""))
            continue
        dados = s.ler_processo()
        achou_em.append(inst["nome"])
        eventos = sorted(dados["eventos"], key=lambda e: int(e["num"]) if e["num"].isdigit() else 0)
        movs += [{"data": data_iso(e["data"]), "grau": inst["grau"], "evento": e["num"], "titulo": e["descricao"]} for e in eventos]
        lista = [(ev, d) for ev in eventos for d in ev["docs"] if "mesmoGrau=S" in d["href"]]
        log(f"{numero}: {inst['nome']} — {len(eventos)} eventos, {len(lista)} documentos; baixando...")
        for i, (ev, d) in enumerate(lista, 1):
            item = {"inst": inst, "evento": ev["num"], "data": data_iso(ev["data"]), "nome": d["nome"],
                    "descricao": ev["descricao"], "doc": (parse_qs(urlparse(d["href"]).query).get("doc") or [""])[0]}
            for tentativa in (1, 2):
                try:
                    s.pausa = PAUSA_DOC   # pausa menor entre documentos
                    item["pdf"] = s.baixar_documento(d["href"], pdfpage)
                    if not item.get("pdf"):
                        item["erro"] = "documento sem conteúdo"
                    break
                except Limite429:
                    if tentativa == 2:
                        item["erro"] = "tribunal limitou os acessos (429)"; break
                    log(f"{numero}: ERRO 429 no documento {i}/{len(lista)} — esperando {PAUSA_429} s")
                    time.sleep(PAUSA_429)
                except Exception as e:
                    item["erro"] = f"{e.__class__.__name__}: {str(e).splitlines()[0][:120]}"
                    if tentativa == 2 or "negou acesso" in str(e):
                        break
                    time.sleep(8)   # queda momentânea de conexão: tenta mais uma vez
                    item.pop("erro", None)
            docs.append(item)
            if i % 20 == 0:
                log(f"{numero}: {inst['nome']} {i}/{len(lista)}")
        s.pausa = PAUSA
    if not achou_em:
        if not vistos:   # nem chegou a procurar: o motivo é o login, não o processo
            raise RuntimeError(f"não consegui entrar em {', '.join(sem_acesso)}{porque}")
        raise RuntimeError(te.nao_achei(te.tribunal_do_numero(numero), vistos, disse) + (f" Não consegui entrar em {', '.join(sem_acesso)}{porque}." if sem_acesso else ""))
    docs.sort(key=lambda x: (x["inst"]["grau"], int(x["evento"]) if str(x["evento"]).isdigit() else 0))
    res = montar_pdf_completo(numero, docs, pdfpage, achou_em, sem_acesso)
    with open(os.path.join(bp.SAIDA, f"{numero}_movimentos.json"), "w", encoding="utf-8") as f:
        json.dump({"processo": numero, "gerado_em": dt.datetime.now().isoformat(), "linhas": movs, "avisos": []}, f, ensure_ascii=False, indent=1)
    return res


def montar_pdf_completo(numero, docs, pdfpage, achou_em, sem_acesso):
    import io, html as H
    import baixar_processo as bp
    from pypdf import PdfReader, PdfWriter
    w = PdfWriter(); indice = []; falhas = []
    for i, x in enumerate(docs, 1):
        grau = x["inst"]["grau"]
        rot = f"{x['data'][:10]} - {'2º grau - ' if grau == 2 else ''}Ev. {x['evento']} - {x['nome']} - {x['descricao'][:70]}"
        if not x.get("pdf"):
            falhas.append({"id": f"ev{x['evento']}-{x['nome']}", "titulo": f"Evento {x['evento']} {x['nome']}", "erro": x.get("erro", "")}); continue
        try:
            r = PdfReader(io.BytesIO(x["pdf"]))
            ini = len(w.pages) + 1
            for p in r.pages:
                w.add_page(p)
            w.add_outline_item(rot, ini - 1)
            indice.append({"ordem": i, "id_pje": x["doc"], "id_unico": f"ev{x['evento']}-{x['nome']}", "titulo": f"{x['nome']} - {x['descricao']}",
                           "tipo": x["nome"], "grau": grau, "evento": x["evento"], "data": x["data"].replace("T", " ")[:16],
                           "anexo_de": None, "fls_inicio": ini, "fls_fim": len(w.pages)})
        except Exception as e:
            falhas.append({"id": f"ev{x['evento']}-{x['nome']}", "titulo": f"Evento {x['evento']} {x['nome']}", "erro": f"{e.__class__.__name__}: {str(e)[:100]}"})
        x.pop("pdf", None)
    if not indice:
        raise RuntimeError("nenhum documento pôde ser baixado" + (f" ({falhas[0]['erro']})" if falhas else ""))
    linhas = "".join(f"<tr><td>{H.escape(x['data'][:10])}</td><td>{x['evento']}</td><td>{H.escape(x['titulo'][:150])}</td>"
                     f"<td>{x['fls_inicio']}–{x['fls_fim']}</td></tr>" for x in indice)
    linhas_f = "".join(f"<li>{H.escape(f['titulo'])}: {H.escape(f['erro'])}</li>" for f in falhas)
    html = (f"<html><head><meta charset='utf-8'><style>body{{font-family:Arial;font-size:10px}}table{{border-collapse:collapse;width:100%}}"
            f"td,th{{border:1px solid #bbb;padding:3px}}th{{background:#1F4E79;color:#fff}}</style></head><body>"
            f"<h2>Sumário — {numero}</h2><p>Gerado em {dt.datetime.now():%d/%m/%Y %H:%M} pelo robô (eproc: {', '.join(achou_em)}). "
            f"{len(indice)} documentos, {len(w.pages)} folhas.</p>"
            + (f"<p><b>Sem acesso a:</b> {', '.join(sem_acesso)}</p>" if sem_acesso else "")
            + f"<table><tr><th>Data</th><th>Evento</th><th>Documento</th><th>Fls.</th></tr>{linhas}</table>"
            + (f"<h3>Documentos que NÃO entraram (conferir no eproc)</h3><ul>{linhas_f}</ul>" if falhas else "") + "</body></html>")
    r = PdfReader(io.BytesIO(bp.html_para_pdf(pdfpage, html)))
    ini = len(w.pages)
    for p in r.pages:
        w.add_page(p)
    w.add_outline_item("SUMÁRIO", ini)
    destino = os.path.join(bp.SAIDA, f"{numero}.pdf")
    tmp = destino + ".parcial"
    with open(tmp, "wb") as f:
        w.write(f)
    os.replace(tmp, destino)
    json.dump({"processo": numero, "sistema": "eproc", "instancias": achou_em, "gerado_em": dt.datetime.now().isoformat(),
               "documentos": indice, "falhas": falhas},
              open(os.path.join(bp.SAIDA, f"{numero}_indice.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    log(f"{numero}: PRONTO — {len(w.pages)} folhas, {len(indice)} docs, {len(falhas)} falha(s) -> {destino}")
    return {"situacao": "PARCIAL" if (sem_acesso or falhas) else "OK", "sem_acesso": sem_acesso, "folhas": len(w.pages),
            "documentos": len(indice), "falhas": len(falhas), "arquivo": destino}


def limpar(res):
    for r in res.values():
        for l in r.get("linhas", []):
            l.pop("_href", None)
    return res


def main():
    import consultar_movimentacoes as cm
    args = sys.argv[1:]
    baixar = "--baixar-decisoes" in args
    numeros = [n for a in args for n in te.numeros_cnj(a) if te.eh_eproc(n)]
    cfg = rp.ler_config()
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        ctx, page = rp.abrir_contexto(pw, cfg, True, accept_downloads=True)
        if "--relacao" in args:
            alvo = (args[args.index("--relacao") + 1] if len(args) > args.index("--relacao") + 1 else "todos").upper()
            tribs = tribunais_ativos(cfg) if alvo == "TODOS" else [t.strip() for t in alvo.split(",") if t.strip()]
            log(f"Relação de processos de: {', '.join(tribs) or 'nenhum tribunal ativo no config.ini'}")
            cpf = rp.cpf_do_config(cfg)
            login = LoginEproc(cfg, cpf, rp.obter_senha(cpf), True)
            for inst in [i for t in tribs for i in te.instancias_do_tribunal(t)]:
                s = Sessao(ctx, page, login, inst)
                try:
                    if s.entrar():
                        achados = s.relacao_processos()
                        log(f"{inst['nome']}: {len(achados)} processo(s) na Relação de Processos")
                        numeros += achados
                except Exception as e:
                    log(f"{inst['nome']}: relação de processos falhou: {e}")
            numeros = list(dict.fromkeys(numeros))
        if not numeros:
            print(__doc__); return
        impressor = pdfpage = None
        if baixar:
            impressor = rp.abrir_impressor(pw)
            pdfpage = impressor.new_page()
        res, aud = consultar_lote(ctx, page, numeros, baixar, pdfpage, cfg)
        if impressor:
            impressor.close()
        ctx.close()
    limpar(res)
    json.dump(res, open(os.path.join(cm.SAIDA, f"_ultima_consulta{rp.SUFIXO}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
    gravar_audiencias(aud)
    destino = cm.planilha(res, 0)
    for n in numeros:
        resumo(n, res[n], aud)
    print("\nPlanilha:", destino)
    if os.name == "nt" and not os.environ.get("ROBO_NAO_ABRIR") and cfg.get("robo", "abrir_planilha_no_fim", fallback="sim").lower().startswith("s"):
        os.startfile(destino)


def tribunais_ativos(cfg):
    """[eproc] tribunais_ativos = TJRS, TJMG, TJSP — só os que já entram sozinhos (evita gastar tentativa de senha)."""
    v = cfg.get("eproc", "tribunais_ativos", fallback="") if cfg.has_section("eproc") else ""
    return [t.strip().upper() for t in re.split(r"[,; ]+", v) if t.strip().upper() in te.TRIBUNAIS]


def gravar_audiencias(aud):
    import baixar_processo as bp
    arq = os.path.join(bp.SAIDA, f"_audiencias{rp.SUFIXO}.json")
    todas = json.load(open(arq, encoding="utf-8")) if os.path.exists(arq) else {}
    todas.update(aud)
    json.dump(todas, open(arq, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)


def resumo(numero, r, aud):
    print(f"\n===== {numero}  {r.get('instancia', '')}")
    capa = r.get("capa") or {}
    if capa:
        print("  " + " | ".join(v for v in (capa.get("classe"), capa.get("orgao"), capa.get("situacao")) if v))
    if r.get("avisos"):
        print("  avisos: " + "; ".join(r["avisos"]))
    for l in [x for x in r.get("linhas", []) if not x["documento"]][-6:]:
        print(f"  {l['data'][:10]} | ev {l.get('evento', '')} | {l['categoria'] or '-'} | {l['titulo'][:110]}")
    for bl in aud.get(numero, []):
        for a in bl.get("audiencias") or []:
            print(f"  AUDIÊNCIA: {a.get('dataInicio', '')[:16].replace('T', ' ')} | {a.get('tipo', '')} | {a.get('statusDescricao', '')}")


if __name__ == "__main__":
    main()
