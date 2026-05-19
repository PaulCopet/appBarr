# my-modern-app - Setup completo (Python + Node)

Este README deja el setup completo del proyecto con las versiones actuales detectadas y todos los comandos de instalacion.

## Quick Start (Comando único para copiar y pegar)

Si acabas de clonar el proyecto o estás reinstalando todo, simplemente entra a la carpeta raíz de tu proyecto, copia **todo este bloque completo**, pégalo en tu terminal y presiona Enter. Instalará todo automáticamente evitando errores comunes de versiones:

```bat
:: 1) INSTALAR DEPENDENCIAS DE LA RAÍZ Y DEL BACKEND NODE
npm install
cd backend-node
npm install
cd ..

:: 2) INSTALAR DEPENDENCIAS DEL FRONTEND (con --legacy-peer-deps para evitar conflictos de vite-plugin-pwa)
cd frontend
npm install --legacy-peer-deps
npm install vite-plugin-pwa --save-dev --legacy-peer-deps
cd ..

:: 3) INSTALAR PYTHON BACKEND (Crear entorno virtual e instalar dependencias)
cd backend-python
py -m venv .venv
call .venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
cd ..

:: 4) INICIAR EL PROYECTO
py start_all.py
```

## Versiones usadas (actuales en esta maquina)
- Python: `3.12.6`
- pip: `26.0.1`
- Node.js: `v24.13.0`
- npm: `11.8.0`

## Estructura del proyecto

- `backend-python/` -> API FastAPI + indexador de musica
- `backend-node/` -> API Node/Express (proxy hacia Python)
- `frontend/` -> React + Vite + Tailwind
- `start_all.py` -> levanta todo (Python + Node + Frontend)

## 1) Instalacion de Python (Windows)

### Crear/usar entorno virtual

Si quieres crear un entorno virtual en la raiz del proyecto:

```bash
cd C:/Users/jhanc/OneDrive/Desktop/my-modern-app
py -3.12 -m venv .venv
```

Activar entorno virtual:

```bash
C:/Users/jhanc/OneDrive/Desktop/my-modern-app/.venv/Scripts/activate
```

Actualizar pip:

```bash
python -m pip install --upgrade pip
```

### Instalar librerias Python del proyecto

```bash
cd C:/Users/jhanc/OneDrive/Desktop/my-modern-app/backend-python
pip install -r requirements.txt
```

Dependencias Python usadas por el proyecto:

- `fastapi>=0.116.0,<1.0.0`
- `uvicorn[standard]>=0.34.0,<1.0.0`
- `mutagen>=1.47.0,<2.0.0`

## 2) Instalacion de Node.js y paquetes JS/TS

### Dependencias de la raiz

> Necesarias para utilidades compartidas (ej. `vite-plugin-pwa`)

```bash
cd C:/Users/jhanc/OneDrive/Desktop/my-modern-app
npm install
```

Dependencia actual en raiz:

- `vite-plugin-pwa@^1.2.0`

### Dependencias de backend-node

```bash
cd C:/Users/jhanc/OneDrive/Desktop/my-modern-app/backend-node
npm install
```

Dependencias runtime (`backend-node/package.json`):

- `express@^5.2.1`
- `cors@^2.8.6`
- `dotenv@^17.4.0`

Dependencias dev (`backend-node/package.json`):

- `typescript@^6.0.2`
- `tsx@^4.21.0`
- `@types/node@^25.5.0`
- `@types/express@^5.0.6`
- `@types/cors@^2.8.19`

### Dependencias de frontend

```bash
cd C:/Users/jhanc/OneDrive/Desktop/my-modern-app/frontend
npm install
```

Dependencias runtime (`frontend/package.json`):

- `react@^19.2.4`
- `react-dom@^19.2.4`

Dependencias dev (`frontend/package.json`):

- `vite@^8.0.1`
- `typescript@~5.9.3`
- `@vitejs/plugin-react@^6.0.1`
- `@types/node@^24.12.0`
- `@types/react@^19.2.14`
- `@types/react-dom@^19.2.3`
- `eslint@^9.39.4`
- `@eslint/js@^9.39.4`
- `typescript-eslint@^8.57.0`
- `eslint-plugin-react-hooks@^7.0.1`
- `eslint-plugin-react-refresh@^0.5.2`
- `globals@^17.4.0`
- `tailwindcss@^3.4.19`
- `postcss@^8.5.8`
- `autoprefixer@^10.4.27`

## 3) Verificacion rapida

### Python

```bash
cd C:/Users/jhanc/OneDrive/Desktop/my-modern-app/backend-python
python -m py_compile main.py music_index.py
```

### Node backend

```bash
cd C:/Users/jhanc/OneDrive/Desktop/my-modern-app/backend-node
npx tsc --noEmit
```

### Frontend

```bash
cd C:/Users/jhanc/OneDrive/Desktop/my-modern-app/frontend
npm run lint
npm run build
```

## 4) Ejecutar el proyecto

## Opcion A: levantar todo junto

```bash
cd C:/Users/jhanc/OneDrive/Desktop/my-modern-app
python start_all.py
```

Por defecto, `start_all.py` detecta una IP privada LAN y publica el frontend para otros dispositivos en la misma red.
Si quieres una URL fija (siempre la misma), define la IP manualmente antes de ejecutar:

```bash
set APP_LAN_HOST=192.168.1.50
python start_all.py
```

> Recomendado: asigna esa IP como fija/reservada en tu router para que no cambie.

## Opcion B: levantar por separado (3 terminales)

