def sub(f, a, b):
    s = open(f, encoding='utf-8', newline='').read(); assert s.count(a) == 1, a; open(f, 'w', encoding='utf-8', newline='').write(s.replace(a, b))
M = '/tmp/ono_v1/ono/motor/baixar_processo.py'
sub(M, '''                if login.senha_recusada or not''', '''                if login.senha_recusada or time.time() < getattr(login, "_sem_reenvio_ate", 0) or not''')
sub(M, '''        return False
    return login.garantir(page, trt) and''', '''        return False
    if getattr(login, "_senha_enviada", 0):   # a senha já foi uma vez e não entrou: daqui em diante só a pessoa digita
        login._sem_reenvio_ate = time.time() + 300
    return login.garantir(page, trt) and''')
F = '/tmp/ono_v1/testes/apoio/motor_falso.py'
sub(F, 'route.fulfill(content_type="text/html", body="<html><body>Nome', 'route.fulfill(content_type="text/html; charset=utf-8", body="<html><body>Nome')
