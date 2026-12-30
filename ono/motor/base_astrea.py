# -*- coding: utf-8 -*-
"""
Leitura (SOMENTE LEITURA) da base do escritório no ASTREA: lista de processos e histórico
(andamentos) de cada processo. Usa a sessão salva da automação do Astrea
(C:\\Users\\<usuário>\\automacao-astrea\\perfil_chrome). Se a sessão cair, rode o login.py de lá.

Feito como "base" trocável: quando o escritório passar para o Infinitum, basta criar um
base_infinitum.py com as mesmas funções (listar_processos / historico).

Uso:
  py base_astrea.py --contar            (quantos processos por tribunal)
  py base_astrea.py --historico 0000000-00.2023.5.06.0000
"""
import json, os, re, sys, time
from pathlib import Path

PASTA_ASTREA = Path(os.environ["ONO_MOTOR"]) / "dados_locais" if os.environ.get("ONO_MOTOR") else Path(os.path.expanduser("~")) / "automacao-astrea"
PERFIL = PASTA_ASTREA / "perfil_astrea_ono"
URL = "https://astrea.net.br/"
API = "https://app.astrea.net.br/api/v2"
CACHE = Path(os.environ.get("ONO_MOTOR") or Path(__file__).resolve().parent.parent) / "dados_locais" / "astrea_processos.json"


class SessaoExpirada(Exception):
    pass


class Astrea:
    """Abre o navegador do ONO com a sessão do Astrea e expõe a API interna, só para leitura."""

    def __init__(self, pw, visivel=False):
        import navegador
        self.ctx, self.page = navegador.abrir(pw, PERFIL)
        self.auth = None
        self.user = None
        self._lotes = []
        self.ctx.on("request", self._req)      # em todas as abas: o login pode terminar em outra
        self.ctx.on("response", self._resp)

    def _req(self, req):
        if self.auth is None and req.url.startswith(API) and req.headers.get("authorization"):
            self.auth = req.headers["authorization"]
        m = re.search(r"userId=(\d+)", req.url)
        if m and not self.user:
            self.user = m.group(1)

    def _resp(self, resp):
        if "perses/api/lawsuits" in resp.url:
            try:
                self._lotes.append(resp.json())
            except Exception:
                pass

    def entrar(self, tela="#/main/folders"):
        self.page.goto(URL + tela)
        try:
            self.page.wait_for_load_state("networkidle", timeout=45000)
        except Exception:
            pass
        for _ in range(40):
            if self.auth and "#/main" in self.page.url:
                return
            self.page.wait_for_timeout(1000)
        raise SessaoExpirada("sessão do Astrea expirada — é preciso entrar de novo (login.py da automação do Astrea)")

    def get(self, caminho):
        r = self.ctx.request.get(API + caminho, headers={"authorization": self.auth})
        if r.status in (401, 403):
            raise SessaoExpirada(f"HTTP {r.status}")
        if not r.ok:
            raise RuntimeError(f"{caminho}: HTTP {r.status}")
        return r.json()

    def listar_processos(self, limite_s=180):
        """Todos os processos (a tela de Processos carrega todos, em lotes de 250)."""
        self._lotes.clear()
        self.entrar("#/main/folders")
        total, fim = None, time.time() + limite_s
        while time.time() < fim:
            vistos = sum(len(((l.get("result") or {}).get("hits") or {}).get("hits") or []) for l in self._lotes)
            if self._lotes and total is None:
                total = (((self._lotes[0].get("result") or {}).get("hits") or {}).get("total") or {}).get("value")
            if total is not None and vistos >= total:
                break
            self.page.wait_for_timeout(1500)   # e não sleep: é aqui que as respostas do site chegam
        procs = {}
        for l in self._lotes:
            for h in ((l.get("result") or {}).get("hits") or {}).get("hits") or []:
                s = h.get("_source") or {}
                if s.get("lawsuitNumber"):
                    procs[s["objectId"]] = {"case_id": s["objectId"], "numero": s["lawsuitNumber"].strip(),
                                            "cliente": s.get("customerName"), "titulo": s.get("title"),
                                            "situacao": s.get("lawsuitStatus"), "ultima_mov": s.get("lastMovement"),
                                            "instancia": s.get("instance"), "tipo": s.get("caseType")}
        lista = list(procs.values())
        CACHE.parent.mkdir(exist_ok=True)
        json.dump({"gerado_em": time.strftime("%Y-%m-%d %H:%M"), "total_astrea": total, "processos": lista},
                  open(CACHE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        return lista

    def historico(self, case_id, limite=60):
        """Andamentos do processo no Astrea (mais recentes primeiro): [{data, descricao, tipo}]."""
        if not self.auth:
            self.entrar("#/main/workspace")
        out, cursor = [], ""
        while len(out) < limite:
            q = f"/historical/{case_id}/resume?limit={min(50, limite - len(out))}" + (f"&cursor={cursor}" if cursor else "")
            j = self.get(q)
            hs = j.get("historicals") or []
            for h in hs:
                out.append({"data": (h.get("date") or "")[:19], "descricao": (h.get("description") or "").strip(),
                            "tipo": h.get("type"), "id": h.get("id")})
            cursor = j.get("cursor") or ""
            if not hs or not cursor:
                break
        return out

    def fechar(self):
        try:
            self.ctx.close()
        except Exception:
            pass


def sistema_do_numero(numero):
    """'TRT' (PJe da Justiça do Trabalho), 'EPROC:<TRIB>', ou outro rótulo (não coberto pelo robô)."""
    import tribunais_eproc as te
    m = te.RX_CNJ.search(numero or "")
    if not m:
        return "SEM NÚMERO"
    j, tr = m[4], m[5]
    if j == "5":
        return "TRT"
    t = te.tribunal_do_numero(numero)
    if t:
        return f"EPROC:{t}"
    return {"8": f"TJ {tr} (outro sistema)", "4": f"TRF {tr} (outro sistema)"}.get(j, f"Justiça {j}.{tr}")


def main():
    sys.path.insert(0, os.path.dirname(__file__))
    from playwright.sync_api import sync_playwright
    a = sys.argv[1:]
    with sync_playwright() as pw:
        ast = Astrea(pw)
        try:
            if "--contar" in a:
                procs = ast.listar_processos()
                from collections import Counter
                c = Counter(sistema_do_numero(p["numero"]) for p in procs)
                ativos = Counter(sistema_do_numero(p["numero"]) for p in procs if p["situacao"] == "Active")
                print(f"{len(procs)} processos no Astrea")
                for k, v in c.most_common():
                    print(f"  {k:<32} {v:>5}  (ativos: {ativos.get(k, 0)})")
            elif "--historico" in a:
                num = a[a.index("--historico") + 1]
                procs = json.load(open(CACHE, encoding="utf-8"))["processos"] if CACHE.exists() else ast.listar_processos()
                p = next((x for x in procs if x["numero"] == num), None)
                if not p:
                    print("processo não está no Astrea"); return
                ast.entrar("#/main/workspace")
                for h in ast.historico(p["case_id"], 15):
                    print(h["data"][:10], "|", h["tipo"], "|", h["descricao"][:120].replace("\n", " "))
        finally:
            ast.fechar()


if __name__ == "__main__":
    main()