### Terminal 1 - Python API

```bash
cd C:/Users/jhanc/OneDrive/Desktop/my-modern-app/backend-python
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

### Terminal 2 - Node API

```bash
cd C:/Users/jhanc/OneDrive/Desktop/my-modern-app/backend-node
npx tsx index.ts
```

### Terminal 3 - Frontend

```bash
cd C:/Users/jhanc/OneDrive/Desktop/my-modern-app/frontend
npm run dev
```

## 5) URLs esperadas

- Frontend (LAN): `http://<APP_LAN_HOST o IP detectada>:5173`
- Node API (solo local del host): `http://127.0.0.1:3000`
- Python API (solo local del host): `http://127.0.0.1:8000`

## Notas

- Si usas `.venv`, recuerda activarlo antes de ejecutar comandos Python.
- Si cambias de version de Node o Python, borra `node_modules` y reinstala.
- Para reproducir entorno limpio, sigue esta guia en orden (raiz -> backend-node -> frontend -> backend-python).

## 6) Integración Plugin DigitalDJ

La app ya no usa OSC. El frontend ahora encola canciones y el backend las deja disponibles para un plugin companion de DigitalDJ.

### Endpoints del nuevo flujo

- `POST /api/music/queue` -> encola una cancion para reproduccion (por defecto `automix-first`).
- `GET /api/plugin/commands/next` -> el plugin obtiene el siguiente comando pendiente.
- `POST /api/plugin/commands/{commandId}/ack` -> el plugin confirma si ejecuto o fallo.
- `GET /api/plugin/status` -> estado de cola y rutas de archivos de intercambio.

### Archivos de intercambio del plugin

- Cola JSON: `backend-python/data/digitaldj-plugin/commands.json`
- Playlist M3U8: `backend-python/data/digitaldj-plugin/digitaldj_queue.m3u8`

### Flujo esperado

1. En el frontend eliges una cancion.
2. El backend la encola con `POST /api/music/queue`.
3. El plugin de DigitalDJ consulta `GET /api/plugin/commands/next`.
4. El plugin ejecuta la carga/reproduccion dentro de DigitalDJ.
5. El plugin responde `ack` al backend para cerrar el comando.

### Companion base (implementado)

El proyecto incluye un companion ejecutable en `backend-python/digitaldj_companion.py`.

- Modo `dry-run`: procesa y confirma comandos sin abrir VirtualDJ.
- Modo `open`: primero intenta ejecutar VDJScript por **Network Control** (recomendado para Automix).
- Si Network Control no esta disponible y el destino es Automix, intenta fallback escribiendo en `default.m3u` (playlist local de VirtualDJ).
- Si `strictAutomixRequiresNetworkControl=true`, solo marcara error cuando fallen tanto Network Control como fallback de playlist (evita falsos "done" sin reflejo en Automix).
- Para destinos no Automix, o si desactivas `strictAutomixRequiresNetworkControl`, puede usar fallback final abriendo el archivo con `virtualdj.exe`.

Para insertar directo en Automix (y como siguiente track), instala en VirtualDJ la extension **Network Control**:

1. `Config -> Extensions -> Effects -> Other -> Network Control`
2. Activala en Master (`Auto-Start`) y verifica puerto (por defecto `80`).
3. Si usas autenticacion bearer, configuralo en `my-modern-app-plugin-config.json`.
4. Si quieres desactivar fallback por archivo para Automix, configura `automixFileFallbackEnabled` en `false`.
5. Si tu `default.m3u` esta en otra ruta, define `automixPlaylistPath` en config (o usa `--automix-playlist` por CLI).
6. Si quieres permitir fallback por EXE incluso para Automix cuando fallen los anteriores, configura `strictAutomixRequiresNetworkControl` en `false`.

Nota: no se configuró autoarranque. El companion se ejecuta manualmente y puede quedarse corriendo mientras tu programa principal esté abierto.

Ejemplo rapido (una sola iteracion):

```bash
cd C:/Users/jhanc/OneDrive/Desktop/my-modern-app
.venv/Scripts/python.exe backend-python/digitaldj_companion.py --base-url http://127.0.0.1:8000 --once --mode dry-run
```

Modo continuo:

```bash
cd C:/Users/jhanc/OneDrive/Desktop/my-modern-app
.venv/Scripts/python.exe backend-python/digitaldj_companion.py --base-url http://127.0.0.1:8000 --mode dry-run
```

Si quieres modo real con VirtualDJ:

```bash
cd C:/Users/jhanc/OneDrive/Desktop/my-modern-app
.venv/Scripts/python.exe backend-python/digitaldj_companion.py --base-url http://127.0.0.1:8000 --mode open --virtualdj-exe "C:/ruta/a/virtualdj64.exe"
```

Con tu ruta detectada:

```bash
cd C:/Users/jhanc/OneDrive/Desktop/my-modern-app
.venv/Scripts/python.exe backend-python/digitaldj_companion.py --base-url http://127.0.0.1:8000 --mode open --virtualdj-exe "C:/Program Files/VirtualDJ/virtualdj.exe"
```

Ejecucion manual desde Plugins64 (sin autoarranque):

1. Ejecuta `my-modern-app-companion.bat` en `C:/Users/jhanc/OneDrive/Documentos/VirtualDJ/Plugins64`.
2. Si lo abres sin argumentos, corre en `--mode open` por defecto.
3. Si quieres cambiar comportamiento, puedes pasar argumentos (por ejemplo `--mode dry-run --once`).
