"""Autos em Markdown: um arquivo por documento, um índice e a imagem das folhas que precisam ser conferidas.

O PDF continua sendo o original. Toda folha aparece no Markdown, com texto ou com o aviso do que faltou.
As folhas são lidas por outros processos, até seis juntos, conforme o computador (este mesmo arquivo, com --folhas): a janela não trava, e a folha que emperra
é deixada para trás com aviso, sem segurar o resto.
"""
from __future__ import annotations

import json
import os
import queue
import re
import subprocess
import sys
import threading
from pathlib import Path

LEITORES = max(1, min(6, (os.cpu_count() or 2) - 1))   # processos lendo folhas ao mesmo tempo, somando todos os navegadores. Medido: acima dos núcleos não há ganho
BLOCO = 10             # folhas por vez para cada leitor
PRAZO_FOLHA = 20       # segundos numa folha só antes de desistir dela
PRAZO_CURTO, MUITAS = 5, 3   # depois de três folhas emperradas no mesmo PDF, as outras têm menos tempo
FORMATO = 2            # muda quando o Markdown muda: conversão feita no formato antigo não é aproveitada
PRAZO_ABRIR = 180      # o PDF grande demora para abrir
_vagas = threading.BoundedSemaphore(LEITORES)
NUM = re.compile(r"\d[\d.]*,\d{2}")
MAX_IMAGENS = 600


def _tem_imagem_grande(folha) -> bool:
    import pypdfium2.raw as cru
    try:
        return any(min(x.get_px_size()) >= 500 for x in folha.get_objects(filter=[cru.FPDF_PAGEOBJ_IMAGE], max_depth=5))
    except Exception:   # noqa: BLE001 - na dúvida, conferir na imagem
        return True


def _limpar(t: str) -> str:
    return t.replace("\r\n", "\n").replace("\r", "\n").replace("\ufffe", "").replace("\x02", "")


def _folha(folha, reserva) -> tuple[str, list[str]]:
    """O texto e os avisos. O pdfium lê; o pypdf, muito mais lento e pesado, só entra na folha que ele não conseguir."""
    avisos = []
    try:
        try:
            letras = folha.get_textpage()
            try:
                t = _limpar(letras.get_text_range()).strip()
            finally:
                letras.close()
        except Exception:   # noqa: BLE001
            t = (reserva().extract_text() or "").strip()
    except Exception as e:   # noqa: BLE001
        return "", [f"NÃO CONVERTIDA ({type(e).__name__})"]
    if len(t) < 40:
        avisos.append("NÃO CONVERTIDA (sem texto)")
    if _tem_imagem_grande(folha):
        avisos.append("CONFERIR NA IMAGEM (escaneada ou com imagem)")
    if t and sum(c == "\ufffd" or (ord(c) < 32 and c not in "\n\t\r") for c in t) > len(t) * 0.01:
        avisos.append("TEXTO ESTRAGADO (conferir na imagem)")
    if len(NUM.findall(t)) >= 20:   # muitos valores: provável tabela
        avisos.append("TABELA (conferir colunas na imagem)")
    return t, avisos


