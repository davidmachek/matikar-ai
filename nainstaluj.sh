#!/bin/sh
# Stažený model z Colabu nahraje do Ollamy:  ./nainstaluj.sh ~/Stažené/matikar-2.0-25.7M.gguf
set -e
f=$(realpath "$1")
name=$(basename "$f" .gguf)
cd "$(dirname "$0")"
sed "1s#.*#FROM $f#" Modelfile > "$f.Modelfile"
ollama create "$name" -f "$f.Modelfile"
echo "spusť:  ollama run $name"
