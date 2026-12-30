# -*- coding: utf-8 -*-
"""
Consulta as MOVIMENTAÇÕES e os DOCUMENTOS (atas, sentenças, decisões, despachos, acórdãos)
de um ou mais processos no PJe, no 1º e no 2º grau, e gera uma planilha.

Com --baixar-decisoes, baixa também em PDF só as atas, sentenças, decisões, despachos e
acórdãos (sem o processo inteiro), na pasta "Movimentacoes\\<numero>".

Uso:
  py consultar_movimentacoes.py 0000000-00.2026.5.02.0000
  py consultar_movimentacoes.py 0000000-00.2026.5.02.0000 --dias 30
  py consultar_movimentacoes.py 0000000-00.2026.5.02.0000 --baixar-decisoes
"""
import datetime as dt, json, os, re, sys, traceback
import robo_pauta as rp
import baixar_processo as bp

SAIDA = os.path.join(rp.PASTA, "Movimentacoes")
os.makedirs(SAIDA, exist_ok=True)

CATEGORIAS = [  # (categoria, palavras no título) — a primeira que bater vale
    ("Ata de audiência", ("ata da audi", "ata de audi", "<ata>")),
    ("Sentença", ("sentença", "sentenca")),
    ("Acórdão", ("acórdão", "acordao")),
    ("Decisão", ("decisão", "decisao")),
    ("Despacho", ("despacho",)),
    ("Intimação / notificação", ("intimação", "intimacao", "notificação", "notificacao", "expedição", "expedicao")),
    ("Audiência (movimento)", ("audiência", "audiencia")),
    ("Petição", ("petição", "peticao", "manifestação", "manifestacao", "contestação", "contestacao", "réplica", "replica", "recurso")),
    ("Laudo / perícia", ("laudo", "perícia", "pericia", "perito")),
]
DESTAQUE = {"Ata de audiência", "Sentença", "Acórdão", "Decisão", "Despacho"}
CORES = {"Ata de audiência": "FFF2CC", "Sentença": "F8CBAD", "Acórdão": "F8CBAD", "Decisão": "DDEBF7", "Despacho": "E2EFDA"}


def categoria(titulo):
    t = (titulo or "").lower()
    for cat, chaves in CATEGORIAS:
        if any((re.search(r"\bata\b", t) if k == "<ata>" else k in t) for k in chaves):
            return cat
    return ""


def categoria_do_item(it):
    """O despacho que marca perícia vem com o título "Perícia..." e o tipo "Despacho": vale o tipo, senão o texto dele não era lido."""
    do_tipo = categoria(it.get("tipo")) if it.get("documento") and not it.get("anexo_de") else ""
    return do_tipo if do_tipo in DESTAQUE else categoria(it["titulo"])


def ids_do_processo(page, numero):
    db = bp.dados_basicos(page, numero)
    j = db.get("json")
    lst = j if isinstance(j, list) else ([j] if isinstance(j, dict) else [])
    ids = [x.get("id") for x in lst if isinstance(x, dict) and x.get("id")]
    if not ids:
        r = bp.ler_api(page, f"/pje-comum-api/api/processos?numero={numero}")
        j2 = r.get("json")
        if isinstance(j2, dict) and isinstance(j2.get("resultado"), list):
            ids = [x.get("id") if isinstance(x, dict) else x for x in j2["resultado"]]
        elif isinstance(j2, list):
            ids = [x.get("id") if isinstance(x, dict) else x for x in j2]
        elif isinstance(j2, int):
            ids = [j2]
    return [i for i in ids if i], db.get("status")


def quem_juntou(x):
    """O PJe diz em cada documento o polo, o papel e quem assinou. Campo que não vier fica de fora."""
    v = {"polo": x.get("tipoPolo"), "papel": x.get("participacaoProcesso") or x.get("papelUsuarioDocumento"), "assinou": x.get("nomeSignatario") or x.get("nomeResponsavel")}
    return {k: str(t).strip()[:120] for k, t in v.items() if t} if x.get("documento") or x.get("idUnicoDocumento") else {}


def itens_timeline(tl):
    """Achata a timeline do PJe em movimentos e documentos."""
    out = []
    def anda(lst, pai=None):
        for x in lst or []:
            if not isinstance(x, dict):
                continue
            titulo = x.get("titulo") or x.get("descricao") or x.get("nome") or x.get("tipo") or ""
            eh_doc = bool(x.get("documento")) or bool(x.get("idUnicoDocumento"))
            out.append({"id": x.get("id"), "id_unico": x.get("idUnicoDocumento") or "", "titulo": str(titulo).strip(),
                        "tipo": x.get("tipo") or "", "data": str(x.get("data") or x.get("dataJuntada") or "")[:19],
                        "documento": eh_doc, "anexo_de": pai, **quem_juntou(x)})
            for k in ("anexos", "documentosVinculados", "filhos"):
                if isinstance(x.get(k), list):
                    anda(x[k], x.get("id"))
    anda(tl if isinstance(tl, list) else [])
    return out


