# -*- coding: utf-8 -*-
"""
NOVIDADES POR CLIENTE — compara o que está no TRIBUNAL com o que já está na BASE do escritório
(hoje o Astrea; amanhã o Infinitum) e gera uma planilha com o que é novo, para a equipe lançar e
avisar o cliente. O robô NÃO altera nada no Astrea (opção "a": só relatório).

Por enquanto cobre os processos do EPROC dos tribunais ativos no config.ini ([eproc] tribunais_ativos).

Regra: novidade = evento do tribunal com data DEPOIS do último andamento registrado no Astrea,
ou no mesmo dia mas sem andamento parecido no Astrea. Processo sem andamento no Astrea: entram os
eventos dos últimos 30 dias.

Uso:
  py novidades.py                       (todos os processos eproc dos tribunais ativos)
  py novidades.py --baixar-decisoes     (baixa também o PDF das decisões/sentenças/atas NOVAS)
  py novidades.py --processos 0000000-00.2026.8.21.0000 ...   (só estes)
"""
import datetime as dt, json, os, re, sys, time, traceback, unicodedata
import robo_pauta as rp
import tribunais_eproc as te
import consulta_eproc as ce

SAIDA = os.path.join(rp.PASTA, "Novidades")
AVISAR = {"Sentença", "Acórdão", "Decisão", "Ata de audiência", "Audiência (movimento)", "Laudo / perícia"}


def log(m):
    rp.log("[NOVIDADES] " + m)


