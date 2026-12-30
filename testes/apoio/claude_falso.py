#!/usr/bin/env python3
"""Claude de mentira: confere como foi chamado e responde conforme claude.json."""
import json, os, pathlib, sys
base = pathlib.Path(os.environ["ONO_DADOS"]); a = sys.argv[1:]
if a[:2] == ["auth", "status"]: sys.exit(0)
with open(base / "chamadas.jsonl", "a", encoding="utf-8") as f: f.write(json.dumps({"args": a, "cwd": os.getcwd()}) + "\n")
assert a[0] == "-p" and a[1].startswith("/ono ") and "dontAsk" in a and a[a.index("--tools") + 1] == "Read,Glob,Grep"
pasta = pathlib.Path(a[1][5:]); ped = json.load(open(pasta / "pedido.json", encoding="utf-8"))
cfg = json.load(open(base / "claude.json", encoding="utf-8"))
if cfg.get("sem_login"):
    print(json.dumps({"is_error": True, "result": "Not logged in · Please run /login"})); sys.exit(1)
r = {"formato": "ono-resposta/1", "id": ped["id"], "ressalva": "", "motivo": ""}
if ped["etapa"] == "localizar":
    r |= {"acao": "localizar", **cfg["localizar"]}
elif cfg.get("pesquisar") and ped["buscas_restantes"] > cfg.get("parar_em", 0):
    r |= {"acao": "pesquisar", "ordem": cfg["pesquisar"]}
else:
    n = ped["processos"][0]; ind = (pasta / "autos" / n / "indice.md").read_text(encoding="utf-8") if (pasta / "autos" / n).exists() else ""
    corpo = (pasta / "autos" / n / "0001.md").read_text(encoding="utf-8") if ind else ""
    r |= {"acao": "responder", "estado": "respondido", "documentos_lidos": ["0001.md"], "revisar_advogado": True,
          "resposta": cfg.get("resposta") or f"**Li** {ind.count('.md')} documentos.\n\n- {corpo[-60:].strip()}",
          "secoes": cfg.get("secoes", []), "linhas": cfg.get("linhas", []),
          "fontes": [{"processo": n, "documento": "Petição inicial", "id": "abc1", "data": "02/03/2024", "folha": "1"}]}
print(json.dumps({"is_error": False, "result": "Feito.\n```json\n" + json.dumps(r, ensure_ascii=False) + "\n```"}, ensure_ascii=False))