def subiu_ao_tst(linhas):
    """Só entra no TST quando o 2º grau diz que mandou o processo para lá. Entrar à toa custa uns 10 segundos por processo."""
    return any(l["grau"] == "2º grau" and re.search(r"(remet|encaminh|envi|remessa).{0,80}(tribunal superior do trabalho|\bTST\b)", l["titulo"], re.I) for l in linhas)


def consultar(pw, ctx, page, pdfpage, login, numero, baixar):
    trt = int(bp.RX.search(numero).group(2))
    base = f"https://pje.trt{trt}.jus.br"
    if not bp.entrar_primeiro(page, login, trt):
        return {"erro": "não consegui fazer login neste TRT"}
    linhas, avisos, faltou = [], [], []
    fora_do_primeiro = False
    for grau, rotulo in (("primeirograu", "1º grau"), ("segundograu", "2º grau"), ("tst", "TST")):
        if grau == "tst":
            if not subiu_ao_tst(linhas):
                continue
            base = "https://pje.tst.jus.br"
        entrou = grau == "primeirograu" or bp.entrar_grau(page, login, base, grau)   # no 1º já entrou, logo acima
        if not entrou and not login.senha_recusada and not getattr(login, "_senha_enviada", 0):   # demorou, mas a senha não está em dúvida
            page.wait_for_timeout(5000)
            entrou = bp.entrar_grau(page, login, base, grau)
        if not entrou:
            faltou.append(rotulo)
            avisos.append(f"não entrei no {rotulo}")
            continue
        ids, resposta = ids_do_processo(page, numero)
        if not ids and resposta in (202, *bp.PASSAGEIRO):   # o tribunal não respondeu: não é o mesmo que "não existe"
            faltou.append(rotulo)
            avisos.append(f"{rotulo}: o tribunal não respondeu (HTTP {resposta})")
            continue
        if not ids:
            fora_do_primeiro |= grau == "primeirograu"
            if grau == "tst":
                avisos.append("o processo foi mandado ao TST, mas ainda não aparece no PJe de lá")
            continue
        for idp in ids:
            tl = bp.ler_api(page, f"/pje-comum-api/api/processos/id/{idp}/timeline"
                                          f"?somenteDocumentosAssinados=true&buscarMovimentos=true&buscarDocumentos=true")
            if tl.get("status") != 200:
                avisos.append(f"{rotulo}: timeline HTTP {tl.get('status')}")
                faltou.append(rotulo)
                continue
            for it in itens_timeline(tl.get("json")):
                it.update({"processo": numero, "grau": rotulo, "_idp": idp, "_base": base,
                           "categoria": categoria_do_item(it)})
                linhas.append(it)
            if baixar:
                pasta = os.path.join(SAIDA, numero)
                os.makedirs(pasta, exist_ok=True)
                for it in [l for l in linhas if l["grau"] == rotulo and l["documento"] and l["categoria"] in DESTAQUE]:
                    nome = re.sub(r'[\\/:*?"<>|]', "-", f"{it['data'][:10]} - {rotulo} - {it['categoria']} - {it['titulo'][:60]} - Id {it['id_unico'] or it['id']}.pdf")
                    destino = os.path.join(pasta, nome)
                    if os.path.exists(destino):
                        it["arquivo"] = destino; continue
                    corpo, ct = bp.baixar_bin(ctx, page, f"{base}/pje-comum-api/api/processos/id/{it['_idp']}/documentos/id/{it['id']}/conteudo")
                    try:
                        if corpo is None:
                            raise RuntimeError(ct)
                        if "pdf" in (ct or "").lower() or corpo[:4] == b"%PDF":
                            pdf = corpo
                        elif corpo.lstrip()[:1] in (b"{", b"["):
                            pdf = bp.json_para_pdf(pdfpage, corpo, numero, it["id"])
                        else:
                            pdf = bp.html_para_pdf(pdfpage, corpo.decode("utf-8", "replace"))
                        if pdf:
                            open(destino, "wb").write(pdf); it["arquivo"] = destino
                    except Exception as e:
                        it["arquivo"] = f"falhou: {str(e)[:80]}"
    rp.esquecer_grau(page, f"pje.trt{trt}.jus.br")   # a pauta espera encontrar o 1º grau
    linhas.sort(key=lambda l: l["data"])
    if fora_do_primeiro:   # mandado de segurança e rescisória nascem no 2º grau: não é falha
        avisos.insert(0, "este processo está só no 2º grau" if linhas else "processo não encontrado no 1º grau (ou sem acesso)")
    return {"linhas": linhas, "avisos": avisos, "graus_nao_lidos": list(dict.fromkeys(faltou))}