def _colunas(folha) -> str:
    """A tabela com as colunas no lugar: cada trecho vai para a posição que ocupa na folha."""
    letras = folha.get_textpage()
    try:
        trechos = []
        for i in range(letras.count_rects()):
            e, baixo, d, cima = letras.get_rect(i)
            t = " ".join(_limpar(letras.get_text_bounded(e, baixo, d, cima)).split())
            if t:
                trechos.append(((baixo + cima) / 2, e, d, cima - baixo, t))
    finally:
        letras.close()
    if not trechos:
        return ""
    larguras = sorted((d - e) / len(t) for _, e, d, _, t in trechos)
    letra = max(larguras[len(larguras) // 2], 1.0)
    trechos.sort(key=lambda x: -x[0])
    linhas, atual = [], []
    for x in trechos:
        if atual and abs(atual[0][0] - x[0]) > max(atual[0][3], x[3]) * .5:
            linhas.append(atual)
            atual = []
        atual.append(x)
    linhas.append(atual)
    fora = []
    for l in linhas:
        texto = ""
        for _, e, _, _, t in sorted(l, key=lambda x: x[1]):
            texto = texto.ljust(max(int(e / letra), len(texto) + 2 if texto else 0)) + t
        fora.append(texto.rstrip())
    margem = min(len(x) - len(x.lstrip()) for x in fora)
    return "```\n" + "\n".join(x[margem:] for x in fora) + "\n```"


def ler_folhas(pdf: str, imagens: str) -> None:
    """O leitor, em outro processo. Recebe "início fim com-imagem" e devolve uma linha por parte pronta: texto, colunas, imagem e fim da folha."""
    import pypdfium2 as pdfium
    desenho, velho = pdfium.PdfDocument(pdf), []
    dizer = lambda **k: print(json.dumps(k), flush=True)  # noqa: E731

    def do_pypdf(n: int):
        if not velho:
            from pypdf import PdfReader
            velho.append(PdfReader(pdf))
        return velho[0].pages[n - 1]
    dizer(total=len(desenho))
    for linha in sys.stdin:
        ini, fim, com_imagem = map(int, linha.split())
        for n in range(ini, fim + 1):
            try:
                folha = desenho[n - 1]
            except Exception as e:   # noqa: BLE001
                dizer(n=n, t="", avisos=[f"NÃO CONVERTIDA ({type(e).__name__})"], fim=True)
                continue
            t, avisos = _folha(folha, lambda n=n: do_pypdf(n))
            dizer(n=n, t=t, avisos=avisos)
            if avisos and com_imagem:
                try:
                    os.makedirs(imagens, exist_ok=True)
                    destino = os.path.join(imagens, f"folha-{n:05d}.jpg")
                    folha.render(scale=1.8).to_pil().convert("L").save(destino + ".parcial", "JPEG", quality=70)
                    os.replace(destino + ".parcial", destino)
                    dizer(n=n, imagem=True)
                except Exception:   # noqa: BLE001 - sem imagem, o aviso manda conferir no PDF
                    pass
            if any(a.startswith("TABELA") for a in avisos):   # por último: se demorar demais, o texto e a imagem já foram
                try:
                    c = _colunas(folha)
                    if c:
                        dizer(n=n, t=c)
                except Exception:   # noqa: BLE001 - fica o texto corrido
                    pass
            folha.close()
            dizer(n=n, fim=True)
        dizer(bloco=True)


class _Leitor:
    """Um processo que lê folhas. Fala por linhas, com prazo para cada resposta."""

    def __init__(self, pdf: Path, imagens: Path):
        exe = sys.executable
        if os.name == "nt" and exe.lower().endswith("pythonw.exe"):
            exe = exe[:-5] + ".exe"
        self.p = subprocess.Popen([exe, "-u", str(Path(__file__).resolve()), "--folhas", str(pdf), str(imagens)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                  text=True, encoding="utf-8", env={**os.environ, "PYTHONUTF8": "1"}, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        self.falas: queue.Queue = queue.Queue()
        threading.Thread(target=self._ouvir, daemon=True).start()

    def _ouvir(self) -> None:
        for linha in self.p.stdout:
            self.falas.put(linha)
        self.falas.put("")

    def ouvir(self, prazo: float) -> dict | None:
        """None: passou do prazo ou o processo caiu."""
        try:
            linha = self.falas.get(timeout=prazo)
            return json.loads(linha) if linha else None
        except (queue.Empty, ValueError):
            return None

    def mandar(self, ini: int, fim: int, com_imagem: bool) -> bool:
        try:
            self.p.stdin.write(f"{ini} {fim} {int(com_imagem)}\n")
            self.p.stdin.flush()
            return True
        except (OSError, ValueError):
            return False

    def fechar(self) -> None:
        self.p.kill()
        self.p.wait()
        for canal in (self.p.stdin, self.p.stdout):
            try:
                canal.close()
            except OSError:
                pass


class Interrompida(Exception):
    """A pessoa cancelou o pedido no meio da conversão."""


def _ler_tudo(pdf: Path, imagens: Path, total: int, avisar, parou) -> dict[int, dict]:
    """{folha: {t, avisos, imagem}}. Folha que emperra ou derruba o leitor fica com aviso, e a leitura segue na próxima."""
    folhas: dict[int, dict] = {}
    blocos: queue.Queue = queue.Queue()
    for ini in range(1, total + 1, BLOCO):
        blocos.put((ini, min(total, ini + BLOCO - 1)))
    erros, trava, acabou, feitas = [], threading.Lock(), threading.Event(), [0]
    ruins = [0]

    def trabalhar() -> None:
        leitor = None
        try:
            while not acabou.is_set():
                try:
                    ini, fim = blocos.get_nowait()
                except queue.Empty:
                    return
                while ini <= fim and not acabou.is_set():
                    with _vagas:
                        if leitor is None:
                            leitor = _Leitor(pdf, imagens)
                            if not leitor.ouvir(PRAZO_ABRIR):
                                raise RuntimeError("não consegui abrir o PDF para ler as folhas")
                        com_imagem = feitas[0] < MAX_IMAGENS
                        vivo = leitor.mandar(ini, fim, com_imagem)
                        while vivo and not acabou.is_set():
                            d = leitor.ouvir(min(PRAZO_FOLHA, PRAZO_CURTO) if ruins[0] >= MUITAS else PRAZO_FOLHA)
                            if d is None:
                                vivo = False
                            elif d.get("bloco"):
                                ini = fim + 1
                                break
                            else:
                                f = folhas.setdefault(d["n"], {"t": "", "avisos": [], "imagem": False})
                                f.update({k: d[k] for k in ("t", "avisos", "imagem") if k in d})
                                if d.get("imagem"):
                                    with trava:
                                        feitas[0] += 1
                                if d.get("fim"):
                                    ini = d["n"] + 1
                        if not vivo:   # emperrou na folha "ini": fica o que já veio dela, e o leitor é trocado
                            leitor.fechar()
                            leitor = None
                            if ini <= fim and not acabou.is_set():
                                with trava:
                                    ruins[0] += 1
                                folhas.setdefault(ini, {"t": "", "avisos": ["NÃO CONVERTIDA (a folha demorou demais ou está estragada)"], "imagem": False})
                                ini += 1
        except Exception as e:   # noqa: BLE001 - quem chamou recebe o erro
            erros.append(e)
            acabou.set()
        finally:
            if leitor:
                leitor.fechar()
    quantos = max(1, min(LEITORES, (total + 19) // 20))   # processo pequeno: um leitor basta
    turma = [threading.Thread(target=trabalhar, daemon=True) for _ in range(quantos)]
    for t in turma:
        t.start()
    dito = 0
    while any(t.is_alive() for t in turma):
        turma[0].join(.3) if turma[0].is_alive() else threading.Event().wait(.3)
        if parou():
            acabou.set()
        if total > 40 and len(folhas) - dito >= 20:
            dito = len(folhas)
            avisar(f"Convertendo para Markdown: folha {dito} de {total}" + (f", com {quantos} conversores" if quantos > 1 else ""))
    if erros:
        raise erros[0]
    if parou():
        raise Interrompida()
    return folhas


RX_RODAPE = re.compile(r"\bID\.?\s*:?\s*([0-9a-f]{7})\s*-\s*P[áa]g", re.I)
RX_SUMARIO = re.compile(r"^\s*([0-9a-f]{7})\s+(\d\d/\d\d/\d{4}(?:\s+\d\d:\d\d)?)\s+(\S.*)$", re.M | re.I)
POR_PARTE = 20   # folhas por arquivo quando o PDF não diz onde começa cada documento


def separar(leitor, textos: dict[int, str] | None = None) -> list[dict]:
    """PDF que não foi montado pelo ONO: acha onde começa cada documento, pelos marcadores, pelo Id no rodapé ou, sem nada disso, em partes.
    textos: o que já foi lido de cada folha, para não ler de novo."""
    ler = lambda n: textos.get(n + 1, "") if textos is not None else leitor.pages[n].extract_text() or ""  # noqa: E731
    total, fim = len(leitor.pages), {}
    for n in range(max(0, total - 40), total):   # o sumário do PJe fica no fim: Id, data e nome de cada documento
        try:
            fim.update({m[1].lower(): (m[2], m[3].strip()) for m in RX_SUMARIO.finditer(ler(n))})
        except Exception:   # noqa: BLE001
            pass
    inicios: dict[int, dict] = {}

    def andar(itens):
        for x in itens:
            if isinstance(x, list):
                andar(x)
                continue
            try:
                n = leitor.get_destination_page_number(x)
            except Exception:   # noqa: BLE001 - marcador sem folha
                continue
            if n is not None and 0 <= n < total and n not in inicios:
                t = str(x.title or "Documento")
                ident = next((i for i in re.findall(r"\b[0-9a-f]{7}\b", t.lower()) if i in fim or re.search(r"[a-f]", i)), "")
                data = re.search(r"\d\d/\d\d/\d{4}|\d{4}-\d\d-\d\d", t)
                inicios[n] = {"titulo": t, "id_unico": ident, "data": data[0] if data else fim.get(ident, ("",))[0]}
    try:
        andar(leitor.outline)
    except Exception:   # noqa: BLE001 - marcadores estragados
        pass
    if len(inicios) < 2:
        inicios, antes = {}, None
        for n in range(total):
            try:
                m = RX_RODAPE.search(ler(n))
            except Exception:   # noqa: BLE001
                m = None
            ident = m[1].lower() if m else antes
            if ident != antes or n == 0:
                data, nome = fim.get(ident, ("", "Documento"))
                inicios[n] = {"titulo": nome, "id_unico": ident or "", "data": data}
            antes = ident
    if len(inicios) < 2:
        return [{"titulo": f"Folhas {i + 1} a {min(i + POR_PARTE, total)}", "fls_inicio": i + 1, "fls_fim": min(i + POR_PARTE, total)} for i in range(0, total, POR_PARTE)]
    ordem = sorted(inicios)
    docs = [{**inicios[n], "fls_inicio": n + 1, "fls_fim": (ordem[k + 1] if k + 1 < len(ordem) else total)} for k, n in enumerate(ordem)]
    return ([{"titulo": "Capa", "fls_inicio": 1, "fls_fim": ordem[0]}] if ordem[0] else []) + docs


def converter(pdf: Path, saida: Path, avisar=lambda m: None, parou=lambda: False) -> dict:
    """Gera saida/indice.md, saida/0001.md... e saida/imagens. Devolve o resumo. Se parou() disser que sim, levanta Interrompida."""
    import pypdfium2 as pdfium
    from pypdf import PdfReader
    saida.mkdir(parents=True, exist_ok=True)
    arq = pdf.with_name(pdf.stem + "_indice.json")
    ind = json.loads(arq.read_text(encoding="utf-8")) if arq.exists() else {}
    falhas = ind.get("falhas") or []
    desenho = pdfium.PdfDocument(str(pdf))
    total = len(desenho)
    desenho.close()
    folhas = _ler_tudo(pdf, saida / "imagens", total, avisar, parou)
    docs = ind.get("documentos") or separar(PdfReader(str(pdf)), {n: f["t"] for n, f in folhas.items()})
    linhas, cobertas, com_aviso = [], set(), 0
    for i, d in enumerate(docs, 1):
        nome, ini, fim = f"{i:04d}.md", d["fls_inicio"], min(d["fls_fim"], total)
        titulo = " ".join(str(d.get("titulo") or "Documento").replace("|", "/").split())
        ident, data = d.get("id_unico") or d.get("id_pje") or "", str(d.get("data") or "")[:16]
        corpo, marcas = [], []
        for n in range(ini, fim + 1):
            f = folhas.get(n) or {"t": "", "avisos": ["NÃO CONVERTIDA (folha não lida)"], "imagem": False}
            avisos = list(f["avisos"])
            cobertas.add(n)
            if avisos:
                com_aviso += 1
                avisos.append(f"imagens/folha-{n:05d}.jpg" if f["imagem"] else "imagem não gerada: conferir no PDF")
                marcas.append(f"{n}: {'; '.join(avisos)}")
            corpo.append(f"\n## Folha {n}" + (f" [{'; '.join(avisos)}]" if avisos else "") + f"\n\n{f['t']}\n")
        cab = f"# {titulo}\n\n- Id: {ident}\n- Data: {data}\n- Grau: {d.get('grau', '')}\n- Folhas: {ini} a {fim}\n"
        (saida / nome).write_text(cab + "".join(corpo), encoding="utf-8", errors="replace")
        linhas.append(f"| {nome} | {data} | {d.get('grau', '')} | {titulo} | {ident} | {ini}-{fim} | {' / '.join(marcas)} |")
    txt = [f"# Índice dos autos {pdf.stem}", "", "| Arquivo | Data | Grau | Documento | Id | Folhas | Avisos por folha |",
           "| --- | --- | --- | --- | --- | --- | --- |", *linhas]
    if falhas:
        txt += ["", "## Documentos que o ONO NÃO conseguiu baixar", ""] + [f"- {f.get('titulo')} (Id {f.get('id')}): {f.get('erro')}" for f in falhas]
    fora = sorted(set(range(1, total + 1)) - cobertas)
    if fora:
        txt += ["", f"Folhas do PDF fora da lista (normalmente o sumário no fim): {fora[0]} a {fora[-1]}, {len(fora)} folha(s)"]
    (saida / "indice.md").write_text("\n".join(txt) + "\n", encoding="utf-8")
    return {"documentos": len(docs), "folhas": total, "folhas_com_aviso": com_aviso, "nao_baixados": len(falhas)}


if __name__ == "__main__" and sys.argv[1:2] == ["--folhas"]:
    ler_folhas(sys.argv[2], sys.argv[3])
