"""1.5.1, segunda parte: o que o registro de 22/12/2026 mostrou (TJPE, 403, espera sem fim, config.ini travado, grau que faltou)."""
exec(open('/tmp/ono/n/p20.py').read().split("R, B =")[0])
R = '/tmp/ono_v1/ono/'
sub(R + 'motor/baixar_tjpe.py', [
    ("""                        setTimeout(()=>res(null), 5000);
                    }\"\"\")""", """                        setTimeout(()=>res(null), 5000);
                    })\"\"\")"""),
    ("def pedir(ctx, page, base, n):\n", '''def pedir(ctx, page, base, n):
    """Faz o pedido do PDF. Se a tela demorar demais, tenta mais uma vez e diz em que passo parou."""
    for vez in (1, 2):
        passo = ["abrir a pesquisa"]
        try:
            return _pedir(ctx, page, base, n, passo)
        except Exception as e:
            if page.is_closed(): raise
            for p in ctx.pages:   # a aba dos autos que ficou pelo caminho
                if p != page: p.close()
            if vez == 2: raise RuntimeError(f"o TJPE demorou demais ao {passo[0]}" if "Timeout" in e.__class__.__name__ else f"{passo[0]}: {e.__class__.__name__}") from e
            log(f"{n}: o TJPE demorou ao {passo[0]}; tentando mais uma vez")
            time.sleep(5)

def _pedir(ctx, page, base, n, passo):
'''),
    ("    link = page.locator(\"[id^='fPP:processosTable'] a\"", "    passo[0] = \"procurar o processo\"\n    link = page.locator(\"[id^='fPP:processosTable'] a\""),
    ("    with ctx.expect_page(timeout=40000) as pi:\n", "    passo[0] = \"abrir os autos\"\n    with ctx.expect_page(timeout=40000) as pi:\n"),
    ("    p2.locator(\"a[title='Download", "    passo[0] = \"pedir o download\"\n    p2.locator(\"a[title='Download"),
    ("f\"ERRO ao pedir: {e.__class__.__name__}\"", "f\"ERRO ao pedir: {e}\""),
])
sub(R + 'motor/robo_pauta.py', [
    ("class ForaDoAr(Exception):", '''class AcessoRecusado(Exception):
    """O site do tribunal respondeu 403 antes da tela de login. O ONO não disfarça quem é nem insiste: avisa e segue."""


def site_recusou(page, resp):
    if not resp or resp.status != 403:
        return False
    try:
        return page.locator("input:visible, #btnSsoPdpj").count() == 0
    except Exception:
        return False


class ForaDoAr(Exception):'''),
    ("        fora = 0\n", "        fora = recusou = 0\n"),
    ("            if st in (0, 404, 500, 502, 503, 504):\n                fora += 1\n", "            if st in (0, 404, 500, 502, 503, 504):\n                fora += 1\n            elif site_recusou(page, resp):\n                recusou += 1\n"),
    ("        if fora == 2:\n            raise ForaDoAr()", "        if recusou and fora + recusou == 2:\n            raise AcessoRecusado(f\"O site do TRT-{n} recusou o acesso do ONO antes da tela de login (erro 403)\")\n        if fora == 2:\n            raise ForaDoAr(f\"O PJe do TRT-{n} está fora do ar\")"),
    ("                except ForaDoAr:\n                    conf", '''                except AcessoRecusado as e:
                    conferencia.append({"trt": f"TRT-{n}", "situacao": "ACESSO RECUSADO", "qtd": None, "obs": f"{e}. Consulte a pauta deste TRT manualmente."})
                    log(f"TRT-{n}: o site recusou o acesso (403), pulando.")
                    continue
                except ForaDoAr:
                    conf'''),
])
sub(R + 'motor/baixar_processo.py', [
    ("        page.goto(f\"{base}/{grau}/login.seam\", wait_until=\"domcontentloaded\", timeout=60000)\n", '''        resp = page.goto(f"{base}/{grau}/login.seam", wait_until="domcontentloaded", timeout=60000)
        if rp.site_recusou(page, resp):
            log(f"  {grau}: o site recusou o acesso (403)")
            return False
'''),
    ("                    if not getattr(login, \"_aviso_2fa\", 0) or", "                    primeira = not getattr(login, \"_aviso_2fa\", 0)\n                    if primeira or"),
    ("                        limite = max(limite, time.time() + 180)\n", "                        if primeira: limite = max(limite, time.time() + 180)   # espera a pessoa uma vez só: não segura a fila\n"),
])
sub(R + 'motor/robo_eproc.py', [
    ("""                        aviso_manual = time.time()
                        fim = max(fim, time.time() + 180)
""", """                        if not aviso_manual: fim = max(fim, time.time() + 180)   # espera a pessoa uma vez só: não segura a fila
                        aviso_manual = time.time()
"""),
    ("""                            aviso_manual = time.time()
                            fim = max(fim, time.time() + 180)
""", """                            if not aviso_manual: fim = max(fim, time.time() + 180)
                            aviso_manual = time.time()
"""),
])
sub(R + 'motor/consulta_eproc.py', [
    ("                res[n][\"avisos\"].append(f\"{inst['nome']}: sem acesso ({motivo})\")\n", "                res[n][\"avisos\"].append(f\"{inst['nome']}: sem acesso ({motivo})\")\n                res[n].setdefault(\"graus_nao_lidos\", []).append(inst[\"nome\"])\n"),
])
sub(R + 'caminhos.py', [
    ("""    for tentativa in range(5):
        try:
            os.replace(tmp, arquivo)
            return
        except PermissionError:   # antivírus ou leitura no mesmo instante (Windows)
            if tentativa == 4:
                raise
            time.sleep(0.1)
""", "    trocar(tmp, arquivo)\n"),
    ("def gravar_json(", '''def trocar(tmp: Path, arquivo: Path) -> None:
    """Põe o arquivo novo no lugar do velho. No Windows, antivírus ou leitura no mesmo instante nega por um momento."""
    for tentativa in range(30):
        try:
            os.replace(tmp, arquivo)
            return
        except PermissionError:
            if tentativa == 29:
                raise
            time.sleep(0.1)


def gravar_json('''),
])
sub(R + 'configuracao.py', [
    ("""    tmp = K.CONFIG.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        f.write("; Configuração do ONO neste computador. NÃO envie este arquivo a ninguém.\\n; As senhas não ficam aqui.\\n\\n")
        cfg.write(f)
    os.replace(tmp, K.CONFIG)
""", """    with _gravando:   # a tela e a fila podem gravar ao mesmo tempo
        tmp = K.CONFIG.with_suffix(".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            f.write("; Configuração do ONO neste computador. NÃO envie este arquivo a ninguém.\\n; As senhas não ficam aqui.\\n\\n")
            cfg.write(f)
        K.trocar(tmp, K.CONFIG)
"""),
    ("def _gravar(cfg", "_gravando = threading.Lock()\n\n\ndef _gravar(cfg"),
])
sub(R + 'pedidos.py', [
    ("código|sem acesso|429|", "código|sem acesso|recusou|fora do ar|429|"),
    ("        r[\"pdfs\"] = list(", '''        faltou = list(dict.fromkeys(g for c in {c["processo"]: c for c in consultas}.values() for g in c.get("graus_nao_lidos") or []))
        if faltou:   # quem garante o aviso é o programa, não o texto do Claude
            r["ressalva"] = " ".join(t for t in (r.get("ressalva"), f"Consulta incompleta: não consegui ler {', '.join(faltou)}.") if t)
        r["pdfs"] = list('''),
])
sub(R + 'configuracao.py', [("import re\nfrom pathlib", "import re\nimport threading\nfrom pathlib")])
sub(R + 'pedidos.py', [
    ("{motivo or avisos or self._ultima(fim)}", "{self._limpo(motivo) or avisos or self._ultima(fim)}"),
    ("{st.get('erro') or self._ultima(fim)}", "{self._limpo(st.get('erro')) or self._ultima(fim)}"),
    ("    @staticmethod\n    def _ultima(", "    @staticmethod\n    def _limpo(erro) -> str:\n        return re.sub(r\"^(RuntimeError|AcessoRecusado|ForaDoAr): \", \"\", str(erro or \"\"))\n\n    @staticmethod\n    def _ultima("),
])
