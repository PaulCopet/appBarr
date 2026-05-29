#!/usr/bin/env bash
# Lanzador headless — arranca los 3 servicios en background
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

PYTHON="$SCRIPT_DIR/backend-python/.venv/bin/python"
LOG_DIR="$SCRIPT_DIR/.runtime/logs"

# ── Verificar instalación ────────────────────────────────────────────
if [ ! -x "$PYTHON" ]; then
    echo ""
    echo "  ERROR: No se encontró el entorno virtual."
    echo "  Ejecuta primero:  ./instalar.sh"
    echo ""
    exit 1
fi

mkdir -p "$LOG_DIR"

# ── Liberar puertos si estaban en uso ────────────────────────────────
for PORT in 8000 3000 5173; do
    PIDS=$(lsof -ti tcp:$PORT 2>/dev/null)
    if [ -n "$PIDS" ]; then
        echo "$PIDS" | xargs kill -9 2>/dev/null
    fi
done
sleep 1

# ── Detectar IP LAN ──────────────────────────────────────────────────
LAN_IP=$(python3 -c "
import socket
try:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.connect(('8.8.8.8', 80))
    print(s.getsockname()[0])
    s.close()
except:
    print('127.0.0.1')
")

# ── Arrancar Python API ──────────────────────────────────────────────
nohup "$PYTHON" -m uvicorn main:app \
    --host 127.0.0.1 \
    --port 8000 \
    --app-dir "$SCRIPT_DIR/backend-python" \
    > "$LOG_DIR/python.log" 2>&1 &
echo $! > "$LOG_DIR/python.pid"

# ── Esperar a que Python esté listo ─────────────────────────────────
echo -n "  Iniciando Python API..."
for i in $(seq 1 20); do
    if curl -s http://127.0.0.1:8000/api/ai/status > /dev/null 2>&1; then
        echo " OK"
        break
    fi
    echo -n "."
    sleep 1
done

# ── Arrancar Node proxy ──────────────────────────────────────────────
nohup bash -c "cd '$SCRIPT_DIR/backend-node' && npm run dev" \
    > "$LOG_DIR/node.log" 2>&1 &
echo $! > "$LOG_DIR/node.pid"

# ── Arrancar Frontend ────────────────────────────────────────────────
nohup bash -c "cd '$SCRIPT_DIR/frontend' && npx vite --host 0.0.0.0 --port 5173 --strictPort" \
    > "$LOG_DIR/frontend.log" 2>&1 &
echo $! > "$LOG_DIR/frontend.pid"

# ── Esperar Frontend ─────────────────────────────────────────────────
echo -n "  Iniciando Frontend..."
for i in $(seq 1 15); do
    if curl -s http://127.0.0.1:5173 > /dev/null 2>&1; then
        echo " OK"
        break
    fi
    echo -n "."
    sleep 1
done

echo ""
echo "================================================================"
echo "  Servicios corriendo en background"
echo ""
echo "  App (local):    http://localhost:5173"
echo "  App (LAN):      http://$LAN_IP:5173"
echo "  Python API:     http://127.0.0.1:8000"
echo "  Node proxy:     http://127.0.0.1:3000"
echo ""
echo "  Logs en:        .runtime/logs/"
echo "  Para detener:   ./detener.sh"
echo "================================================================"
echo ""
