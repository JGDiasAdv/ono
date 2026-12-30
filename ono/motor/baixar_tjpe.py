# -*- coding: utf-8 -*-
"""Baixa os autos de processos do TJPE pelo botão "Download autos do processo" + Área de download, no 1º grau, no 2º grau e nas Turmas Recursais.
O PJe do TJPE não tem a API que o baixar_processo.py usa, então o caminho é a tela.
Procura primeiro onde o número costuma nascer e, se não achar, no outro grau. Se o 1º grau diz que o processo subiu, traz os dois.
Uso: py baixar_tjpe.py <pasta_destino> <numero> [<numero> ...]
Grava <pasta>\\<numero>.pdf, <numero>_movimentos.json (o que a linha do tempo mostra) e, quando há dois graus, <numero>-2g.pdf."""
import macros_ono as macro
import json, os, re, sys, time, traceback
import robo_pauta as rp, consulta_pje2 as c2

ONDE = {"1º grau": "1º grau", "2º grau": "2º grau e nas Turmas Recursais"}


def log(m): print(m, flush=True)

def esperar_livre(page):
    try: page.wait_for_selector("#modalStatusContainer", state="hidden", timeout=30000)
    except Exception: pass

GERANDO = re.compile("será gerado", re.I)   # "o documento solicitado será gerado..."

def pedir(ctx, page, base, n, alvo):
    """Pede o PDF e devolve (linha do tempo, tamanho do PDF se ele já veio, ou 0 se vai para a Área de download). Se a tela demorar demais, tenta mais uma vez e diz em que passo parou."""
    for vez in (1, 2):
        passo = ["abrir a pesquisa"]
        try:
            return _pedir(ctx, page, base, n, alvo, passo)
        except macro.BuscaEncerrada:
            raise
        except Exception as e:
            if page.is_closed(): raise
            for p in ctx.pages:   # a aba dos autos que ficou pelo caminho
                if p != page: p.close()
            if vez == 2: raise RuntimeError(f"o TJPE demorou demais ao {passo[0]}" if "Timeout" in e.__class__.__name__ else str(e) if type(e) is RuntimeError else f"{passo[0]}: {e.__class__.__name__}") from e
            log(f"{n}: o TJPE demorou ao {passo[0]}; tentando mais uma vez")
            time.sleep(5)

def _pedir(ctx, page, base, n, alvo, passo):
    m = c2.RX.search(n)
    page.goto(base + "/Processo/ConsultaProcesso/listView.seam", wait_until="domcontentloaded", timeout=45000)
    passo[0] = "procurar o processo"
    link = macro.buscar_pje(page, m)
    esperar_livre(page)
    passo[0] = "abrir os autos"
    p2 = macro.abrir_autos(ctx, page, link)
    passo[0] = "pedir o download"
    botao = p2.locator("a[title='Download autos do processo']").first
    botao.wait_for(state="attached", timeout=60000)
    try:
        itens = c2.ler_timeline(p2, 12)
    except Exception:   # a lista é um extra: sem ela, os autos vêm do mesmo jeito
        if p2.is_closed(): raise
        itens = []
    macro.clicar(botao)
    ok = p2.locator("input[value='DOWNLOAD' i], button:text-is('DOWNLOAD'), a:text-is('DOWNLOAD')").filter(visible=True).first
    ok.wait_for(timeout=15000)
    tamanho = macro.baixar_pdf(ok, alvo, 60, GERANDO)
    if p2 != page and not p2.is_closed(): p2.close()
    return itens, tamanho

def traz_o_numero(pdf, n):
    from pypdf import PdfReader
    try:
        ps = PdfReader(pdf).pages
        return any(re.sub(r"\D", "", n) in re.sub(r"\D", "", ps[i].extract_text() or "") for i in {0, 1, len(ps) - 1} if i < len(ps))
    except Exception: return False

def receber(page, pedidos, resultado):
    """Espera cada PDF ficar pronto na Área de download do grau em que foi pedido (cerca de 5 minutos no total)."""
    pend = list(pedidos)
    for _ in range(30):
        for base in dict.fromkeys(p["base"] for p in pend):
            page.goto(base + "/AreaDeDownload/listView.seam", wait_until="domcontentloaded", timeout=45000)
            page.wait_for_timeout(3000)
            for p in [p for p in pend if p["base"] == base]:
                n, chave = p["numero"], (p["numero"], p["grau"])
                linhas = page.get_by_role("row").filter(has_text=n)   # mais nova primeiro
                if linhas.count() == 0 or "100%" not in linhas.first.inner_text(): continue
                try:
                    dl = linhas.first.get_by_role("link", name=re.compile("download", re.I)).first
                    tamanho = macro.baixar_pdf(dl, p["alvo"])
                    resultado[chave] = "OK"; log(f"{n}: {p['grau']} baixado ({tamanho//1024} KB)")
                except Exception as e:
                    resultado[chave] = f"ERRO ao baixar: {e.__class__.__name__}: {(str(e).splitlines() or [''])[0][:200]}"
                    rp.log(f"[TJPE] {n}: {resultado[chave]}")
                pend.remove(p)
        if not pend: return
        time.sleep(10)
    for p in pend: resultado[p["numero"], p["grau"]] = "não ficou pronto a tempo"