def norm(t):
    t = unicodedata.normalize("NFKD", (t or "").lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return set(w for w in re.findall(r"[a-z]{4,}", t) if w not in ("refer", "evento", "prazo", "para"))


def parecido(desc, base):
    a = norm(desc)
    if not a:
        return False
    return any(len(a & b) / max(1, min(len(a), len(b))) >= 0.6 for b in base)


def comparar(proc, hist, res_trib):
    """-> (novidades, info) para um processo."""
    linhas = [l for l in res_trib.get("linhas", []) if not l["documento"]]
    docs = [l for l in res_trib.get("linhas", []) if l["documento"]]
    ult_base = max((h["data"][:10] for h in hist if h.get("data")), default="")
    base_mesmo_dia = [norm(h["descricao"]) for h in hist if h.get("data", "")[:10] == ult_base]
    if ult_base:
        corte = ult_base
    else:
        corte = (dt.date.today() - dt.timedelta(days=30)).isoformat()
    novas = []
    for l in linhas:
        d = l["data"][:10]
        ds = [x for x in docs if x.get("evento") == l.get("evento")]
        # documento só define a categoria se o evento não for mero trâmite (remessa/conclusão que cita decisão antiga)
        cat = l["categoria"] if ce.eh_tramite(l["titulo"]) else \
            (next((x["categoria"] for x in ds if x["categoria"] in AVISAR), None) or l["categoria"])
        # no mesmo dia do último andamento do Astrea, só entra o que importa (decisão, ata...) e não tiver parecido lá
        mesmo_dia = ult_base and d == corte and cat in AVISAR and not parecido(l["titulo"], base_mesmo_dia)
        if d > corte or mesmo_dia or (not ult_base and d >= corte):
            novas.append({**l, "categoria": cat, "documentos": ", ".join(x["tipo"] for x in ds),
                          "arquivos": [x["arquivo"] for x in ds if str(x.get("arquivo", "")).lower().endswith(".pdf")],
                          "avisar": cat in AVISAR})
    info = {"ult_base": ult_base, "ult_trib": max((l["data"][:10] for l in linhas), default=""),
            "n_base": len(hist), "n_trib": len(linhas)}
    return novas, info


def planilha(linhas_nov, conferencia):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    azul, amarelo = "1F4E79", "FFF2CC"
    wb = Workbook()
    ws = wb.active; ws.title = "Novidades"
    ws.append(["Cliente", "Processo", "Tribunal", "Data", "Evento", "Categoria", "Descrição no tribunal", "Documentos",
               "AVISAR CLIENTE?", "PDF baixado"])
    for n in sorted(linhas_nov, key=lambda x: (x["cliente"] or "", x["processo"], x["data"])):
        ws.append([n["cliente"], n["processo"], n["tribunal"], n["data"][:10], n.get("evento", ""), n["categoria"],
                   n["titulo"], n["documentos"], "SIM" if n["avisar"] else "", "; ".join(n["arquivos"])])
        if n["avisar"]:
            for c in ws[ws.max_row]:
                c.fill = PatternFill("solid", fgColor=amarelo)
    cf = wb.create_sheet("Conferência")
    cf.append(["Cliente", "Processo", "Tribunal", "Último andamento no Astrea", "Último evento no tribunal",
               "Novidades", "Para avisar", "Situação"])
    for c in conferencia:
        cf.append([c["cliente"], c["processo"], c["tribunal"], c.get("ult_base", ""), c.get("ult_trib", ""),
                   c.get("novidades", 0), c.get("avisar", 0), c.get("situacao", "")])
    for sh, larg in ((ws, [32, 27, 10, 11, 7, 22, 80, 20, 10, 60]), (cf, [32, 27, 10, 14, 14, 10, 10, 70])):
        for col in sh[1]:
            col.font = Font(bold=True, color="FFFFFF"); col.fill = PatternFill("solid", fgColor=azul)
            col.alignment = Alignment(vertical="center", wrap_text=True)
        for i, w in enumerate(larg):
            sh.column_dimensions[chr(65 + i)].width = w
        sh.freeze_panes = "A2"
        sh.auto_filter.ref = sh.dimensions
    os.makedirs(SAIDA, exist_ok=True)
    destino = os.path.join(SAIDA, f"Novidades por cliente {dt.datetime.now():%Y-%m-%d %Hh%M}.xlsx")
    wb.save(destino)
    return destino


def main():
    import consulta_eproc as ce
    import base_astrea as ba
    from playwright.sync_api import sync_playwright
    args = sys.argv[1:]
    baixar = "--baixar-decisoes" in args
    cfg = rp.ler_config()
    import consulta_pje2 as cp
    ativos = ce.tribunais_ativos(cfg)
    pje2 = cp.tribunais_ativos(cfg)   # TJPE, TRF5 (PJe, não eproc)
    trib = lambda n: te.tribunal_do_numero(n) or cp.tribunal_do_numero(n)
    so =[n for a in args for n in te.numeros_cnj(a)] if "--processos" in args else None
    t0 = time.time()
    with sync_playwright() as pw:
        # 1) base do escritório (Astrea): processos + andamentos
        ast = ba.Astrea(pw)
        try:
            procs = ast.listar_processos()
            for p in procs:   # o Astrea às vezes guarda o número sem pontuação
                p["numero"] = te.numero_cnj(p["numero"]) or p["numero"]
            alvo = [p for p in procs if trib(p["numero"]) in ativos + pje2 and p["situacao"] == "Active"]
            if so:
                alvo = [p for p in procs if p["numero"] in so]
            # o mesmo processo pode estar cadastrado mais de uma vez no Astrea: confere uma vez só
            unicos = {}
            for p in alvo:
                if p["numero"] in unicos:
                    unicos[p["numero"]]["outros_ids"] = unicos[p["numero"]].get("outros_ids", []) + [p["case_id"]]
                else:
                    unicos[p["numero"]] = p
            alvo = list(unicos.values())
            log(f"Astrea: {len(procs)} processos; a conferir ({', '.join(ativos + pje2)}): {len(alvo)}")
            hist = {}
            for i, p in enumerate(alvo, 1):
                try:
                    # processo cadastrado mais de uma vez: junta o histórico de todos os cadastros
                    hist[p["numero"]] = [h for cid in [p["case_id"]] + p.get("outros_ids", []) for h in ast.historico(cid, 40)]
                except ba.SessaoExpirada:
                    raise
                except Exception as e:
                    hist[p["numero"]] = []
                    log(f"{p['numero']}: histórico do Astrea falhou: {e}")
        finally:
            ast.fechar()
        numeros = [p["numero"] for p in alvo]
        corte = {n: max((h["data"][:10] for h in hist.get(n, []) if h.get("data")),
                        default=(dt.date.today() - dt.timedelta(days=30)).isoformat()) for n in numeros}
        # 2) tribunal (eproc)
        ctx, page = rp.abrir_contexto(pw, cfg, True, accept_downloads=True)
        impressor = pdfpage = None
        if baixar:
            impressor = rp.abrir_impressor(pw)
            pdfpage = impressor.new_page()
        n_pje2 = [n for n in numeros if cp.tribunal_do_numero(n)]
        res, aud = ce.consultar_lote(ctx, page, [n for n in numeros if n not in n_pje2], baixar, pdfpage, cfg, corte=corte)
        if n_pje2:
            res.update(cp.consultar_lote(ctx, page, n_pje2, cfg, corte))   # só relatório: não baixa PDFs
        if impressor:
            impressor.close()
        ctx.close()
    ce.limpar(res)
    # 3) comparação
    todas, conf = [], []
    for p in alvo:
        n = p["numero"]
        r = res.get(n, {})
        base = {"cliente": p["cliente"], "processo": n, "tribunal": trib(n)}
        if not r.get("linhas"):
            sit = "; ".join(r.get("avisos", [])) or "sem eventos lidos"
            if base["tribunal"] == "TJSP" and "não encontrado" in sit:
                sit += "" if "e-SAJ" in sit else " — provavelmente tramita no e-SAJ (ainda não coberto pelo robô)"
            conf.append({**base, "situacao": sit}); continue
        novas, info = comparar(p, hist.get(n, []), r)
        for x in novas:
            todas.append({**base, **x})
        conf.append({**base, **info, "novidades": len(novas), "avisar": sum(1 for x in novas if x["avisar"]),
                     "situacao": ("; ".join(r.get("avisos", [])) or "ok") + ("" if info["n_base"] else " — processo SEM andamentos no Astrea")})
    destino = planilha(todas, conf)
    json.dump({"gerado_em": dt.datetime.now().isoformat(), "novidades": todas, "conferencia": conf},
              open(os.path.join(SAIDA, "_ultimas_novidades.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
    print(f"\n{len(alvo)} processo(s) conferido(s) em {time.time() - t0:.0f} s — {len(todas)} novidade(s), "
          f"{sum(1 for x in todas if x['avisar'])} para avisar o cliente.")
    print("Planilha:", destino)
    if os.name == "nt" and not os.environ.get("ROBO_NAO_ABRIR") and cfg.get("robo", "abrir_planilha_no_fim", fallback="sim").lower().startswith("s"):
        os.startfile(destino)


if __name__ == "__main__":
    main()