def planilha(resultados, dias):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    azul = "1F4E79"
    wb = Workbook()
    ws = wb.active; ws.title = "Resumo"
    ws.append(["Processo", "Última movimentação", "Data", "Última decisão/despacho/sentença", "Data ", "Itens", "Avisos"])
    todas = wb.create_sheet("Movimentações")
    cab = ["Processo", "Grau", "Data", "Movimento ou documento", "Categoria", "Título", "Id", "Arquivo baixado"]
    todas.append(cab)
    for sh in (ws, todas):
        for c in sh[1]:
            c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor=azul)
            c.alignment = Alignment(vertical="center")
    corte = (dt.date.today() - dt.timedelta(days=dias)).isoformat() if dias else ""
    for numero, r in resultados.items():
        if "erro" in r:
            ws.append([numero, "", "", "", "", 0, r["erro"]]); continue
        ls = r["linhas"]
        ult = ls[-1] if ls else {}
        dec = [l for l in ls if l["categoria"] in DESTAQUE]
        ud = dec[-1] if dec else {}
        ws.append([numero, ult.get("titulo", ""), ult.get("data", "")[:10], ud.get("titulo", ""), ud.get("data", "")[:10],
                   len(ls), "; ".join(r["avisos"])])
        for l in ls:
            if corte and l["data"][:10] < corte:
                continue
            todas.append([numero, l["grau"], l["data"].replace("T", " ")[:16], "Documento" if l["documento"] else "Movimento",
                          l["categoria"], l["titulo"], l["id_unico"] or l["id"], l.get("arquivo", "")])
            cor = CORES.get(l["categoria"])
            if cor:
                for c in todas[todas.max_row]:
                    c.fill = PatternFill("solid", fgColor=cor)
    for sh, larg in ((ws, [28, 50, 12, 50, 12, 8, 50]), (todas, [28, 9, 17, 22, 24, 70, 14, 50])):
        for i, w in enumerate(larg):
            sh.column_dimensions[chr(65 + i)].width = w
        sh.freeze_panes = "A2"
        sh.auto_filter.ref = sh.dimensions
    nome = f"Movimentações {dt.datetime.now():%Y-%m-%d %Hh%M}{rp.SUFIXO}.xlsx"
    destino = os.path.join(SAIDA, nome)
    wb.save(destino)
    return destino


def main():
    args = sys.argv[1:]
    numeros = list(dict.fromkeys(m.group(1) for a in args for m in bp.RX.finditer(a)))
    import tribunais_eproc as te
    numeros_eproc = list(dict.fromkeys(n for a in args for n in te.numeros_cnj(a) if te.eh_eproc(n)))
    if not numeros and not numeros_eproc:
        print(__doc__); return
    baixar = "--baixar-decisoes" in args
    dias = 0
    if "--dias" in args:
        try: dias = int(args[args.index("--dias") + 1])
        except Exception: dias = 0
    cfg = rp.ler_config()
    cpf = rp.cpf_do_config(cfg)
    login = rp.Login(cpf, rp.obter_senha(cpf), True)
    _orig = login.preencher_sso
    login.preencher_sso = lambda pg: bp.tentar_2fa(pg, login) or _orig(pg)
    resultados = {}
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        ctx, page = rp.abrir_contexto(pw, cfg, True, accept_downloads=True)
        impressor = None; pdfpage = None
        if baixar:
            impressor = rp.abrir_impressor(pw)
            pdfpage = impressor.new_page()
        for n in numeros:
            rp.log(f"[MOVIMENTAÇÕES] {n}: consultando...")
            try:
                resultados[n] = consultar(pw, ctx, page, pdfpage, login, n, baixar)
                q = len(resultados[n].get("linhas", []))
                rp.log(f"[MOVIMENTAÇÕES] {n}: {q} itens" + (f" • {'; '.join(resultados[n]['avisos'])}" if resultados[n].get("avisos") else ""))
            except Exception as e:
                resultados[n] = {"erro": f"{e.__class__.__name__}: {str(e)[:200]}"}
                rp.log(f"[MOVIMENTAÇÕES] {n}: ERRO\n{traceback.format_exc()[-800:]}")
        if numeros_eproc:  # TJs e TRFs do eproc
            import consulta_eproc as ce
            try:
                res_e, aud_e = ce.consultar_lote(ctx, page, numeros_eproc, baixar, pdfpage, cfg)
                resultados.update(ce.limpar(res_e))
                ce.gravar_audiencias(aud_e)
                for n in numeros_eproc:
                    ce.resumo(n, res_e[n], aud_e)
            except Exception as e:
                for n in numeros_eproc:
                    resultados[n] = {"erro": f"eproc: {e.__class__.__name__}: {str(e)[:200]}"}
                rp.log(f"[MOVIMENTAÇÕES] eproc: ERRO\n{traceback.format_exc()[-800:]}")
        if impressor: impressor.close()
        ctx.close()
    with open(os.path.join(SAIDA, f"_ultima_consulta{rp.SUFIXO}.json"), "w", encoding="utf-8") as f:
        json.dump(resultados, f, ensure_ascii=False, indent=1, default=str)
    destino = planilha(resultados, dias)
    print("\nPlanilha:", destino)
    if os.name == "nt" and not os.environ.get("ROBO_NAO_ABRIR") and cfg.get("robo", "abrir_planilha_no_fim", fallback="sim").lower().startswith("s"):
        os.startfile(destino)


if __name__ == "__main__":
    main()
