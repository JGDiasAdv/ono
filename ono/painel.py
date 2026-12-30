"""Servidor da janela (só neste computador) e abertura do programa."""
from __future__ import annotations

import base64
import json
import os
import secrets
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

from . import __version__
from . import andamentos
from . import autenticador as A
from . import caminhos as K
from . import claude
from . import levar
from . import configuracao as C
from .motor_exec import Motores
from . import recebidos
from .pedidos import Fila, leitura_para
from .rotinas import Rotinas
from .tribunais import Tribunais, largar
from .avisos import Avisos
from .janela import Janela, avisar as _avisar

PORTA = int(os.environ.get("ONO_PORTA") or 38931)
TIPOS = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8",
         ".svg": "image/svg+xml", ".ico": "image/x-icon", ".png": "image/png", ".woff2": "font/woff2", ".ttf": "font/ttf"}
MAX_CORPO = 25_000_000


class Servidor(ThreadingHTTPServer):
    """No Windows, a opção de fábrica do Python deixa dois programas atenderem na mesma porta. Em 23/12/2026 dois ONOs abriram juntos assim,
    cada um com os seus navegadores nas mesmas pastas, e as pesquisas falharam."""
    allow_reuse_address = os.name != "nt"

    def server_bind(self):
        if os.name == "nt":
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


