# Compara duas fotos do mesmo tamanho, ponto a ponto, e diz onde elas diferem (o retângulo que contém todas as diferenças).
#   .\difere.ps1 -A <png> -B <png>
param([string]$A, [string]$B)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
if (-not ('Difere' -as [type])) {
  Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @'
using System; using System.Drawing; using System.Drawing.Imaging; using System.Runtime.InteropServices;
public static class Difere {
  public static string Compara(string a, string b) {
    using (var x = new Bitmap(a)) using (var y = new Bitmap(b)) {
      if (x.Width != y.Width || x.Height != y.Height) return "tamanhos diferentes";
      int w = x.Width, h = x.Height, n = 0, x0 = w, y0 = h, x1 = -1, y1 = -1;
      var r = new Rectangle(0, 0, w, h);
      var dx = x.LockBits(r, ImageLockMode.ReadOnly, PixelFormat.Format32bppArgb); var dy = y.LockBits(r, ImageLockMode.ReadOnly, PixelFormat.Format32bppArgb);
      var bx = new byte[dx.Stride * h]; var by = new byte[dy.Stride * h];
      Marshal.Copy(dx.Scan0, bx, 0, bx.Length); Marshal.Copy(dy.Scan0, by, 0, by.Length);
      x.UnlockBits(dx); y.UnlockBits(dy);
      for (int j = 0; j < h; j++) for (int i = 0; i < w; i++) {
        int p = j * dx.Stride + i * 4;
        if (bx[p] != by[p] || bx[p + 1] != by[p + 1] || bx[p + 2] != by[p + 2]) { n++; if (i < x0) x0 = i; if (i > x1) x1 = i; if (j < y0) y0 = j; if (j > y1) y1 = j; }
      }
      return n == 0 ? "iguais, ponto a ponto" : n + " pontos diferentes, todos entre x " + x0 + " e " + x1 + ", y " + y0 + " e " + y1 + " (tela de " + w + " por " + h + ")";
    }
  }
}
'@
}
[Difere]::Compara($A, $B)
