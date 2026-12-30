# -*- coding: utf-8 -*-
"""Lê o(s) QR Code(s) do autenticador (imagem copiada para a área de transferência, ou arquivo)
e guarda as chaves no Gerenciador de Credenciais do Windows. As chaves não são exibidas nem salvas em arquivo.

Aceita:
  - o QR de uma conta só (otpauth://), como o do PDPJ;
  - o QR de EXPORTAÇÃO do aplicativo (otpauth-migration://), com várias contas: PDPJ, eproc de cada
    tribunal, Projudi. Se o aplicativo dividir a exportação em vários QR, rode uma vez para cada QR
    (ou recorte todos juntos numa imagem só): o que já foi guardado é mantido.

Contas que não são de tribunal (e-mail, banco etc.) são ignoradas.
"""
import os, sys, subprocess
from urllib.parse import urlparse, parse_qs, unquote, quote
import robo_pauta as rp
import robo_totp
import tribunais_eproc as te

SERVICO_TOTP = robo_totp.SERVICO_TOTP


def garantir(mod, pacote):
    try:
        __import__(mod)
    except ImportError:
        subprocess.run([sys.executable, "-m", "pip", "install", pacote], check=False)


def _ler_com_pyzbar(arr_rgb):
    """Usa o zbar (pyzbar) SE estiver instalado: lê QR densos (exportação com muitas
    contas) que o detector do OpenCV não consegue decodificar. Opcional: sem pyzbar, devolve []."""
    try:
        from pyzbar.pyzbar import decode as _zbar_decode
    except Exception:
        return []
    try:
        res = _zbar_decode(arr_rgb)
    except Exception:
        return []
    return [d.data.decode("utf-8", "replace") for d in res if getattr(d, "data", None)]


def _detectores_cv2():
    import cv2
    dets = []
    try:
        dets.append(cv2.QRCodeDetectorAruco())  # mais robusto em QR densos (OpenCV >= 4.7)
    except Exception:
        pass
    dets.append(cv2.QRCodeDetector())
    return dets


