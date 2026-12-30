# Monta uma folha com as fotos de uma pasta, lado a lado, com o instante de cada uma em cima.
#   .\folha.ps1 -Pasta <pasta com q-000000.png> -Saida <png> [-Colunas 4] [-Reduz 0.5] [-De 0] [-Ate 999999] [-Cada 1]
param([string]$Pasta, [string]$Saida, [int]$Colunas = 4, [double]$Reduz = 0.5, [int]$De = 0, [int]$Ate = 99999999, [int]$Cada = 1)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$todas = Get-ChildItem $Pasta -Filter 'q-*.png' | Sort-Object Name | Where-Object { $ms = [int]($_.BaseName.Substring(2)); $ms -ge $De -and $ms -le $Ate }
$fs = @(); for ($i = 0; $i -lt $todas.Count; $i += $Cada) { $fs += $todas[$i] }
if (-not $fs.Count) { throw 'nenhuma foto' }
$p = [Drawing.Image]::FromFile($fs[0].FullName); $w = [int]($p.Width * $Reduz); $h = [int]($p.Height * $Reduz); $p.Dispose()
$m = 8; $r = 18; $lin = [Math]::Ceiling($fs.Count / $Colunas)
$o = New-Object Drawing.Bitmap ([int]($Colunas * ($w + $m) + $m)), ([int]($lin * ($h + $r + $m) + $m))
$g = [Drawing.Graphics]::FromImage($o); $g.Clear([Drawing.Color]::FromArgb(40, 40, 40))
$g.InterpolationMode = [Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
$fonte = New-Object Drawing.Font 'Segoe UI', 9; $tinta = [Drawing.Brushes]::White
for ($i = 0; $i -lt $fs.Count; $i++) {
  $x = $m + ($i % $Colunas) * ($w + $m); $y = $m + [Math]::Floor($i / $Colunas) * ($h + $r + $m)
  $im = [Drawing.Image]::FromFile($fs[$i].FullName)
  $g.DrawString(('{0:0.00} s' -f ([int]($fs[$i].BaseName.Substring(2)) / 1000)), $fonte, $tinta, $x, $y)
  $g.DrawImage($im, $x, $y + $r, $w, $h); $im.Dispose()
}
$g.Dispose(); $o.Save($Saida); $o.Dispose()
"folha: $Saida ($($fs.Count) fotos)"