class Painel:
    def __init__(self):
        self.motores = Motores()
        self.motor = self.motores.lista[0]
        self.tribunais = Tribunais(self.motores.vivo)
        self.fila = Fila(self.motores, self.tribunais)
        self.rotinas = Rotinas(self.motores, self.tribunais, self.fila.uso)
        self.avisos = self.fila.avisos = Avisos(self.tribunais.sites, self.fila.tribunais_usados, self.motores.vivo)
        self.chave = secrets.token_urlsafe(24)   # só a página aberta por este programa conhece
        self.claude = {"instalado": None, "login": None}
        self.inicio, self.batida, self.janela = time.time(), time.time(), 0.0   # janela: quando a tela falou com o programa pela última vez
        self.encerrar = False   # a pessoa mandou fechar o programa
        self.tela: Janela | None = None   # a janela própria; nos testes e no modo sem janela pode não haver

    def conferir_claude(self) -> None:
        self.claude = claude.situacao()

    def estado(self) -> dict:
        import tribunais_eproc as te
        d = K.ler_json(K.DADOS_MOTOR / "astrea_processos.json") or {}
        return {"versao": __version__, "situacao": C.situacao(), "acessos": C.acessos(), "senhas": C.ver_senhas(), "vivo": self.motores.vivo.ver(), "config": C.ler(), "claude": self.claude,
                "astrea": {"em": d.get("gerado_em"), "total": len(d.get("processos") or [])},
                "pedidos": self.fila.lista(), "rotinas": self.rotinas.lista[:30], "tribunais": {**self.tribunais.ver(), "avisos": self.avisos.ver(), "uso": self.fila.ver_uso()}, "lotes": self.fila.lotes(),
                "agora": self.motores.estado(self.fila.agora),
                "listas": {"eproc": te.TRIBUNAIS, "trts": C.TRTS, "pjes": C.pjes(), "pje2": C.PJE2, "destinos": A.destinos()}}

    # -------------------------------------------------------------- ações da tela
    DA_SENHA = ("acesso", "senha-extra", "senhas-tentar", "liberar", "importar", "qr", "qr-atribuir", "chave", "acessos-trazer")

    def acao(self, nome: str, d: dict):
        r = self._acao(nome, d)
        if nome in self.DA_SENHA:   # o que parou por falta de senha volta à fila sem a pessoa procurar cada pedido
            self.fila.retomar_da_senha(str(d.get("tribunal") or d.get("login") or ""))
        return r

    def _acao(self, nome: str, d: dict):   # noqa: C901
        if nome == "vestir":   # a tela diz o tema, e a janela veste o ícone e a cor dele
            if self.tela:
                self.tela.vestir(str(d.get("tema") or ""), str(d.get("fundo") or ""))
        elif nome == "abriu":   # a janela acabou de abrir, com o programa novo ou já trabalhando em segundo plano
            return {"retomados": self.fila.ao_abrir()}
        elif nome == "encerrar":
            self.encerrar = self.fila.parando = self.rotinas.parando = True   # termina o que está rodando; a fila fica guardada para a próxima abertura
        elif nome == "config":
            C.salvar(d)
            self.motores.pje_max = C.ler()["pje_juntos"]
        elif nome == "acesso":
            C.guardar_acesso(str(d.get("tribunal") or ""), str(d.get("usuario") or ""), str(d.get("senha") or ""))
        elif nome == "acesso-apagar":
            C.apagar_do_tribunal(str(d.get("tribunal") or ""))
        elif nome in ("senha-extra", "senha-extra-apagar", "senhas-tentar"):
            if nome == "senhas-tentar":
                C.tentar_de_novo(str(d.get("login") or ""))
            elif nome == "senha-extra":
                C.guardar_extra(int(d.get("n") or 0), str(d.get("senha") or ""))
            else:
                C.apagar_extra(int(d.get("n") or 0))
        elif nome == "importar":
            C.importar()
        elif nome == "liberar":
            C.liberar_login()
        elif nome == "apagar-acesso":
            if self.motores.rodando():
                raise ValueError("Espere a pesquisa em andamento terminar.")
            C.apagar_acesso()
        elif nome == "acessos-levar":
            return {"arquivo": levar.exportar(str(d.get("senha") or ""), str(d.get("outra") or "")).name}
        elif nome == "acessos-trazer":
            if self.motores.rodando():
                raise ValueError("Espere a pesquisa em andamento terminar.")
            r = levar.importar(str(d.get("arquivo") or ""), str(d.get("senha") or ""))
            self.motores.pje_max = C.ler()["pje_juntos"]
            return r
        elif nome == "qr":
            try:
                img = base64.b64decode(str(d.get("imagem") or "").split(",")[-1], validate=True)
            except ValueError:
                raise ValueError("Não consegui receber a imagem.") from None
            return A.receber_imagem(img)
        elif nome == "qr-atribuir":
            return A.atribuir(str(d.get("id") or ""), str(d.get("tribunal") or ""))
        elif nome == "chave":
            t = str(d.get("tribunal") or "")
            return A.receber_chave(str(d.get("chave") or ""), "PDPJ" if t in C.pjes() else t)   # todo PJe usa o mesmo autenticador
        elif nome == "codigos":
            return {"codigos": A.codigos()}
        elif nome == "claude":
            self.conferir_claude()
        elif nome == "claude-login":
            claude.abrir_login()
        elif nome == "pedido":
            s = C.situacao()
            if not s["pronto"] and not d.get("pdf"):
                raise ValueError("Guarde primeiro o CPF e a senha em Acessos.")
            return {"id": self.fila.criar(d.get("busca"), d.get("pergunta"), pdf=str(d.get("pdf") or ""), **leitura_para(d.get("pergunta")))["id"]}
        elif nome == "usar-pdf":
            self.fila.usar_pdf(str(d.get("id")), str(d.get("pdf") or ""))
        elif nome == "escolher":
            self.fila.escolher(str(d.get("id")), d["processos"] if isinstance(d.get("processos"), list) else str(d.get("processo")))
        elif nome == "outros":
            return {"id": self.fila.outros(str(d.get("id")))}
        elif nome == "parar-de-tentar":
            self.fila.parar_de_tentar(str(d.get("id")))
        elif nome == "linha":
            self.fila.corrigir_linha(str(d.get("id")), str(d.get("processo")), str(d.get("situacao")))
        elif nome == "cancelar":
            self.fila.cancelar(str(d.get("id")))
        elif nome == "repetir":
            self.fila.repetir(str(d.get("id")))
        elif nome == "aprofundar":
            self.fila.aprofundar(str(d.get("id")))
        elif nome == "assim-mesmo":
            self.fila.assim_mesmo(str(d.get("id")))
        elif nome == "tribunais":
            self.tribunais.tudo()
        elif nome == "avisos":
            self.avisos.pedir()
        elif nome == "aviso-site":   # só endereço oficial que a pesquisa guardou
            i = int(d.get("n") or 0)
            l = self.avisos.ver()["lista"]
            if not 0 <= i < len(l):
                raise ValueError("Esse aviso não está mais na lista.")
            webbrowser.open(l[i]["endereco"])
        elif nome in ("lote-cancelar", "lote-repetir"):
            self.fila.lote_todo(str(d.get("id") or ""), nome == "lote-repetir")
        elif nome == "tribunal-abre":
            self.tribunais.liberar(str(d.get("id") or ""))
        elif nome == "tribunal-site":   # no navegador comum da pessoa, para ela ver com os próprios olhos
            webbrowser.open(self.tribunais.endereco(str(d.get("id") or "")))
        elif nome == "dispensar":
            self.fila.dispensar(str(d.get("id")))
        elif nome == "rotina":
            self.rotinas.pedir(str(d.get("nome")), d)
        elif nome == "rotina-cancelar":
            self.rotinas.cancelar(str(d.get("id")))
        elif nome == "pasta":
            return {"pasta": self.escolher_pasta()}
        elif nome == "tela":
            # Só quando o robô está esperando a pessoa: um clique no meio do trabalho dele atrapalharia a consulta.
            motor = self.navegador(d.get("nav"))
            if not motor.precisa or d.get("tipo") not in ("clique", "rolar", "texto", "tecla"):
                raise ValueError("O ONO está usando a página agora.")
            motor.tela.mandar(d)
        elif nome == "abrir":
            self.abrir(str(d.get("arquivo") or ""))
        elif nome == "baixar":
            return {"arquivo": str(self.baixar(str(d.get("arquivo") or "")))}
        else:
            return None
        return {}

    def navegador(self, n):
        n = str(n or "1")
        return next((m for m in self.motores.lista if str(m.n) == n), self.motor)

    def mostrar(self) -> bool:
        """Outra pessoa clicou no atalho com o ONO já aberto: a janela dele aparece."""
        if self.tela is None or self.encerrar:
            return False
        self.tela.mostrar()
        return True

    def escolher_pasta(self) -> str:
        pasta = self.tela.escolher_pasta() if self.tela else None
        if pasta is not None:
            return pasta
        codigo = ("import sys,tkinter as t;from tkinter import filedialog as f;sys.stdout.reconfigure(encoding='utf-8');"
                  "r=t.Tk();r.withdraw();r.attributes('-topmost',True);print(f.askdirectory(title='Escolha a pasta'))")
        try:
            r = subprocess.run([self.motor.comando("x", [])[0], "-c", codigo], capture_output=True, text=True, encoding="utf-8",
                               timeout=300, creationflags=K.SEM_JANELA)
        except (OSError, subprocess.TimeoutExpired):
            return ""
        return str(Path(r.stdout.strip())) if r.returncode == 0 and r.stdout.strip() else ""

    def _do_ono(self, arquivo: str) -> Path:
        """Só PDF, planilha ou pasta que o próprio ONO produziu."""
        alvo = Path(arquivo).resolve()
        cfg = C.ler()
        raizes = [Path(cfg["pasta_processos"]).resolve(), Path(cfg["pasta_pautas"]).resolve(), K.MOTOR.resolve() / "Movimentacoes", K.MOTOR.resolve() / "Novidades"]
        if not any(alvo == r or r in alvo.parents for r in raizes) or not (alvo.is_dir() or alvo.suffix.lower() in (".pdf", ".xlsx")):
            raise ValueError("Esse arquivo não é do ONO.")
        if not alvo.exists():
            raise ValueError("O arquivo não está mais lá.")
        return alvo

    def baixar(self, arquivo: str) -> Path:
        """Põe uma cópia na pasta Downloads, sem nunca trocar um arquivo que já esteja lá."""
        alvo, pasta = self._do_ono(arquivo), K.downloads()
        if not alvo.is_file():
            raise ValueError("Esse arquivo não é do ONO.")
        pasta.mkdir(parents=True, exist_ok=True)
        n, destino, s = 1, pasta / alvo.name, alvo.stat()
        while destino.exists():
            d = destino.stat()
            if d.st_size == s.st_size and abs(d.st_mtime - s.st_mtime) < 2:   # já baixado: é o mesmo arquivo
                return destino
            n += 1
            destino = pasta / f"{alvo.stem} ({n}){alvo.suffix}"
        shutil.copy2(alvo, destino)
        return destino

    def abrir(self, arquivo: str) -> None:
        alvo = self._do_ono(arquivo)
        if os.name == "nt":
            os.startfile(str(alvo))   # noqa: S606

    def ocupado(self) -> bool:
        return self.fila.ocupada() or self.rotinas.ocupada()

    def ligar(self) -> None:
        self.fila.ligar()
        self.rotinas.ligar()
        self.tribunais.ligar()
        self.avisos.ligar()

    def continua(self, sem_janela: bool) -> bool:
        """O programa segue aberto? Fechar a janela só o encerra se a pessoa desligou o segundo plano."""
        if self.encerrar:
            return any(self.fila.agora.values()) or self.motores.rodando() or self.rotinas.rodando()
        if sem_janela or C.ler()["segundo_plano"] or (self.tela and self.tela.aberta()):
            return True
        # ao voltar da suspensão a janela demora a falar: o silêncio dela não quer dizer que foi fechada
        return time.time() - max(self.batida, self.fila.acordou) < 90 or self.ocupado()

    # -------------------------------------------------------------- servidor
    def servidor(self, porta: int = PORTA) -> ThreadingHTTPServer:
        painel = self

        class Pedido(BaseHTTPRequestHandler):
            server_version, sys_version = "ONO", ""

            def log_message(self, *a):
                pass

            def responder(self, codigo, corpo, tipo="application/json; charset=utf-8", extra=()):
                dados = corpo if isinstance(corpo, bytes) else json.dumps(corpo, ensure_ascii=False).encode("utf-8")
                self.send_response(codigo)
                for k, v in (("Content-Type", tipo), ("Content-Length", str(len(dados))), ("Cache-Control", "no-store"),
                             ("X-Content-Type-Options", "nosniff"), ("X-Frame-Options", "DENY"), ("Referrer-Policy", "no-referrer"),
                             ("Content-Security-Policy", "default-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'"), *extra):
                    self.send_header(k, v)
                self.end_headers()
                self.wfile.write(dados)

            def _aceito(self, com_chave: bool) -> bool:
                p = self.server.server_address[1]
                if self.headers.get("Host") not in (f"127.0.0.1:{p}", f"localhost:{p}"):
                    self.responder(403, {"erro": "endereço não aceito"})
                    return False
                if com_chave and not secrets.compare_digest(self.headers.get("X-ONO-Chave") or "", painel.chave):
                    self.responder(403, {"erro": "Feche esta janela e abra o ONO de novo."})
                    return False
                return True

            def do_GET(self):   # noqa: N802
                try:
                    caminho = urlparse(self.path).path
                    if caminho == "/api/vivo":
                        return self.responder(200, {"programa": "ONO", "versao": __version__, "janela": time.time() - painel.janela < 20 or bool(painel.tela and painel.tela.aberta()), "ha": int(time.time() - painel.inicio)}) if self._aceito(False) else None
                    if caminho == "/api/estado":
                        if self._aceito(True):
                            painel.batida = painel.janela = time.time()
                            self.responder(200, painel.estado())
                        return None
                    if caminho == "/api/andamentos":
                        if self._aceito(True):
                            try:
                                self.responder(200, andamentos.do_pedido(parse_qs(urlparse(self.path).query).get("id", [""])[0], dict(painel.fila.pedidos)))
                            except ValueError as e:
                                self.responder(400, {"erro": str(e)})
                        return None
                    if caminho == "/api/tela":
                        if self._aceito(True):
                            q = parse_qs(urlparse(self.path).query)
                            n = q.get("n", ["0"])[0]
                            n, site, imagem = painel.navegador(q.get("nav", ["1"])[0]).tela.ver(int(n) if n.isdigit() else 0)
                            self.responder(200 if imagem else 204, imagem, "image/jpeg", (("X-Quadro", str(n)), ("X-Site", site)))
                        return None
                    if not self._aceito(False):
                        return None
                    arq = (K.INTERFACE / unquote("index.html" if caminho == "/" else caminho.lstrip("/"))).resolve()
                    if K.INTERFACE.resolve() not in arq.parents or arq.suffix not in TIPOS or not arq.is_file():
                        return self.responder(404, {"erro": "não existe"})
                    dados = arq.read_bytes()
                    if arq.name == "index.html":
                        dados = dados.replace(b"%CHAVE%", painel.chave.encode())
                    return self.responder(200, dados, TIPOS[arq.suffix])
                except OSError:
                    return None
                except Exception as e:   # noqa: BLE001
                    K.anotar(f"painel: {type(e).__name__}: {e}")
                    return self.responder(500, {"erro": "Erro interno. O registro está em ono.log."})

            def do_POST(self):   # noqa: N802
                try:
                    if urlparse(self.path).path == "/api/mostrar":   # quem pede é o próprio ONO, aberto de novo pelo atalho. Uma página da internet não consegue mandar este cabeçalho
                        if self._aceito(False):
                            pediu = self.headers.get("X-ONO-Mostrar") == "1" and painel.mostrar()
                            self.responder(200 if pediu else 409, {"mostrou": pediu})
                        return None
                    if not self._aceito(True):
                        return None
                    tam = int(self.headers.get("Content-Length") or 0)
                    if urlparse(self.path).path == "/api/pdf":   # o corpo é o próprio PDF: vai direto para o disco
                        try:
                            return self.responder(200, recebidos.receber(self.rfile, tam))
                        except ValueError:
                            self.close_connection = True
                            raise
                    if not 0 <= tam <= MAX_CORPO:
                        return self.responder(413, {"erro": "Arquivo grande demais."})
                    d = json.loads(self.rfile.read(tam) or b"{}")
                    if not isinstance(d, dict):
                        raise ValueError("Pedido inválido.")
                    r = painel.acao(urlparse(self.path).path.removeprefix("/api/"), d)
                    return self.responder(404, {"erro": "não existe"}) if r is None else self.responder(200, r)
                except json.JSONDecodeError:
                    return self.responder(400, {"erro": "Pedido inválido."})
                except ValueError as e:
                    return self.responder(400, {"erro": str(e)})
                except OSError as e:
                    K.anotar(f"painel: {e}")
                    return self.responder(500, {"erro": "Não consegui gravar ou abrir o arquivo."})
                except Exception as e:   # noqa: BLE001 - sem detalhes na tela: pode ter dado sensível
                    K.anotar(f"painel: {self.path}: {type(e).__name__}")
                    return self.responder(500, {"erro": "Erro interno. O registro está em ono.log."})

        return Servidor(("127.0.0.1", porta), Pedido)


