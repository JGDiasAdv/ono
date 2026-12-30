# -*- coding: utf-8 -*-
"""Abre o Astrea na tela do ONO, espera você entrar e, NA MESMA sessão, lista todos os
processos para o cache (dados_locais/astrea_processos.json). Contorna a sessão
do Astrea que não persiste entre fechar/reabrir o navegador."""
import os, sys, time
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright
from base_astrea import Astrea, URL, sistema_do_numero

with sync_playwright() as pw:
    ast = Astrea(pw, visivel=True)
    ast.page.goto(URL)
    print(">> Faça o login do Astrea na tela do site. Estou aguardando (até 6 min)...", flush=True)
    for _ in range(360):
        if ast.auth:
            break
        ast.page.wait_for_timeout(1000)
    if not ast.auth:
        ast.fechar(); sys.exit("Não detectei login (sem chamada autenticada à API). Rode de novo e conclua o login.")
    print(">> Login detectado. Listando processos...", flush=True)
    procs = ast.listar_processos()
    c = Counter(sistema_do_numero(p["numero"]) for p in procs)
    print(f"\n{len(procs)} processos no Astrea (cache salvo):")
    for k, v in c.most_common():
        print(f"  {k:<30} {v:>5}")
    ast.fechar()
