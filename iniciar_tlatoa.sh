#!/usr/bin/env bash
# ========================================================================
# PROYECTO TLATOA — LANZADOR LOCAL (Desktop Alpha o FastAPI Web)
# ========================================================================
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" >/dev/null 2>&1 && pwd)"
cd "$DIR"

if [ -x "./bin/tlatoa-desktop" ]; then
    ./bin/tlatoa-desktop
elif [ -x "./tlatoa-desktop" ]; then
    ./tlatoa-desktop
elif command -v python3 >/dev/null 2>&1 && [ -f "./app/main.py" ]; then
    echo "Binario nativo (Alpha) no encontrado; iniciando servidor web FastAPI en http://127.0.0.1:8000 ..."
    python3 -m uvicorn app.main:app --host 127.0.0.1 --port 8000
else
    echo "No se encontró ./bin/tlatoa-desktop ni entorno Python/Uvicorn."
    echo "Compila el cliente Alpha con: cargo build --release -p tlatoa-desktop && mkdir -p bin && cp target/release/tlatoa-desktop bin/"
    exit 1
fi