def _pedir_janela(porta: int) -> bool:
    """O ONO já está aberto: ele mesmo mostra a janela dele."""
    if os.name == "nt":
        import ctypes
        ctypes.windll.user32.AllowSetForegroundWindow(-1)   # o clique foi neste processo; sem isto, a janela do outro só piscaria na barra de tarefas
    try:
        pedido = urllib.request.Request(f"http://127.0.0.1:{porta}/api/mostrar", data=b"{}", headers={"X-ONO-Mostrar": "1", "Content-Type": "application/json"})
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(pedido, timeout=10) as r:
            return r.status == 200
    except (OSError, ValueError):
        return False


def _nao_dormir(sim: bool) -> None:
    """Enquanto há pesquisa, o Windows não suspende o computador por falta de uso. A tela pode apagar. Vale só com o ONO aberto e não muda a configuração do Windows."""
    if os.name == "nt":
        import ctypes
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | (0x00000001 if sim else 0))


def _ja_aberto() -> dict | None:
    """O que o ONO já aberto responde, ou None."""
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(f"http://127.0.0.1:{PORTA}/api/vivo", timeout=2) as r:
            d = json.load(r)
            return d if d.get("programa") == "ONO" else None
    except (OSError, ValueError):
        return None


def _trava():
    """Um ONO por vez. A trava dura enquanto o programa está aberto, e o Windows a solta sozinho se ele cair. Devolve None se outro já a tem."""
    K.BASE.mkdir(parents=True, exist_ok=True)
    f = open(K.BASE / "aberto.trava", "a+b")   # noqa: SIM115 - fica aberto de propósito
    try:
        f.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return f
    except OSError:
        f.close()
        return None


