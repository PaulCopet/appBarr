#!/usr/bin/env bash
# Instalador de dependencias para Linux
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo ""
echo "================================================================"
echo "  DJ AutoMix System — Instalador Linux"
echo "================================================================"
echo ""

# ── 1. Verificar Node.js ─────────────────────────────────────────────
echo "[1/4] Verificando Node.js..."
if ! command -v node &>/dev/null; then
    echo "  ERROR: Node.js no está instalado."
    echo "  Instálalo con: sudo pacman -S nodejs npm"
    echo "  o descárgalo de: https://nodejs.org"
    exit 1
fi
echo "  OK — $(node --version)"

# ── 2. Verificar Python ──────────────────────────────────────────────
echo "[2/4] Verificando Python..."
if ! command -v python3 &>/dev/null; then
    echo "  ERROR: Python 3 no está instalado."
    echo "  Instálalo con: sudo pacman -S python"
    exit 1
fi
echo "  OK — $(python3 --version)"

# ── 3. Entorno virtual Python + dependencias ─────────────────────────
echo "[3/4] Instalando dependencias Python..."
cd "$SCRIPT_DIR/backend-python"

if [ ! -f ".venv/bin/python" ]; then
    echo "  Creando entorno virtual .venv..."
    python3 -m venv .venv
    echo "  OK — entorno creado"
else
    echo "  OK — entorno .venv ya existe"
fi

.venv/bin/pip install --upgrade pip --quiet
.venv/bin/pip install -r requirements.txt --quiet
echo "  OK — fastapi, uvicorn, mutagen, python-rtmidi instalados"
cd "$SCRIPT_DIR"

# ── 4. Paquetes Node.js ──────────────────────────────────────────────
echo "[4/4] Instalando dependencias Node.js..."

npm install --legacy-peer-deps --silent
echo "  OK — raíz"

cd "$SCRIPT_DIR/backend-node"
npm install --legacy-peer-deps --silent
echo "  OK — backend-node"

cd "$SCRIPT_DIR/frontend"
npm install --legacy-peer-deps --silent
echo "  OK — frontend"

cd "$SCRIPT_DIR"

echo ""
echo "================================================================"
echo "  Instalación completada."
echo "  Para iniciar el programa ejecuta:  ./iniciar.sh"
echo "  Para detenerlo ejecuta:            ./detener.sh"
echo "================================================================"
echo ""
