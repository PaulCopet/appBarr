#!/usr/bin/env bash
# Detiene todos los servicios del proyecto
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOG_DIR="$SCRIPT_DIR/.runtime/logs"

echo "  Deteniendo servicios..."

for SERVICE in python node frontend; do
    PID_FILE="$LOG_DIR/$SERVICE.pid"
    if [ -f "$PID_FILE" ]; then
        PID=$(cat "$PID_FILE")
        kill "$PID" 2>/dev/null && echo "  OK — $SERVICE (pid $PID)" || true
        rm -f "$PID_FILE"
    fi
done

# Por si acaso, liberar los puertos directamente
for PORT in 8000 3000 5173; do
    PIDS=$(lsof -ti tcp:$PORT 2>/dev/null)
    [ -n "$PIDS" ] && echo "$PIDS" | xargs kill -9 2>/dev/null || true
done

echo "  Listo."
