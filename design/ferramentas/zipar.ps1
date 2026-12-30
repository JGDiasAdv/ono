param([string]$Pasta, [string]$Destino, [string]$Raiz)
# Monta um zip com nomes em UTF-8 e barras normais (abre igual no Windows e fora dele).
# Uso: powershell -File zipar.ps1 -Pasta "<pasta>" -Destino "<arquivo.zip>" -Raiz "<nome da pasta de dentro do zip>"
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem
$Pasta = (Resolve-Path -LiteralPath $Pasta).ProviderPath.TrimEnd('\')
if (Test-Path -LiteralPath $Destino) { Remove-Item -LiteralPath $Destino -Force -Confirm:$false }
$zip = [IO.Compression.ZipFile]::Open($Destino, [IO.Compression.ZipArchiveMode]::Create, [Text.Encoding]::UTF8)
$n = 0
try {
  foreach ($f in (Get-ChildItem -LiteralPath $Pasta -Recurse -File -Force | Sort-Object FullName)) {
    if ($f.FullName -match '\\__pycache__\\') { continue }
    $nome = $Raiz + '/' + $f.FullName.Substring($Pasta.Length + 1).Replace('\', '/')
    [void][IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip, $f.FullName, $nome, [IO.Compression.CompressionLevel]::Optimal)
    $n++
  }
}
finally { $zip.Dispose() }
"{0}: {1} arquivos, {2:N1} MB" -f (Split-Path -Leaf $Destino), $n, ((Get-Item -LiteralPath $Destino).Length / 1MB)
