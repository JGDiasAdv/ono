f = '/tmp/ono_v1/testes/apoio/motor_falso.py'
s = open(f, encoding='utf-8').read()
def t(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a); s = s.replace(a, b)
t('''        return route.fulfill(status=302, headers={"location": "https://sso.cloud.pje.jus.br/auth"})
''', '''        return ir(route, "https://sso.cloud.pje.jus.br/auth")
''')
t('''        return route.fulfill(status=302, headers={"location": u.split("/", 3)[0] + "//" + u.split("/")[2] + f"/{m[1]}/painel"})
''', '''        return ir(route, u.split("/", 3)[0] + "//" + u.split("/")[2] + f"/{m[1]}/painel")
''')
t('''def rota(route):
''', '''def ir(route, destino):   # redirecionamento 302 não passa de novo por esta rota e sairia para o tribunal de verdade
    return route.fulfill(content_type="text/html", body=f"<script>location.replace({json.dumps(destino)})</script>")


def rota(route):
''')
t('''    ctx, page = abrir(pw, cfg, False, **extra)
''', '''    ctx, page = abrir(pw, cfg, False, proxy={"server": "http://127.0.0.1:9"}, **extra)   # o que escapar da rota morre aqui: teste não fala com tribunal
''')
open(f, 'w', encoding='utf-8').write(s)