def _entrar(com_janela: bool, espera: float = 40):
    """Devolve a trava, ou None quando já existe um ONO aberto (e aí mostra a janela dele).

    Dois cliques no atalho, ou a Liz e uma pessoa abrindo juntas, chegam aqui no mesmo segundo: só um passa, e o outro espera ele atender."""
    fim = time.time() + espera
    while True:
        aberto = _ja_aberto()
        if aberto is None:
            trava = _trava()
            if trava:
                return trava
        else:
            if not com_janela or _pedir_janela(PORTA):
                return None
        if time.time() > fim:
            K.anotar("já existe um ONO aberto, mas ele não responde")
            _avisar("O ONO já está aberto, mas não responde. Reinicie o computador e abra o ONO de novo.")
            return None
        time.sleep(.5)


def _conferir() -> int:
    """O instalador pergunta se o ONO.exe consegue rodar tudo neste computador."""
    try:
        import webview   # noqa: F401
        if os.name == "nt":
            from webview.platforms import winforms   # noqa: F401
        return 0
    except Exception as e:   # noqa: BLE001
        K.BASE.mkdir(parents=True, exist_ok=True)
        K.anotar(f"conferência: {type(e).__name__}: {e}")
        return 4


def principal() -> int:
    if sys.stdout is None:   # sem terminal
        sys.stdout = sys.stderr = open(os.devnull, "w", encoding="utf-8")
    if os.name == "nt" and not os.environ.get("ONO_PROGRAMA"):   # aberto pelo Python, e não pelo ONO.exe: a barra de tarefas não pode juntar o ONO aos outros programas em Python
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("JGDias.ONO")
    for nome in ("ONO_PROGRAMA", "__PYVENV_LAUNCHER__"):   # eram só para este processo, não para os que ele abre
        os.environ.pop(nome, None)
    if "--confere" in sys.argv:
        return _conferir()
    sem_janela = "--sem-janela" in sys.argv
    trava = _entrar(not sem_janela)
    if trava is None:
        return 0
    K.preparar()
    p = Painel()
    for vez in range(10):   # fechado e aberto em seguida: o Windows demora um pouco a devolver a porta
        try:
            srv = p.servidor()
            break
        except OSError:
            time.sleep(1.5)
    else:
        K.anotar(f"a porta {PORTA} está em uso por outro programa")
        _avisar(f"A porta {PORTA} está em uso por outro programa. Reinicie o computador e abra o ONO de novo.")
        return 1
    K.anotar(f"ONO {__version__} aberto")
    p.tela = Janela(f"http://127.0.0.1:{PORTA}/")
    p.ligar()
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    threading.Thread(target=p.conferir_claude, daemon=True).start()
    if not sem_janela:
        p.tela.mostrar()
    vigia = threading.Thread(target=_vigiar, args=(p, sem_janela), daemon=True)
    vigia.start()
    p.tela.rodar()   # a janela precisa da linha principal; volta quando o vigia manda sair ou o Windows desliga
    _nao_dormir(False)
    p.fila.parando = p.tribunais.parando = p.avisos.parando = True
    largar()
    srv.shutdown()
    srv.server_close()
    K.anotar("ONO fechado")
    trava.close()
    return 0


def _vigiar(p: Painel, sem_janela: bool) -> None:
    """Decide quando o programa termina e segura o Windows acordado enquanto há pesquisa."""
    acordado = False
    while True:
        try:
            if not p.continua(sem_janela):
                break
            if p.ocupado() != acordado:
                acordado = not acordado
                _nao_dormir(acordado)
        except Exception as e:   # noqa: BLE001 - uma leitura que falhou não fecha o programa
            K.anotar(f"programa: {type(e).__name__}: {e}")
        time.sleep(2)
    p.tela.sair()
