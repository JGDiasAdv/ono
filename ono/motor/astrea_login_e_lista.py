# -*- coding: utf-8 -*-
"""Abre o Astrea na tela do ONO, espera você entrar e, NA MESMA sessão, lista todos os
processos para o cache (dados_locais/astrea_processos.json). Contorna a sessão
do Astrea que não persiste entre fechar/reabrir o navegador."""
import os, sys, time
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright
from base_astrea import Astrea, URL, sistema_do_numero

ESPERA = int(os.environ.get("ONO_ESPERA_ASTREA") or 900)

with sync_playwright() as pw:
    ast = Astrea(pw, visivel=True)
    for vez in range(3):   # a página inicial às vezes demora mais que o limite, e isso derrubava a carga inteira
        try:
            ast.page.goto(URL, wait_until="domcontentloaded", timeout=60000)
            break
        except Exception as e:
            if vez == 2:
                ast.fechar(); sys.exit(f"O site do Astrea não abriu ({type(e).__name__}). Tente de novo daqui a pouco.")
            ast.page.wait_for_timeout(3000)
    print(">> Faça o login do Astrea na tela do site. Estou aguardando (até 15 min)...", flush=True)
    for _ in range(ESPERA):
        if ast.auth:
            break
        ast.page.wait_for_timeout(1000)
    if not ast.auth:
        # sem usuário nem endereço completo: só o que falta para entender onde parou
        try:
            parada = any(p.locator("input[type=password]:visible").count() for p in ast.ctx.pages if not p.is_closed())
        except Exception:
            parada = False
        ast.fechar()
        sys.exit("O login do Astrea não foi feito: a tela de usuário e senha ficou parada. Clique em Carregar lista do Astrea, abra Ao vivo e entre com o seu login do Astrea." if parada
                 else "A tela de login do Astrea saiu, mas o ONO não recebeu a lista de processos. Tente de novo e, se repetir, avise quem cuida do ONO.")
    print(">> Login detectado. Listando processos...", flush=True)
    procs = ast.listar_processos()
    c = Counter(sistema_do_numero(p["numero"]) for p in procs)
    print(f"\n{len(procs)} processos no Astrea (cache salvo):")
    for k, v in c.most_common():
        print(f"  {k:<30} {v:>5}")
    ast.fechar()
