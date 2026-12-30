"""Roda o script verdadeiro do motor num navegador de verdade, com um PJe de mentira no lugar do tribunal.
O comportamento vem de pje.json, na pasta de dados do teste."""
import json, os, re, runpy, sys
motor, script = sys.argv[1], sys.argv[2]
sys.path.insert(0, motor)
import robo_pauta as rp
CFG = os.path.join(os.environ["ONO_DADOS"], "pje.json")
GRAU = os.path.join(os.environ["ONO_DADOS"], "grau" + os.environ.get("ONO_NAV", "1"))   # cada navegador tem os seus cookies
BLOQUEAR = os.path.join(os.environ["ONO_DADOS"], "bloquear")
abrir = rp.abrir_contexto


def ir(route, destino):   # redirecionamento 302 não passa de novo por esta rota e sairia para o tribunal de verdade
    return route.fulfill(content_type="text/html", body=f"<script>location.replace({json.dumps(destino)})</script>")


def rota(route):
    c = json.load(open(CFG, encoding="utf-8")); u = route.request.url
    if "/jus" and "jus.br" not in u: return route.continue_()
    if os.path.exists(BLOQUEAR):
        if "sso.cloud.pje" in u: return route.fulfill(content_type="text/html; charset=utf-8", body="<html><body>Nome de usuário ou senha inválida<form><input name=username><input type=password><button type=submit>Entrar</button></form></body></html>")
        if "/api/" in u: return route.fulfill(status=401, body="{}")
        return ir(route, "https://sso.cloud.pje.jus.br/auth")
    grau = "tst" if "pje.tst" in u else "segundograu" if os.path.exists(GRAU) else "primeirograu"
    m = re.search(r"/(primeirograu|segundograu|tst)/login\.seam", u)
    if m:
        open(GRAU, "w").close() if m[1] == "segundograu" else os.path.exists(GRAU) and os.remove(GRAU)
        return ir(route, u.split("/", 3)[0] + "//" + u.split("/")[2] + f"/{m[1]}/painel")
    js = lambda o, s=200: route.fulfill(status=s, content_type="application/json", body=json.dumps(o))
    if "dadosbasicos" in u: return js([{"id": 77}] if c["docs"].get(grau) else {}, 200 if c["docs"].get(grau) else 404)
    if "/timeline" in u:
        if grau in c.get("falha", []): return js({}, 500)
        return js(c["docs"][grau] + (c.get("movs", []) if "buscarMovimentos=true" in u and grau == "primeirograu" else []))
    if "/conteudo" in u:
        i = re.search(r"/documentos/id/(\d+)/", u)[1]
        c.setdefault("_baixados", []).append(i); json.dump(c, open(CFG, "w", encoding="utf-8"))
        return route.fulfill(content_type="text/html; charset=utf-8", body="<html><body><p>" + c["textos"].get(i, "Texto do documento " + i) + "</p></body></html>")
    if "/api/" in u: return js({})
    return route.fulfill(content_type="text/html", body="<html><body>PJe de teste</body></html>")


class Pedido:   # o atalho sem página não passa pela rota: força o caminho pela página
    def get(self, *a, **k): raise RuntimeError("sem rede no teste")


def abrir_falso(pw, cfg, visivel=None, **extra):
    ctx, page = abrir(pw, cfg, False, proxy={"server": "http://127.0.0.1:9"}, **extra)   # o que escapar da rota morre aqui: teste não fala com tribunal
    ctx.route("**/*", rota)
    class C:
        request = Pedido()
        def __getattr__(self, n): return getattr(ctx, n)
    esperar = page.wait_for_timeout
    page.wait_for_timeout = lambda ms: esperar(min(ms, 50))
    return C(), page


rp.abrir_contexto = abrir_falso
sys.argv = [script, *sys.argv[3:]]
runpy.run_path(os.path.join(motor, script), run_name="__main__")
