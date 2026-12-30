def sub(f,pares):
    s=open(f,encoding='utf-8').read()
    for a,b in pares:
        assert s.count(a)==1,(f,s.count(a),a); s=s.replace(a,b)
    open(f,'w',encoding='utf-8').write(s)
R='/tmp/ono_v1/ono/'
sub(R+'motor_exec.py',[('from . import configuracao as C\n','from . import configuracao as C\nfrom .aovivo import Vivo\n'),
('        self.tela = Tela()\n','        self.tela = Tela()\n        self.vivo = Vivo()     # o que aparece na aba Ao vivo\n'),
('            K.anotar(f"motor: {script}','            self.vivo.dizer("navegador", "Abrindo o navegador", "entrar")\n            K.anotar(f"motor: {script}'),
('                    self.precisa = self.precisa[:1].upper() + self.precisa[1:]\n','                    self.precisa = self.precisa[:1].upper() + self.precisa[1:]\n                    self.vivo.dizer("navegador", self.precisa, "entrar")\n'),
('                    ao_falar(self.linha)\n','                    frase = self.precisa or self.vivo.motor(self.linha)\n                    if frase:\n                        ao_falar(frase)\n'),
('            self.tela.limpar()\n            self.proc, self','            self.tela.limpar()\n            self.vivo.acabou("navegador")\n            self.proc, self')])
sub(R+'rotinas.py',[('            falar("Abrindo o navegador")\n','            self.motor.vivo.assunto["navegador"] = r["titulo"]\n            falar("Abrindo o navegador")\n'),
('            self.atual = ""\n            with self.trava:\n','            self.atual = ""\n            self.motor.vivo.fato("navegador", {"pronta": "Terminou", "cancelada": "Cancelada"}.get(r["estado"], "Não terminou") + (f": {r[\'texto\']}" if r["texto"] not in ("Pronto.", "") and r["estado"] != "cancelada" else ""), r["estado"] == "falhou")\n            with self.trava:\n')])
sub(R+'pedidos.py',[('            self.agora[quem] = ident\n','            self.agora[quem] = ident\n            self.motor.vivo.assunto[quem] = e["busca"]\n'),
('                self.agora[quem] = ""\n','                self.agora[quem] = ""\n                self.motor.vivo.acabou(quem)\n                fim = self.pedidos[ident]\n                if fim["etapa"] in FIM_AO_VIVO:\n                    self.motor.vivo.fato(quem, FIM_AO_VIVO[fim["etapa"]] + (f": {fim[\'motivo\']}" if fim["etapa"] == "falhou" else ""), fim["etapa"] == "falhou")\n'),
('        self.mudar(ident, andamento="O Claude está procurando o processo")\n','        self.mudar(ident, andamento="O Claude está procurando o processo")\n        self.motor.vivo.dizer("claude", "O Claude está procurando o processo nos cadastros", "pensar")\n'),
('        self.mudar(ident, andamento="O Claude está lendo o processo")\n','        self.mudar(ident, andamento="O Claude está lendo o processo")\n        self.motor.vivo.dizer("claude", "O Claude está lendo o processo e preparando a resposta", "pensar")\n'),
('        falar("Convertendo o processo para Markdown")\n','''        def falar(t, antes=falar):   # daqui em diante não há navegador: a cena é a conversão
            antes(t)
            self.motor.vivo.dizer("navegador", t, "converter")
        falar("Convertendo o processo para Markdown")
'''),
('class Fila','FIM_AO_VIVO = {"pronto": "Resposta pronta", "falhou": "Não terminou", "cancelado": "Cancelado", "escolher": "Há mais de um processo. Escolha qual é na aba Consultar"}\n\n\nclass Fila')])
sub(R+'caminhos.py',[('PEDIDOS = BASE','''

def downloads() -> Path:
    """A pasta Downloads de verdade, mesmo que a pessoa a tenha mudado de lugar no Windows."""
    if os.environ.get("ONO_DOWNLOADS"):
        return Path(os.environ["ONO_DOWNLOADS"])
    if os.name == "nt":
        try:
            import ctypes
            import uuid
            ident, ponteiro = ctypes.create_string_buffer(uuid.UUID("374DE290-123F-4565-9164-39C4925E467B").bytes_le), ctypes.c_wchar_p()
            if ctypes.windll.shell32.SHGetKnownFolderPath(ident, 0, None, ctypes.byref(ponteiro)) == 0:
                p = Path(ponteiro.value)
                ctypes.windll.ole32.CoTaskMemFree(ponteiro)
                return p
        except (OSError, AttributeError, ValueError):
            pass
    return Path.home() / "Downloads"


PEDIDOS = BASE''')])
sub(R+'painel.py',[('"acessos": C.acessos(),','"acessos": C.acessos(), "vivo": self.motor.vivo.ver(),'),
('            self.abrir(str(d.get("arquivo") or ""))\n','            self.abrir(str(d.get("arquivo") or ""))\n        elif nome == "baixar":\n            return {"arquivo": str(self.baixar(str(d.get("arquivo") or "")))}\n'),
('    def abrir(self, arquivo: str) -> None:\n        """Abre só PDF, planilha ou pasta que o próprio ONO produziu."""\n','    def _do_ono(self, arquivo: str) -> Path:\n        """Só PDF, planilha ou pasta que o próprio ONO produziu."""\n'),
('            raise ValueError("O arquivo não está mais lá.")\n','''            raise ValueError("O arquivo não está mais lá.")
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
''')])
s=open(R+'painel.py').read()
if '\nimport shutil' not in s: open(R+'painel.py','w').write(s.replace('\nimport secrets\n','\nimport secrets\nimport shutil\n',1))
