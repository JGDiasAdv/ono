# -*- coding: utf-8 -*-
"""
Consulta as audiências de um ou mais processos no PJe (1º grau e, se não estiver lá, 2º grau) e grava
o resultado em Processos completos\\_audiencias.json e numa planilha Audiências dos processos.xlsx.
Reaproveita o login e as funções do baixar_processo.py.

Uso:
  py consulta_audiencias.py 0000000-00.2026.5.01.0000 0000000-00.2026.5.02.0000
"""
import json, os, sys
import robo_pauta as rp
import baixar_processo as bp

SAIDA = os.path.join(bp.SAIDA, f"_audiencias{rp.SUFIXO}.json")

def consultar(page, login, numero):
    trt = int(bp.RX.search(numero).group(2))
    import consultar_movimentacoes as cm
    if not bp.entrar_primeiro(page, login, trt):
        return {"erro": "não entrei no 1º grau"}
    ids, resposta = cm.ids_do_processo(page, numero)
    segundo = {}
    if not ids:   # processo que começa no 2º grau (mandado de segurança, rescisória) ou que já subiu
        base = f"https://pje.trt{trt}.jus.br"
        if resposta in (202, *bp.PASSAGEIRO):
            return {"erro": f"1º grau: o tribunal não respondeu (HTTP {resposta})"}
        rp.log(f"{numero}: não está no 1º grau, procurando no 2º")
        if not bp.entrar_grau(page, login, base, "segundograu"):
            return {"erro": "não está no 1º grau, e não entrei no 2º grau"}
        ids, resposta = cm.ids_do_processo(page, numero)
        segundo = {"grau": "2º grau"}
        if not ids:
            rp.esquecer_grau(page, f"pje.trt{trt}.jus.br")
            return {"erro": f"o tribunal não respondeu no 2º grau (HTTP {resposta})" if resposta in (202, *bp.PASSAGEIRO) else "processo não encontrado no 1º nem no 2º grau (ou sem acesso)"}
    out = []
    for idp in ids:
        for rota in (f"/pje-comum-api/api/processos/id/{idp}/audiencias?status=M",
                     f"/pje-comum-api/api/processos/id/{idp}/audiencias"):
            a = bp.ler_api(page, rota)
            if a.get("status") == 200 and a.get("json"):
                out.append({"id": idp, "rota": rota, "audiencias": a["json"], **segundo})
                break
        else:
            if a.get("status") == 200 and isinstance(a.get("json"), (list, dict)):   # respondeu, e não há audiência: é resposta, não erro
                out.append({"id": idp, "audiencias": [], **segundo})
                continue
            out.append({"id": idp, "erro": f"HTTP {a.get('status')}: {str(a.get('json') or a.get('text'))[:200]}"})
    if segundo:
        rp.esquecer_grau(page, f"pje.trt{trt}.jus.br")   # a próxima consulta espera encontrar o 1º grau
    return out

def main():
    numeros = [m.group(1) for a in sys.argv[1:] for m in bp.RX.finditer(a)]
    if not numeros:
        print(__doc__); return
    cfg = rp.ler_config()
    cpf = rp.cpf_do_config(cfg)
    login = rp.Login(cpf, rp.obter_senha(cpf), True)
    _orig = login.preencher_sso
    login.preencher_sso = lambda pg: bp.tentar_2fa(pg, login) or _orig(pg)
    res = json.load(open(SAIDA, encoding="utf-8")) if os.path.exists(SAIDA) else {}
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        ctx, page = rp.abrir_contexto(pw, cfg, True)
        for n in numeros:
            try:
                res[n] = consultar(page, login, n)
            except Exception as e:
                res[n] = {"erro": f"{e.__class__.__name__}: {str(e)[:200]}"}
            json.dump(res, open(SAIDA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            print(n, "->", "ok" if isinstance(res[n], list) else res[n], flush=True)
        ctx.close()
    planilha(numeros, res)


def planilha(numeros, res):
    """Resumo legível: uma linha por audiência."""
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    wb = Workbook(); ws = wb.active; ws.title = "Audiências"
    cab = ["Processo", "Data e hora", "Tipo", "Situação", "Sala / órgão", "Observação"]
    ws.append(cab)
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor="1F4E79")
    for n in numeros:
        r = res.get(n)
        if not isinstance(r, list):
            ws.append([n, "", "", "", "", (r or {}).get("erro", "sem resposta")]); continue
        achou = False
        for bloco in r:
            for a in (bloco.get("audiencias") or []) if isinstance(bloco.get("audiencias"), list) else []:
                achou = True
                ws.append([n, str(a.get("dataInicio", ""))[:16].replace("T", " "),
                           (a.get("tipo") or {}).get("descricao", "") if isinstance(a.get("tipo"), dict) else str(a.get("tipo", "")),
                           a.get("statusDescricao") or a.get("status") or "",
                           (a.get("salaAudiencia") or {}).get("nome", "") if isinstance(a.get("salaAudiencia"), dict) else "",
                           ""])
            if bloco.get("erro"):
                ws.append([n, "", "", "", "", bloco["erro"]]); achou = True
        if not achou:
            ws.append([n, "", "", "", "", "nenhuma audiência encontrada"])
    for col, w in zip("ABCDEF", [28, 18, 34, 16, 40, 50]):
        ws.column_dimensions[col].width = w
    destino = os.path.join(bp.SAIDA, f"Audiências dos processos{rp.SUFIXO}.xlsx")
    wb.save(destino)
    print("Planilha:", destino)
    if os.name == "nt" and not os.environ.get("ROBO_NAO_ABRIR"):
        os.startfile(destino)

if __name__ == "__main__":
    main()