def _ler_com_cv2(gray):
    """Tenta vários detectores e variantes da imagem no OpenCV.
    Devolve (lista_de_textos, achou_qr_mas_nao_decodificou)."""
    import cv2
    h, w = gray.shape[:2]
    pad = max(20, int(0.08 * max(h, w)))  # acrescenta zona de silêncio (margem branca), caso o recorte tenha ficado colado no QR
    bases = [gray, cv2.copyMakeBorder(gray, pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=255)]
    dets = _detectores_cv2()
    detectou = False
    for base in bases:
        for escala in (1, 2):
            g = base if escala == 1 else cv2.resize(base, None, fx=escala, fy=escala, interpolation=cv2.INTER_CUBIC)
            _, ot = cv2.threshold(g, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            for v in (g, ot):
                bgr = cv2.cvtColor(v, cv2.COLOR_GRAY2BGR)
                for det in dets:
                    try:
                        ok, txts, pts, _ = det.detectAndDecodeMulti(bgr)
                        achou = [t for t in txts if t] if ok else []
                        if achou:
                            return achou, True
                        if ok and pts is not None and len(pts) > 0:
                            detectou = True
                    except Exception:
                        pass
                    try:
                        t, pts, _ = det.detectAndDecode(bgr)
                        if t:
                            return [t], True
                        if pts is not None and len(pts) > 0:
                            detectou = True
                    except Exception:
                        pass
    return [], detectou


def ler_qrs():
    garantir("cv2", "opencv-python-headless"); garantir("numpy", "numpy"); garantir("PIL", "pillow")
    import cv2, numpy as np
    from PIL import ImageGrab, Image
    img = None
    arqs = [a for a in sys.argv[1:] if os.path.exists(a)]
    if arqs:
        img = Image.open(arqs[0])
    else:
        c = ImageGrab.grabclipboard()
        if isinstance(c, list) and c and os.path.exists(c[0]):
            img = Image.open(c[0])
        elif c is not None:
            img = c
    if img is None:
        sys.exit("Não encontrei imagem copiada. Com o QR Code na tela, aperte Windows+Shift+S, recorte o QR Code e rode de novo.")
    arr_rgb = np.array(img.convert("RGB"))
    gray = cv2.cvtColor(arr_rgb, cv2.COLOR_RGB2GRAY)
    textos = _ler_com_pyzbar(arr_rgb)   # zbar primeiro, se houver
    detectou = False
    if not textos:
        textos, detectou = _ler_com_cv2(gray)
    if not textos:
        if detectou:
            sys.exit("Achei o QR Code na imagem, mas ele tem contas demais para ser lido por aqui.\n"
                     "  No aplicativo autenticador, exporte MENOS contas por QR (umas 3 ou 4 por vez)\n"
                     "  e rode este passo uma vez para cada QR — o que já foi guardado é mantido.")
        sys.exit("Não consegui ler o QR Code. Tente um print maior e mais nítido, recortando só o QR Code com uma folga branca em volta.")
    return list(dict.fromkeys([t for t in textos if t]))


def _varint(b, i):
    r = s = 0
    while True:
        c = b[i]; i += 1
        r |= (c & 0x7F) << s; s += 7
        if c < 0x80: return r, i


def _campos(b):
    i, out = 0, []
    while i < len(b):
        k, i = _varint(b, i); f, t = k >> 3, k & 7
        if t == 0: v, i = _varint(b, i)
        elif t == 2:
            n, i = _varint(b, i); v = b[i:i + n]; i += n
        elif t == 5: v = b[i:i + 4]; i += 4
        elif t == 1: v = b[i:i + 8]; i += 8
        else: raise ValueError("formato desconhecido")
        out.append((f, v))
    return out


def de_migracao(uri):
    """QR de exportação (otpauth-migration, Google Authenticator e compatíveis) -> lista de (emissor, nome, uri otpauth)."""
    import base64
    dado = parse_qs(urlparse(uri).query).get("data", [""])[0]
    raw = base64.b64decode(unquote(dado) + "===")
    contas = []
    for f, v in _campos(raw):
        if f != 1: continue
        c = dict(_campos(v))
        segredo = base64.b32encode(c.get(1, b"")).decode().rstrip("=")
        nome = c.get(2, b"").decode("utf-8", "replace"); emissor = c.get(3, b"").decode("utf-8", "replace")
        dig = {1: 6, 2: 8}.get(c.get(5, 1), 6); alg = {1: "SHA1", 2: "SHA256", 3: "SHA512"}.get(c.get(4, 1), "SHA1")
        contas.append((emissor, nome, f"otpauth://totp/{quote(emissor + ':' + nome)}?secret={segredo}&issuer={quote(emissor)}&digits={dig}&algorithm={alg}&period=30"))
    return contas


def de_otpauth(txt):
    q = parse_qs(urlparse(txt).query)
    rotulo = unquote(urlparse(txt).path.lstrip("/"))
    emissor = (q.get("issuer") or [""])[0]
    nome = rotulo.split(":", 1)[1] if ":" in rotulo else rotulo
    if not emissor and ":" in rotulo:
        emissor = rotulo.split(":", 1)[0]
    return (emissor, nome, txt)


def eh_pdpj(rotulo):
    t = rotulo.lower()
    return ("pdpj" in t or "pje" in t) and "eproc" not in t and "projudi" not in t


def parece_tribunal(rotulo):
    t = rotulo.lower()
    return any(k in t for k in ("eproc", "projudi", "jus", "tribunal", "justi", "sso")) or te.tribunal_pelo_rotulo(rotulo)


VALIDAS = set(te.TRIBUNAIS) | {i[0] for i in te.INSTANCIAS} | {"PROJUDI"}


def perguntar_chave(rotulo, uri):
    print(f"\n  Não sei de qual tribunal é a conta '{rotulo}'.")
    print(f"  Código dela AGORA: {robo_totp.codigo_atual(uri)}  -> compare com o aplicativo para saber qual é.")
    print("  Tribunais: " + ", ".join(te.TRIBUNAIS) + ", PROJUDI")
    print("  (se o 2º grau tiver autenticador separado, use por ex. TJMG-2G)")
    while True:
        r = input("  De qual tribunal é? (Enter = ignorar esta conta): ").strip().upper()
        if not r:
            return None
        if r in VALIDAS:
            return r
        print("  Não reconheci. Digite um dos tribunais da lista.")


def main():
    cfg = rp.ler_config()
    cpf = rp.cpf_do_config(cfg)
    contas = []
    for txt in ler_qrs():
        if txt.startswith("otpauth-migration://"):
            contas += de_migracao(txt)
        elif txt.startswith("otpauth://"):
            contas.append(de_otpauth(txt))
        else:
            tipo = txt.split("://")[0] + "://" if "://" in txt else ("texto com " + str(len(txt)) + " caracteres")
            print(f"  QR ignorado: não é de autenticador (tipo {tipo}; o conteúdo não foi exibido).")
    if not contas:
        sys.exit("Nenhuma conta de autenticador encontrada no(s) QR Code(s).")
    import keyring
    print(f"\nContas encontradas: {len(contas)}")
    guardadas, ignoradas, usadas = [], [], {}
    for emissor, nome, uri in contas:
        rotulo = f"{emissor or '-'} / {nome or '-'}"
        if not (parse_qs(urlparse(uri).query).get("secret") or [""])[0]:
            ignoradas.append(rotulo + " (sem chave)"); continue
        if eh_pdpj(rotulo):
            keyring.set_password(SERVICO_TOTP, cpf, uri)
            guardadas.append(("PDPJ", rotulo, uri)); continue
        if not parece_tribunal(rotulo):
            ignoradas.append(rotulo); continue
        chave = te.tribunal_pelo_rotulo(rotulo)
        if chave and chave in usadas:
            print(f"\n  Já há outra conta do {chave} neste QR ('{usadas[chave]}').")
            chave = None
        if not chave:
            chave = perguntar_chave(rotulo, uri)
        if not chave:
            ignoradas.append(rotulo); continue
        robo_totp.guardar_conta(cpf, chave, uri)
        usadas[chave] = rotulo
        guardadas.append((chave, rotulo, uri))
    print("\n================ RESULTADO ================")
    for chave, rotulo, uri in guardadas:
        print(f"  GUARDADO  {chave:<10} '{rotulo}'  código agora: {robo_totp.codigo_atual(uri)}")
    for r in ignoradas:
        print(f"  ignorada  '{r}' (não é de tribunal)")
    todas = robo_totp.chaves_guardadas(cpf)
    faltam = [t for t in te.TRIBUNAIS if t not in todas and not any(k.startswith(t + "-") for k in todas)]
    print(f"\n  Autenticadores eproc/Projudi neste computador: {', '.join(todas) or 'nenhum'}")
    if faltam:
        print(f"  Ainda sem autenticador: {', '.join(faltam)} (se o aplicativo dividiu a exportação em vários QR, rode de novo com o próximo)")
    print("\n  Confira se os códigos acima batem com os do aplicativo neste momento.")
    print("  Depois APAGUE o print do QR Code e esvazie a área de transferência (copie qualquer texto).")


if __name__ == "__main__":
    main()
