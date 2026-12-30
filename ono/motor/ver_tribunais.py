# -*- coding: utf-8 -*-
"""Diz se o site de um tribunal está no ar, em manutenção ou fora do ar, olhando só a página de entrada. Nunca digita nada.

Usado de dois jeitos: por ono/tribunais.py (consulta simples, rápida) e como script, com o navegador do ONO, quando a consulta simples não
bastou. O site pode tratar os dois de forma diferente, e quem trabalha é o navegador.
Entrada do script: um JSON {id: [endereços]} na entrada padrão. Saída: um JSON {id: [estado, o que o site diz, como foi visto]}.
"""
import html, json, re, sys, time

# O aviso que conta é uma frase inteira dizendo que o sistema está parado agora. Item de menu ("Disponibilidade de Sistemas", "Manutenções
# programadas") e aviso de data futura não contam. "Em manutenção" só aparece quando o próprio site usa essa palavra; o resto é "fora do ar".
MANUTENCAO = re.compile(r"em manuten[çc][ãa]o|manuten[çc][ãa]o (programada|preventiva|corretiva|emergencial|do sistema|de sistemas|no sistema|nos sistemas)", re.I)
PARADO = re.compile(r"(site|sistemas?|servi[çc]os?|pje|eproc|portal|p[áa]gina)\b[^.!?]{0,80}?\b(indispon[íi]ve(l|is)|fora do ar|inoperantes?)|temporariamente (indispon[íi]ve(l|is)|fora do ar)", re.I)
FUTURO = re.compile(r"\b(ficar(á|ão|a)|estar(á|ão)|ser(á|ão)|haver(á|a)|passar(á|ão)|entrar(á|ão)|ocorrer(á|ão)|acontecer(á|ão)|a partir d[eo]|no pr[óo]ximo)(?!\w)", re.I)
OUTRA_HORA = re.compile(r"\b(quando|caso|sempre que|durante|certid(ão|ões)|hist[óo]rico|relat[óo]rio|consulte|conhe[çc]a|saiba)\b|\?$", re.I)   # fala de parada em geral, não de agora
VOLTA = re.compile(r"previs[ãa]o|retorn|restabelec|normaliza|voltar", re.I)
BLOCO = re.compile(r"(?i)</?(p|div|h[1-6]|li|ul|ol|br|hr|td|th|tr|table|section|article|header|footer|nav|main|title|button|a|center)\b[^>]*>")
ENTRADA = re.compile(r"type=[\"']?password|btnSsoPdpj|kc-login|<pje-|<app-|id=[\"']?(txtUsuario|username)", re.I)


def texto(pagina):
    t = re.sub(r"(?is)<(script|style|noscript|head)\b.*?</\1>|<!--.*?-->", " ", pagina)
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", t)).split())


def frases(pagina):
    """As frases da página, na ordem. Cada bloco é um pedaço: menu e aviso não se misturam."""
    t = re.sub(r"(?is)<(script|style|noscript)\b.*?</\1>|<!--.*?-->", " ", pagina)
    t = re.sub(r"(?i)</?(b|i|em|strong|span|font|u)\b[^>]*>", " ", t)   # destaque no meio da frase não a separa
    t = html.unescape(re.sub(r"<[^>]+>", " ", BLOCO.sub("\n", t)))
    r = []
    for linha in t.split("\n"):
        r += [" ".join(f.split()) for f in re.split(r"(?<=[.!?])\s+(?=[A-ZÁÉÍÓÚÂÊÔÃÕÇ])", linha.strip())]
    return [re.sub(r"\s+([.,;:!?])", r"\1", f) for f in r if f]


def aviso(pagina, parado=False):
    """(frase do aviso, se fala em manutenção), ou None. 'parado' diz que a própria resposta já foi de erro: aí a data no futuro não engana."""
    fs = frases(pagina)
    menu = lambda f: len(f.split()) < 5 and not re.search(r"em manuten", f, re.I) and not PARADO.search(f)  # noqa: E731 - "Manutenção programada" sozinho é item de menu
    bons = [i for i, f in enumerate(fs) if (MANUTENCAO.search(f) or PARADO.search(f)) and (parado or not (FUTURO.search(f) or OUTRA_HORA.search(f) or menu(f))) and len(f) < 600]
    if not bons:
        return None
    i = max(bons, key=lambda i: (len(fs[i].split()) > 6, bool(MANUTENCAO.search(fs[i])), -i))   # uma frase de verdade diz mais que um título
    t = fs[i]
    for f in fs[i + 1:i + 3]:   # "Previsão de retorno: ..." costuma vir logo depois
        if VOLTA.search(f) and len(t) + len(f) < 330:
            t = f"{t.rstrip()}{'' if t.rstrip()[-1] in '.!?:' else '.'} {f}"
            break
    return t[:330].strip(), any(MANUTENCAO.search(fs[k]) for k in bons)


