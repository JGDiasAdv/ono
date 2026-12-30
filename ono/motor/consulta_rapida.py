# -*- coding: utf-8 -*-
"""
CONSULTA RÁPIDA EM LOTE: movimentações, documentos e audiências de vários processos de uma vez.

Diferença para consultar_movimentacoes.py + consulta_audiencias.py:
  - usa o navegador do ONO, sem janela;
  - agrupa os processos por TRT e faz NO MÁXIMO um login por TRT e grau no lote inteiro
    (todo o 1º grau do TRT primeiro, depois todo o 2º grau), em vez de 2 ou 3 logins por processo;
  - reaproveita o login que já estiver ativo no Chrome do robô (não pede o código de novo).

Uso:
  py sistema\\consulta_rapida.py 0000000-00.2026.5.06.0000 0000000-00.2026.5.05.0000 [--baixar-decisoes] [--so-1grau]

Resultado:
  Movimentacoes\\_ultima_consulta.json        (mesmo formato do consultar_movimentacoes.py)
  Processos completos\\_audiencias.json        (mesmo formato do consulta_audiencias.py, acumulado)
  Movimentacoes\\<número>\\*.pdf               (com --baixar-decisoes: atas, sentenças, decisões, despachos, acórdãos)
  e um resumo no console (últimas movimentações e audiências de cada processo).
"""
import datetime as dt, json, os, re, sys, time, traceback
import robo_pauta as rp
import baixar_processo as bp
import consultar_movimentacoes as cm

ESTADO = os.path.join(rp.DADOS, "sessao_pje.json")      # qual grau está logado em cada TRT
TRAVA = os.path.join(rp.DADOS, "_consulta_rapida.lock")
AUD = os.path.join(bp.SAIDA, "_audiencias.json")
GRAUS = (("primeirograu", "1º grau"), ("segundograu", "2º grau"))


def ler_estado():
    try:
        return json.load(open(ESTADO, encoding="utf-8"))
    except Exception:
        return {}


