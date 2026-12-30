f='/tmp/ono_v1/instalar.ps1'; b=open(f,'rb').read()
def t(a,c):
    global b
    a,c=a.replace('\n','\r\n').encode(),c.replace('\n','\r\n').encode(); assert b.count(a)==1,a; b=b.replace(a,c)
t('''try {
    Write-Host 'Instalando o ONO...'
    $aberto = $false
    try { $aberto = (Invoke-RestMethod 'http://127.0.0.1:38931/api/vivo' -TimeoutSec 2).programa -eq 'ONO' } catch { }
    if ($aberto) { throw 'O ONO está aberto. Feche a janela, espere uns dois minutos e instale de novo.' }
''','''function Parar-Se-Aberto {
    $aberto = $false
    try { $aberto = (Invoke-RestMethod 'http://127.0.0.1:38931/api/vivo' -TimeoutSec 2).programa -eq 'ONO' } catch { }
    if ($aberto) { throw 'O ONO está aberto. Feche a janela, espere uns dois minutos e instale de novo.' }
}

try {
    Write-Host 'Instalando o ONO...'
    Parar-Se-Aberto
''')
t('''    $programa = Join-Path $destino 'ono'
''','''    Parar-Se-Aberto   # alguém pode ter aberto o ONO durante os downloads: ele continuaria na versão antiga
    $programa = Join-Path $destino 'ono'
''')
open(f,'wb').write(b)
for f in ('/tmp/ono_v1/ono/__init__.py','/tmp/ono_v1/LEIA-ME.txt'):
    b=open(f,'rb').read(); assert b.count(b'1.4.0')==1; open(f,'wb').write(b.replace(b'1.4.0',b'1.4.1'))