def ler(status, endereco, pagina, cabecalhos=None):
    """(estado, o que o site diz).

    A ordem importa: tela de entrada que abriu quer dizer no ar, com aviso ou sem aviso; recusa (401, 403, 429) nunca vira manutenção,
    porque é a barreira do site e não diz se ele está parado; só então vale o aviso do próprio site e, por último, o número do erro."""
    if ENTRADA.search(pagina) and status < 400:
        return "ok", ""
    if (cabecalhos or {}).get("cf-mitigated") or status in (401, 403, 429):   # barreira contra robôs, não é queda
        return "recusa", f"o site recusou o acesso (erro {status})"
    a = aviso(pagina, status >= 400)
    if a:
        return "manutencao" if a[1] else "fora", a[0]
    if re.search("manutencao|maintenance", endereco, re.I):
        return "manutencao", "o site levou para uma página de manutenção"
    if status == 404 or status >= 500:
        return "fora", f"o site respondeu com o erro {status}"
    return "ok", ""


def melhor(lista):
    """O tribunal pode ter duas entradas: basta uma funcionar. Se nenhuma funciona, vale o aviso de manutenção."""
    for e in ("ok", "manutencao", "recusa", "sem-conferir", "fora"):
        for x in lista:
            if x[0] == e and (e != "fora" or not x[1].startswith("o site ") or all(y[1].startswith("o site ") for y in lista if y[0] == e)):   # o aviso do tribunal diz mais que o número do erro
                return x
    return "fora", "o site não respondeu"


PARADOS = ("manutencao", "fora")
DE_NOVO = 8   # segundos até olhar outra vez quem pareceu parado: um tropeço do site não pode segurar as pesquisas


def olhar(nav, enderecos):
    """(estado, o que o site diz, número do erro, quantos endereços abriu). O segundo endereço desempata quando o primeiro não abre."""
    achados, erros = [], []
    for e in enderecos:
        ctx = nav.new_context(locale="pt-BR")
        try:
            pg = ctx.new_page()
            resp = pg.goto(e, wait_until="domcontentloaded", timeout=20000)
            pg.wait_for_timeout(1500)
            if resp and resp.status >= 400:
                erros.append(resp.status)
            achados.append(ler(resp.status if resp else 200, pg.url, pg.content(), resp.headers if resp else {}))
        except Exception as x:
            achados.append(("sem-conferir", "o certificado do site não pôde ser conferido") if "ERR_CERT" in str(x) else ("fora", "o site não respondeu"))
        finally:
            ctx.close()
        if achados[-1][0] not in PARADOS:
            break
    return (*melhor(achados), erros[0] if erros else 0, len(achados))


def main():
    from playwright.sync_api import sync_playwright
    import navegador
    sites, r = json.loads(sys.stdin.read()), {}
    with sync_playwright() as pw:
        nav = navegador.abrir_para_conferir(pw, sys.argv[1] if len(sys.argv) > 1 else "")
        r = {i: olhar(nav, es) for i, es in sites.items()}
        parados = [i for i in r if r[i][0] in PARADOS]
        if parados:
            time.sleep(DE_NOVO)
            r.update({i: olhar(nav, sites[i]) for i in parados})
        nav.close()
    def como(i):
        _, _, erro, n = r[i]
        if i not in parados or r[i][0] not in PARADOS:
            return ""
        return f"O navegador do ONO abriu {'a entrada' if n == 1 else f'as {n} entradas'} do site duas vezes" + (f" e recebeu o erro {erro}" if erro else ", sem resposta" if r[i][1] == "o site não respondeu" else "")
    print(json.dumps({i: [*r[i][:2], como(i)] for i in r}, ensure_ascii=False))


if __name__ == "__main__":
    main()