def gravar_estado(st):
    json.dump(st, open(ESTADO, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def logado_no_trt(page, login, trt):
    base = f"https://pje.trt{trt}.jus.br"
    try:
        page.goto(base + "/pjekz/painel/usuario-externo", wait_until="domcontentloaded", timeout=45000)
        page.wait_for_timeout(2500)
    except Exception:
        return False
    return login.logado(page, f"pje.trt{trt}.jus.br")


def garantir_grau(page, login, trt, grau, estado):
    """Entra no grau pedido do TRT; se o Chrome do robô já está logado nesse grau, não faz nada."""
    base = f"https://pje.trt{trt}.jus.br"
    chave = str(trt)
    if estado.get(chave) == grau and logado_no_trt(page, login, trt):
        rp.log(f"[RÁPIDA] TRT{trt} {grau}: já logado, reaproveitando")
        return True
    rp.log(f"[RÁPIDA] TRT{trt} {grau}: entrando...")
    ok = bp.entrar_grau(page, login, base, grau)
    if ok:
        estado[chave] = grau
        gravar_estado(estado)
    else:
        estado.pop(chave, None)
        gravar_estado(estado)
    return ok


def baixar_pdfs(ctx, page, pdfpage, numero, base, itens):
    pasta = os.path.join(cm.SAIDA, numero)
    os.makedirs(pasta, exist_ok=True)
    for it in itens:
        if not (it["documento"] and it["categoria"] in cm.DESTAQUE):
            continue
        nome = re.sub(r'[\\/:*?"<>|]', "-", f"{it['data'][:10]} - {it['grau']} - {it['categoria']} - {it['titulo'][:60]} - Id {it['id_unico'] or it['id']}.pdf")
        destino = os.path.join(pasta, nome)
        if os.path.exists(destino):
            it["arquivo"] = destino
            continue
        try:
            corpo, ct = bp.baixar_bin(ctx, page, f"{base}/pje-comum-api/api/processos/id/{it['_idp']}/documentos/id/{it['id']}/conteudo")
            if corpo is None:
                raise RuntimeError(ct)
            if "pdf" in (ct or "").lower() or corpo[:4] == b"%PDF":
                pdf = corpo
            elif corpo.lstrip()[:1] in (b"{", b"["):
                pdf = bp.json_para_pdf(pdfpage, corpo, numero, it["id"])
            else:
                pdf = bp.html_para_pdf(pdfpage, corpo.decode("utf-8", "replace"))
            if pdf:
                open(destino, "wb").write(pdf)
                it["arquivo"] = destino
        except Exception as e:
            it["arquivo"] = f"falhou: {str(e)[:80]}"


def consultar_no_grau(ctx, page, pdfpage, numero, trt, grau, rotulo, baixar, res, aud):
    base = f"https://pje.trt{trt}.jus.br"
    r = res.setdefault(numero, {"linhas": [], "avisos": []})
    ids, _ = cm.ids_do_processo(page, numero)
    if not ids:
        if grau == "primeirograu":
            r["avisos"].append("processo não encontrado no 1º grau (ou sem acesso)")
        return
    novos = []
    for idp in ids:
        tl = page.evaluate(bp.JS_GET, f"/pje-comum-api/api/processos/id/{idp}/timeline"
                                      f"?somenteDocumentosAssinados=true&buscarMovimentos=true&buscarDocumentos=true")
        if tl.get("status") != 200:
            r["avisos"].append(f"{rotulo}: timeline HTTP {tl.get('status')}")
            continue
        for it in cm.itens_timeline(tl.get("json")):
            it.update({"processo": numero, "grau": rotulo, "_idp": idp, "_base": base, "categoria": cm.categoria(it["titulo"])})
            novos.append(it)
        if grau == "primeirograu":
            for rota in (f"/pje-comum-api/api/processos/id/{idp}/audiencias?status=M",
                         f"/pje-comum-api/api/processos/id/{idp}/audiencias"):
                a = page.evaluate(bp.JS_GET, rota)
                if a.get("status") == 200 and a.get("json"):
                    aud.setdefault(numero, []).append({"id": idp, "rota": rota, "audiencias": a["json"]})
                    break
    if baixar and novos:
        baixar_pdfs(ctx, page, pdfpage, numero, base, novos)
    r["linhas"].extend(novos)


def resumo(numero, r, aud):
    print(f"\n===== {numero}")
    if r.get("avisos"):
        print("  avisos: " + "; ".join(r["avisos"]))
    for l in sorted(r.get("linhas", []), key=lambda x: x["data"])[-6:]:
        titulo = re.sub(r"\s+", " ", l["titulo"])[:110]
        print(f"  {l['data'][:10]} | {l['grau']} | {l['categoria'] or '-'} | {titulo}")
    for bl in aud.get(numero, []) if isinstance(aud.get(numero), list) else []:
        for a in bl.get("audiencias") or []:
            tipo = (a.get("tipo") or {}).get("descricao", "") if isinstance(a.get("tipo"), dict) else a.get("tipo", "")
            print(f"  AUDIÊNCIA: {str(a.get('dataInicio', ''))[:16].replace('T', ' ')} | {tipo} | {a.get('statusDescricao') or a.get('status') or ''}")


def main():
    args = sys.argv[1:]
    numeros = list(dict.fromkeys(m.group(1) for a in args for m in bp.RX.finditer(a)))
    if not numeros:
        print(__doc__); return
    baixar = "--baixar-decisoes" in args
    graus = GRAUS[:1] if "--so-1grau" in args else GRAUS
    if os.path.exists(TRAVA) and time.time() - os.path.getmtime(TRAVA) < 1800 and bp.pid_vivo(open(TRAVA).read().strip()):
        sys.exit("Já existe uma consulta rápida em andamento. Espere ela terminar (só uma por vez).")
    open(TRAVA, "w").write(str(os.getpid()))
    t0 = time.time()
    try:
        cfg = rp.ler_config()
        cpf = rp.cpf_do_config(cfg)
        login = rp.Login(cpf, rp.obter_senha(cpf), True)
        _orig = login.preencher_sso
        login.preencher_sso = lambda pg: bp.tentar_2fa(pg, login) or _orig(pg)
        estado = ler_estado()
        por_trt = {}
        for n in numeros:
            por_trt.setdefault(int(bp.RX.search(n).group(2)), []).append(n)
        res = {}
        aud = json.load(open(AUD, encoding="utf-8")) if os.path.exists(AUD) else {}
        for n in numeros:
            aud.pop(n, None)
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            ctx, page = rp.abrir_contexto(pw, cfg, True, accept_downloads=True)
            impressor = pdfpage = None
            if baixar:
                impressor = rp.abrir_impressor(pw)
                pdfpage = impressor.new_page()
            for trt, lista in sorted(por_trt.items()):
                # começa pelo grau que já está logado, para economizar um login
                ordem = sorted(graus, key=lambda g: 0 if estado.get(str(trt)) == g[0] else 1)
                for grau, rotulo in ordem:
                    try:
                        if not garantir_grau(page, login, trt, grau, estado):
                            for n in lista:
                                res.setdefault(n, {"linhas": [], "avisos": []})["avisos"].append(f"não entrei no {rotulo} do TRT{trt}")
                            continue
                        for n in lista:
                            try:
                                consultar_no_grau(ctx, page, pdfpage, n, trt, grau, rotulo, baixar, res, aud)
                            except Exception as e:
                                res.setdefault(n, {"linhas": [], "avisos": []})["avisos"].append(f"{rotulo}: {e.__class__.__name__}: {str(e)[:150]}")
                                rp.log(f"[RÁPIDA] {n} {rotulo}: ERRO\n{traceback.format_exc()[-600:]}")
                    except Exception as e:
                        rp.log(f"[RÁPIDA] TRT{trt} {grau}: ERRO {e}")
            if impressor:
                impressor.close()
            ctx.close()
        for n in numeros:
            r = res.setdefault(n, {"linhas": [], "avisos": []})
            r["linhas"].sort(key=lambda l: l["data"])
        os.makedirs(cm.SAIDA, exist_ok=True)
        json.dump(res, open(os.path.join(cm.SAIDA, "_ultima_consulta.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
        json.dump(aud, open(AUD, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
        for n in numeros:
            resumo(n, res[n], aud)
        print(f"\n{len(numeros)} processo(s) em {len(por_trt)} TRT(s) consultados em {time.time() - t0:.0f} s.")
    finally:
        try: os.remove(TRAVA)
        except Exception: pass


if __name__ == "__main__":
    main()
