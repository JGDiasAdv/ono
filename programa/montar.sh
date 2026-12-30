#!/bin/sh
# Monta o ONO.exe na raiz da fonte. Precisa do mingw-w64. O número da versão vem de ono/__init__.py.
set -e
cd "$(dirname "$0")"
V=$(sed -n 's/__version__ = "\(.*\)"/\1/p' ../ono/__init__.py); N=$(echo "$V" | tr . ,),0
T=$(mktemp -d)
cat > "$T/ono.rc" <<R
#pragma code_page(65001)
1 ICON "$PWD/../ono/interface/icone.ico"
1 24 "$PWD/ono.manifest"
1 VERSIONINFO
FILEVERSION $N
PRODUCTVERSION $N
BEGIN
 BLOCK "StringFileInfo" BEGIN BLOCK "041604B0" BEGIN
  VALUE "FileDescription", "ONO"
  VALUE "ProductName", "ONO"
  VALUE "CompanyName", "JG Dias Advogados"
  VALUE "FileVersion", "$V"
  VALUE "ProductVersion", "$V"
  VALUE "OriginalFilename", "ONO.exe"
 END END
 BLOCK "VarFileInfo" BEGIN VALUE "Translation", 0x0416, 1200 END
END
R
x86_64-w64-mingw32-windres "$T/ono.rc" -O coff -o "$T/ono.res"
x86_64-w64-mingw32-gcc -Os -s -Wall -municode -mwindows -static -finput-charset=UTF-8 -o ../ONO.exe ono.c "$T/ono.res"
rm -r "$T"
