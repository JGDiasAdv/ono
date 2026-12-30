#!/bin/sh
# Monta o Instalar-ONO-<versão>.exe. Uso: programa/instalar.sh <pasta de saída> <python com pip, pillow e playwright>
# Precisa de: nsis, mingw-w64, curl, unzip e internet (api.nuget.org e pypi.org).
set -eu
cd "$(dirname "$0")/.."
SAIDA=$(realpath "$1"); PY=$2; PYV=3.13.7   # se trocar a versão do Python, trocar PYDLL em ono.c
V=$(sed -n 's/__version__ = "\(.*\)"/\1/p' ono/__init__.py)
./programa/montar.sh
T=$(mktemp -d); F="${T:?}/fonte"; mkdir -p "$F"
curl -sfL -o "$T/py.zip" "https://api.nuget.org/v3-flatcontainer/python/$PYV/python.$PYV.nupkg"
unzip -q "$T/py.zip" 'tools/*' -d "$T/py"; mv "$T/py/tools" "$F/python"
"$PY" -m pip wheel -q --no-deps -w "$T/rodas" proxy_tools==0.1.0   # só existe em código-fonte
"$PY" -m pip install -q --platform win_amd64 --python-version 313 --implementation cp --only-binary=:all: \
  --find-links "$T/rodas" --target "$T/sp" -r requirements.txt pythonnet==3.2.1 pywin32-ctypes==0.2.3
# copia só o que o Windows usa
mkdir -p "$F/python/Lib/site-packages"
tar -C "$T/sp" --exclude=./bin --exclude=./include --exclude='./jeepney*' --exclude='./secretstorage*' --exclude=__pycache__ \
  --exclude='./numpy/*/tests' --exclude=./numpy/tests -cf - . | tar -C "$F/python/Lib/site-packages" -xf -
tar --exclude=__pycache__ -cf - ono ONO.exe LEIA-ME.txt | tar -C "$F" -xf -
"$PY" programa/lateral.py ono/interface "$T/lateral.bmp"
makensis -V2 -DVERSAO="$V" -DFONTE="$F" -DSAIDA="$SAIDA/Instalar-ONO-$V.exe" -DICONE="$PWD/ono/interface/icone.ico" -DLATERAL="$T/lateral.bmp" programa/instalador.nsi
du -sh "$F"; echo "pasta de montagem: $T"; ls -la "$SAIDA/Instalar-ONO-$V.exe"
