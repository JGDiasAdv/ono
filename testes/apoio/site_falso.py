"""Faz o papel do robô num site de mentira: abre o navegador do ONO, espera a pessoa entrar e baixa um PDF."""
import os, sys, tempfile, time
from playwright.sync_api import sync_playwright
sys.path.insert(0, sys.argv[1])
import navegador
url = sys.argv[2]
with sync_playwright() as pw:
    for volta in (1, 2):   # o robô às vezes fecha o navegador e abre outro na mesma execução
        ctx, page = navegador.abrir(pw, tempfile.mkdtemp(), accept_downloads=True)
        page.goto(url)
        print(f"volta {volta}: trabalhando", flush=True)
        page.wait_for_timeout(1500)
        print("[10:00:00]   >>> TRT-6: faça o login manualmente na janela do robô (aguardo até 3 minutos)...", flush=True)
        fim = time.time() + 40
        while time.time() < fim and "entrou" not in page.inner_text("#r"):
            page.wait_for_timeout(100)
        print("digitado: " + page.input_value("#u") + " | " + page.inner_text("#r"), flush=True)
        for _ in range(4):
            page.click("#nova"); page.wait_for_timeout(250)
        print(f"paginas: {len(ctx.pages)}", flush=True)
        with page.expect_download() as d:
            page.click("#pdf")
        print(f"baixado: {os.path.getsize(d.value.path())}", flush=True)
        ctx.close()
