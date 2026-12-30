# Instala ou atualiza o ONO so para este usuario do Windows. Nao precisa de administrador.
$ErrorActionPreference = 'Stop'
$origem  = $PSScriptRoot
$destino = Join-Path $env:LOCALAPPDATA 'Programs\ONO'
$venv    = Join-Path $destino 'python'

function Achar-Python {
    # So aceita Python 3.12 a 3.14 de verdade; o "python" da Microsoft Store pode ser so um atalho para a loja.
    foreach ($v in '3.13', '3.12', '3.14') {
        $p = $null
        try { $p = & py "-$v" -c "import sys; print(sys.executable)" 2>$null } catch { }
        if ($LASTEXITCODE -eq 0 -and $p -and (Test-Path $p)) { return $p }
        $p = Join-Path $env:LOCALAPPDATA ("Programs\Python\Python" + $v.Replace('.', '') + "\python.exe")
        if (Test-Path $p) { return $p }
    }
    return $null
}

function Rodar($exe, [string[]]$argumentos, $erro) {
    & $exe @argumentos
    if ($LASTEXITCODE -ne 0) { throw $erro }
}

function Parar-Se-Aberto {
    $aberto = $false
    try { $aberto = (Invoke-RestMethod 'http://127.0.0.1:38931/api/vivo' -TimeoutSec 2).programa -eq 'ONO' } catch { }
    # Até a 1.11.0 dava para abrir dois ONOs de uma vez: o que não responde na porta também precisa estar fechado.
    if (-not $aberto) { $aberto = @(Get-CimInstance Win32_Process -Filter "Name='pythonw.exe'" -ErrorAction SilentlyContinue | Where-Object { $_.CommandLine -match '-m\s+ono\b' }).Count -gt 0 }
    if ($aberto) { throw 'O ONO está aberto. Nele, abra Configurações, clique em Encerrar o ONO, espere ele fechar e instale de novo. Se não houver esse botão, feche a janela e espere uns dois minutos.' }
}

try {
    Write-Host 'Instalando o ONO...'
    Parar-Se-Aberto

    $python = Achar-Python
    if (-not $python) {
        Write-Host 'Baixando o Python 3.13 pelo instalador do Windows...'
        try { & winget install --id Python.Python.3.13 --exact --scope user --silent --accept-package-agreements --accept-source-agreements } catch { }
        $python = Achar-Python
        if (-not $python) { throw 'Não consegui instalar o Python. Instale o Python 3.13 de python.org e rode este instalador de novo.' }
    }
    Write-Host "Python: $python"

    New-Item -ItemType Directory -Force $destino | Out-Null
    $py = Join-Path $venv 'Scripts\python.exe'
    if (-not (Test-Path $py)) { Rodar $python @('-m', 'venv', $venv) 'Não consegui preparar o Python do ONO.' }
    Write-Host 'Baixando os componentes (pode levar alguns minutos)...'
    Rodar $py @('-m', 'pip', 'install', '--quiet', '--disable-pip-version-check', '-r', (Join-Path $origem 'requirements.txt')) 'Não consegui baixar os componentes. Confira a internet e tente de novo.'

    Parar-Se-Aberto   # alguém pode ter aberto o ONO durante os downloads: ele continuaria na versão antiga
    $programa = Join-Path $destino 'ono'
    if (Test-Path $programa) { Remove-Item $programa -Recurse -Force }   # só o código; os dados ficam em outra pasta
    Copy-Item (Join-Path $origem 'ono') $programa -Recurse

    # O navegador do ONO: um Chromium separado do Edge e do Chrome, que trabalha sem janela.
    Write-Host 'Baixando o navegador do ONO (na primeira vez pode levar alguns minutos)...'
    $env:PLAYWRIGHT_BROWSERS_PATH = Join-Path $destino 'navegador'
    & $py -m playwright install chromium --no-shell
    if ($LASTEXITCODE -ne 0) { Write-Host 'Não consegui baixar o navegador agora. O ONO vai usar o Chrome ou o Edge deste computador, também sem janela. Para tentar de novo, rode este instalador outra vez.' -ForegroundColor Yellow }

    Push-Location $destino
    try { Rodar $py @('-c', 'import ono.painel, cv2, keyring, pypdfium2, playwright.sync_api') 'Os componentes não abriram. Envie esta tela para ajuste.' } finally { Pop-Location }

    $casca = New-Object -ComObject WScript.Shell
    foreach ($pasta in [Environment]::GetFolderPath('Desktop'), [Environment]::GetFolderPath('Programs')) {
        $a = $casca.CreateShortcut((Join-Path $pasta 'ONO.lnk'))
        $a.TargetPath = Join-Path $venv 'Scripts\pythonw.exe'
        $a.Arguments = '-m ono'
        $a.WorkingDirectory = $destino
        $a.IconLocation = Join-Path $programa 'interface\icone.ico'
        $a.Description = 'ONO'
        $a.Save()
    }
    Start-Process (Join-Path $venv 'Scripts\pythonw.exe') -ArgumentList '-m', 'ono' -WorkingDirectory $destino
    Write-Host ''
    Write-Host 'Pronto. O ONO está abrindo e o atalho ficou na área de trabalho.'
} catch {
    Write-Host ''
    Write-Host "Não terminou: $($_.Exception.Message)" -ForegroundColor Yellow
    exit 1
}
