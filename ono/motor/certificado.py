# -*- coding: utf-8 -*-
"""
Login com certificado digital (token A3).

Configura o Chrome (política AutoSelectCertificateForUrls, só para este usuário do Windows) para escolher
SOZINHO o certificado do advogado nos sites *.jus.br — assim não aparece a janela de escolha de certificado,
que o robô não consegue clicar.

O PIN do token NÃO é guardado nem digitado pelo robô: quando o programa do token pedir, alguém digita.

Uso:
  py certificado.py            mostra o certificado encontrado e grava a configuração do Chrome
  py certificado.py --remover  apaga a configuração do Chrome feita por este arquivo
"""
import json, subprocess, sys, winreg

CHAVE = r"Software\Policies\Google\Chrome\AutoSelectCertificateForUrls"
RAIZ = winreg.HKEY_LOCAL_MACHINE
PADROES = ["https://[*.]jus.br"]


def certificados(cpf=""):
    """Certificados ICP-Brasil com chave privada do usuário atual. [(cn, emissor_cn, validade)]"""
    ps = ("Get-ChildItem Cert:\\CurrentUser\\My | Where-Object { $_.HasPrivateKey -and $_.NotAfter -gt (Get-Date) } | "
          "ForEach-Object { $_.GetNameInfo('SimpleName',$false) + '|' + $_.GetNameInfo('SimpleName',$true) + '|' + $_.NotAfter.ToString('dd/MM/yyyy') + '|' + $_.Issuer }")
    out = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True).stdout
    res = []
    for linha in out.splitlines():
        p = linha.strip().split("|", 3)
        if len(p) == 4 and "ICP-Brasil" in p[3]:
            res.append((p[0], p[1], p[2]))
    cpf = "".join(c for c in cpf if c.isdigit())
    if cpf:
        res = [r for r in res if cpf in r[0]] or res
    return res


def _valores():
    try:
        k = winreg.OpenKey(RAIZ, CHAVE)
    except FileNotFoundError:
        return {}
    v, i = {}, 0
    while True:
        try:
            n, d, _ = winreg.EnumValue(k, i)
        except OSError:
            break
        v[n] = d; i += 1
    winreg.CloseKey(k)
    return v


def configurar_chrome(cpf=""):
    """Grava a regra (no computador, HKLM) para o certificado do CPF. Devolve (cn, mudou).
    Se não for administrador, pede a confirmação do Windows (UAC) uma vez."""
    certs = certificados(cpf)
    if not certs:
        raise RuntimeError("Nenhum certificado ICP-Brasil válido encontrado. O token está conectado?")
    cn = certs[0][0]
    existentes = _valores()
    desejadas = [json.dumps({"pattern": p, "filter": {"SUBJECT": {"CN": cn}}}, ensure_ascii=False) for p in PADROES]
    # remove regras antigas deste robô (mesmo padrão) e regrava
    nossas = {n for n, d in existentes.items() if any(f'"{p}"' in str(d) for p in PADROES)}
    if {existentes[n] for n in nossas} == set(desejadas):
        return cn, False
    try:
        k = winreg.CreateKey(RAIZ, CHAVE)
    except PermissionError:
        return cn, _gravar_como_admin(cn)
    for n in nossas:
        winreg.DeleteValue(k, n)
    usados = set(existentes) - nossas
    i = 1
    for d in desejadas:
        while str(i) in usados:
            i += 1
        winreg.SetValueEx(k, str(i), 0, winreg.REG_SZ, d); usados.add(str(i))
    winreg.CloseKey(k)
    return cn, True


def _gravar_como_admin(cn):
    """Roda este arquivo como administrador (janela de confirmação do Windows) só para gravar a regra."""
    import ctypes, os, time
    args = f'"{os.path.abspath(__file__)}" --gravar "{cn}"'
    r = ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, args, None, 0)
    if r <= 32:
        raise RuntimeError("O Windows não autorizou a gravação (confirmação de administrador recusada).")
    for _ in range(60):
        time.sleep(1)
        if any(CN_OK(cn, d) for d in _valores().values()):
            return True
    raise RuntimeError("A configuração do certificado não foi gravada.")


def CN_OK(cn, d):
    return f'"CN": {json.dumps(cn, ensure_ascii=False)}' in str(d)


def remover():
    k = winreg.CreateKey(RAIZ, CHAVE)
    for n, d in _valores().items():
        if any(f'"{p}"' in str(d) for p in PADROES):
            winreg.DeleteValue(k, n)
    winreg.CloseKey(k)


def recarregar_politicas(ctx):
    """Pede ao Chrome (já aberto) que releia as políticas, sem precisar fechá-lo."""
    try:
        p = ctx.new_page()
        p.goto("chrome://policy", timeout=15000)
        p.wait_for_timeout(1000)
        b = p.locator("#reload-policies")
        if b.count():
            b.click(); p.wait_for_timeout(2000)
        ok = "AutoSelectCertificateForUrls" in (p.content() or "")
        p.close()
        return ok
    except Exception:
        return False


if __name__ == "__main__":
    if "--gravar" in sys.argv:  # chamada elevada
        cn = sys.argv[sys.argv.index("--gravar") + 1]
        k = winreg.CreateKey(RAIZ, CHAVE)
        for n, d in _valores().items():
            if any(f'"{p}"' in str(d) for p in PADROES):
                winreg.DeleteValue(k, n)
        usados = set(_valores())
        i = 1
        for p in PADROES:
            while str(i) in usados:
                i += 1
            winreg.SetValueEx(k, str(i), 0, winreg.REG_SZ, json.dumps({"pattern": p, "filter": {"SUBJECT": {"CN": cn}}}, ensure_ascii=False)); usados.add(str(i))
        winreg.CloseKey(k); sys.exit()
    if "--remover" in sys.argv:
        remover(); print("Configuração de certificado removida do Chrome."); sys.exit()
    sys.path.insert(0, __import__("os").path.dirname(__file__))
    import robo_pauta as rp
    cpf = rp.cpf_do_config(rp.ler_config())
    for c in certificados(cpf):
        print(f"Certificado: {c[0]}  (emitido por {c[1]}, válido até {c[2]})")
    cn, mudou = configurar_chrome(cpf)
    print(("Chrome configurado" if mudou else "Chrome já estava configurado") + f" para usar: {cn}")