def main():
    destino, numeros = sys.argv[1], [a for a in sys.argv[2:] if c2.RX.search(a)]
    os.makedirs(destino, exist_ok=True)
    cfg = rp.ler_config(); cpf = rp.cpf_do_config(cfg)
    login = rp.Login(cpf, rp.obter_senha(cpf), True)
    from playwright.sync_api import sync_playwright
    entrou, pedidos, resultado, final, encerrados = {}, [], {}, {}, set()
    with sync_playwright() as pw:
        ctx, page = rp.abrir_contexto(pw, cfg, True, accept_downloads=True)
        for n in numeros:
            r = {"numero": n, "achou": [], "linhas": [], "ausente": [], "mudo": [], "faltou": [], "erros": [], "avisos": []}
            final[n] = r
            for grau, base, lurl in c2.graus_do_numero(n):
                if r["achou"] and not (grau == "2º grau" and c2.subiu(r["linhas"])): continue
                if base not in entrou:
                    entrou[base] = c2.entrar(page, login, lurl, base)
                    if not entrou[base]:
                        log(f"TJPE {grau}: login não concluído" + (f": {login.motivo}" if getattr(login, "motivo", "") else ""))
                        if getattr(login, "senha_recusada", False): ctx.close(); return   # nada mais é tentado com essa senha
                if not entrou[base]:
                    r["faltou"].append(grau); r["erros"].append(f"não entrei no {grau}: login não concluído"); continue
                log(f"{n}: procurando no {ONDE[grau]}")
                alvo = os.path.join(destino, f"{n}{'-2g' if r['achou'] else ''}.pdf")
                try:
                    itens, tamanho = pedir(ctx, page, base, n, alvo)
                except macro.BuscaEncerrada as e:
                    r["mudo" if isinstance(e, macro.SemResposta) else "ausente"].append(grau); log(f"{n}: {grau}: {e}"); continue
                except Exception as e:
                    r["faltou"].append(grau); r["erros"].append(str(e)); log(f"{n}: {grau}: ERRO ao pedir: {e}\n{chr(10).join(traceback.format_exc().splitlines()[-6:])}"); continue
                r["linhas"] += c2.linhas_do_processo(n, "TJPE", itens, grau)
                if not itens: r["avisos"].append(f"{grau}: a lista de movimentações não abriu. O que houve no processo está nos documentos")
                r["achou"].append(grau)
                if tamanho and not traz_o_numero(alvo, n): r["avisos"].append(f"{grau}: não achei o número do processo dentro do PDF que o site entregou. Confira se os autos são deste processo")
                if tamanho: resultado[n, grau] = "OK"; log(f"{n}: {grau} baixado ({tamanho//1024} KB)")   # o site entregou na hora
                else: pedidos.append({"numero": n, "grau": grau, "base": base, "alvo": alvo}); log(f"{n}: pedido enviado ({grau})")
                time.sleep(2)
        receber(page, pedidos, resultado)
        ctx.close()
    for n, r in final.items():
        if not r["achou"]:
            if r["erros"]: fim = f"ERRO ao pedir: {r['erros'][0]}"
            else:
                encerrados.add(n)
                fim = (f"ERRO na pesquisa: O TJPE não respondeu à pesquisa no {' nem no '.join(ONDE[g] for g in r['mudo'])}. Isso não quer dizer que o processo não existe." if r["mudo"] else
                       f"ERRO na pesquisa: O processo não foi localizado no PJe do TJPE. Procurei no {' e no '.join(ONDE[g] for g in r['ausente'])}.")
        else:
            fim = resultado[n, r["achou"][0]]
            r["faltou"] += r["mudo"]
            for g in r["achou"][1:]:
                if resultado[n, g] != "OK": r["faltou"].append(g); r["avisos"].append(f"{g}: li as movimentações, mas os documentos não vieram ({resultado[n, g].removeprefix('ERRO ao baixar: ')})")
            if fim == "OK":
                if r["achou"] == ["1º grau"] and not r["faltou"]: r["avisos"].append("TJPE: li o 1º grau, e nele não há registro de recurso ao 2º grau" if r["linhas"] and "2º grau" not in r["ausente"] else "TJPE: só o 1º grau")
                dois = len(r["achou"]) > 1 and resultado[n, r["achou"][1]] == "OK"
                with open(os.path.join(destino, f"{n}_movimentos.json"), "w", encoding="utf-8") as f:
                    json.dump({"linhas": r["linhas"], "avisos": r["avisos"], "graus_nao_lidos": r["faltou"], "grau_do_pdf": r["achou"][0], "pdf_2g": f"{n}-2g.pdf" if dois else ""}, f, ensure_ascii=False, indent=1)
        if fim != "OK": rp.log(f"[TJPE] {n}: {fim[:300]}")
        log(f"RESULTADO {n}: {fim}")

    if len(numeros) == 1 and encerrados:
        raise SystemExit(4)  # pedido unitário da fila: não pesquisar de novo

if __name__ == "__main__":
    main()
