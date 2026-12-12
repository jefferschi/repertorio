#!/usr/bin/env bash
# Gera static/css/app.css a partir de assets/css/app.css com o Tailwind (sem Node).
# Uso: scripts/css.sh          → gera uma vez
#      scripts/css.sh --watch  → regera a cada alteração nos templates
set -euo pipefail
cd "$(dirname "$0")/.."

BIN=bin/tailwindcss
if [ ! -x "$BIN" ]; then
  case "$(uname -s)-$(uname -m)" in
    Linux-x86_64)  ARQ=linux-x64 ;;
    Linux-aarch64) ARQ=linux-arm64 ;;
    Darwin-arm64)  ARQ=macos-arm64 ;;
    Darwin-x86_64) ARQ=macos-x64 ;;
    MINGW*|MSYS*|CYGWIN*) ARQ=windows-x64.exe ;;
    *) echo "Sistema não suportado: $(uname -s)-$(uname -m)"; exit 1 ;;
  esac
  mkdir -p bin
  echo "Baixando Tailwind CLI ($ARQ)..."
  curl -sSL -o "$BIN" "https://github.com/tailwindlabs/tailwindcss/releases/latest/download/tailwindcss-$ARQ"
  chmod +x "$BIN"
fi

"$BIN" -i assets/css/app.css -o static/css/app.css --minify "$@"
