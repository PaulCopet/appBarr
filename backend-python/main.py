import json
import os
import sqlite3
import threading
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from digitaldj_plugin import DigitalDJPluginQueue
from mixxx_db_init import ensure_mixxx_db
from music_index import DEFAULT_EXTENSIONS, MusicIndexService

app = FastAPI(title="Python Microservice API")

MIXXX_DB_DEFAULT = str(Path.home() / "AppData" / "Local" / "Mixxx" / "mixxxdb.sqlite")
AUTODJ_PLAYLIST_ID = 1

SERVICE_ROOT = Path(__file__).resolve().parent
DATA_DIR = SERVICE_ROOT / "data"

DEFAULT_MUSIC_PATH = os.getenv("MUSIC_LIBRARY_PATH", "").strip()
MUSIC_INDEX_DB = Path(os.getenv("MUSIC_INDEX_DB", str(DATA_DIR / "music-index.db")))
MUSIC_CONFIG_PATH = Path(os.getenv("MUSIC_CONFIG_PATH", str(DATA_DIR / "music-config.json")))
DIGITALDJ_PLUGIN_DIR = Path(os.getenv("DIGITALDJ_PLUGIN_DIR", str(DATA_DIR / "digitaldj-plugin")))
FRONTEND_STATUS_URL = os.getenv("FRONTEND_STATUS_URL", "http://127.0.0.1:5173")
NODE_STATUS_URL = os.getenv("NODE_STATUS_URL", "http://127.0.0.1:3000/api/status")
AUTO_SCAN_ENV_DEFAULT = os.getenv("MUSIC_AUTO_SCAN_ON_START", "true").strip().lower() in {
    "1",
    "true",
    "yes",
    "on",
}
ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.getenv("ALLOWED_ORIGINS", "http://localhost:5173,http://localhost:3000").split(",")
    if origin.strip()
]

music_index = MusicIndexService(MUSIC_INDEX_DB)
digitaldj_queue = DigitalDJPluginQueue(DIGITALDJ_PLUGIN_DIR)
_active_scans: set[str] = set()
_scan_lock = threading.Lock()
_last_scan_id: str | None = None
_app_started_at = time.time()


def _default_config() -> dict[str, Any]:
    paths = [DEFAULT_MUSIC_PATH] if DEFAULT_MUSIC_PATH else []
    return {
        "library_paths": paths,
        "auto_scan_on_start": AUTO_SCAN_ENV_DEFAULT,
        "mixxx_db_path": MIXXX_DB_DEFAULT,
    }


def _load_music_config() -> dict[str, Any]:
    config = _default_config()

    if not MUSIC_CONFIG_PATH.exists():
        return config

    try:
        payload = json.loads(MUSIC_CONFIG_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return config

    if isinstance(payload, dict):
        raw_paths = payload.get("library_paths")
        if isinstance(raw_paths, list):
            config["library_paths"] = [p for p in raw_paths if isinstance(p, str) and p.strip()]
        else:
            # Backward compat: old single library_path string
            legacy = str(payload.get("library_path", "")).strip()
            if legacy:
                config["library_paths"] = [legacy]

        auto_scan = payload.get("auto_scan_on_start")
        if isinstance(auto_scan, bool):
            config["auto_scan_on_start"] = auto_scan
            
        mixxx_db = payload.get("mixxx_db_path")
        if isinstance(mixxx_db, str) and mixxx_db.strip():
            config["mixxx_db_path"] = mixxx_db.strip()

    return config


def _save_music_config(config: dict[str, Any]) -> None:
    MUSIC_CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    MUSIC_CONFIG_PATH.write_text(
        json.dumps(config, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


music_config = _load_music_config()


# Configurar CORS para permitir que el frontend se comunique con este servicio
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class MusicScanRequest(BaseModel):
    path: str = Field(default="", description="Carpeta raiz a escanear (una sola)")
    full_rescan: bool = Field(default=False, description="Si true, fuerza recargar metadata")
    recursive: bool = Field(
        default=True,
        description="Compatibilidad con clientes antiguos: el servicio siempre escanea raiz + subcarpetas",
    )
    extensions: list[str] | None = Field(
        default=None,
        description="Extensiones de audio permitidas; por defecto usa formato comun",
    )


class MusicQueueRequest(BaseModel):
    path: str = Field(..., description="Ruta absoluta de la cancion")
    target: str = Field(default="automix-first", description="Destino logico para el plugin")


class DigitalDJCommandAckRequest(BaseModel):
    success: bool = Field(..., description="Resultado del plugin al ejecutar el comando")
    detail: str | None = Field(default=None, description="Detalle opcional del procesamiento")


class MusicConfigRequest(BaseModel):
    paths: list[str] | None = Field(default=None, description="Lista de rutas de biblioteca")
    path: str | None = Field(default=None, description="Ruta de biblioteca (legacy, usa paths)")
    auto_scan_on_start: bool | None = Field(
        default=None,
        description="Si true, inicia escaneo automaticamente al levantar Python",
    )
    mixxx_db_path: str | None = Field(default=None, description="Ruta a mixxxdb.sqlite")


def _current_library_paths() -> list[str]:
    paths = music_config.get("library_paths", [])
    if isinstance(paths, list):
        return [p for p in paths if isinstance(p, str) and p.strip()]
    return []


def _current_library_path() -> str:
    paths = _current_library_paths()
    return paths[0] if paths else ""


def _resolve_music_root(request_path: str) -> str:
    selected_path = request_path.strip() or _current_library_path()
    if not selected_path:
        raise HTTPException(
            status_code=400,
            detail="Debes enviar path en el request o configurar una ruta por defecto",
        )

    root = Path(selected_path).expanduser().resolve()
    if not root.exists() or not root.is_dir():
        raise HTTPException(
            status_code=400,
            detail=f"La ruta no existe o no es una carpeta valida: {root}",
        )

    return str(root)


def _resolve_track_path(raw_path: str) -> str:
    normalized = raw_path.strip()
    if not normalized:
        raise HTTPException(status_code=400, detail="La ruta de la cancion es obligatoria")

    candidate = Path(normalized).expanduser()
    try:
        resolved = candidate.resolve()
    except OSError as exc:
        raise HTTPException(status_code=400, detail=f"Ruta invalida: {exc}") from exc

    if not resolved.exists() or not resolved.is_file():
        raise HTTPException(status_code=400, detail=f"La cancion no existe: {resolved}")

    return str(resolved)


def _probe_url(url: str, timeout_seconds: float = 1.5) -> dict[str, Any]:
    request = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(request, timeout=timeout_seconds) as response:
            body = response.read(2048).decode("utf-8", errors="ignore")
            parsed: Any = None

            if body:
                try:
                    parsed = json.loads(body)
                except json.JSONDecodeError:
                    parsed = None

            return {
                "url": url,
                "online": True,
                "status_code": response.status,
                "payload": parsed,
            }
    except urllib.error.URLError as exc:
        return {
            "url": url,
            "online": False,
            "status_code": None,
            "error": str(exc.reason) if getattr(exc, "reason", None) else str(exc),
        }
    except Exception as exc:
        return {
            "url": url,
            "online": False,
            "status_code": None,
            "error": str(exc),
        }


def _run_scan_job(
    *,
    scan_id: str,
    root_path: str,
    full_rescan: bool,
    recursive: bool,
    extensions: list[str] | None,
) -> None:
    try:
        music_index.scan_library(
            scan_id=scan_id,
            root_path=root_path,
            full_rescan=full_rescan,
            recursive=recursive,
            extensions=extensions,
        )
    except Exception as exc:
        print(f"[music-scan] Scan failed ({scan_id}): {exc}")
    finally:
        with _scan_lock:
            _active_scans.discard(scan_id)


def _start_scan(
    *,
    path: str,
    full_rescan: bool,
    recursive: bool,
    extensions: list[str] | None,
) -> dict[str, Any]:
    scan_root = _resolve_music_root(path)
    # Requisito funcional: el escaneo debe ser completo desde la raiz en todas las subcarpetas.
    effective_recursive = True

    with _scan_lock:
        if _active_scans:
            raise HTTPException(
                status_code=409,
                detail="Ya hay un escaneo en progreso. Espera a que finalice o consulta su estado.",
            )

        scan_id = f"scan-{uuid.uuid4().hex[:12]}"
        _active_scans.add(scan_id)

    global _last_scan_id
    _last_scan_id = scan_id

    worker = threading.Thread(
        target=_run_scan_job,
        kwargs={
            "scan_id": scan_id,
            "root_path": scan_root,
            "full_rescan": full_rescan,
            "recursive": effective_recursive,
            "extensions": extensions,
        },
        daemon=True,
        name=f"music-scan-{scan_id}",
    )
    worker.start()

    return {
        "scan_id": scan_id,
        "status": "in_progress",
        "root_path": scan_root,
        "recursive": effective_recursive,
        "full_rescan": full_rescan,
        "extensions": extensions or sorted(DEFAULT_EXTENSIONS),
    }


def _scan_all_paths_sequential(paths: list[str], full_rescan: bool = False) -> None:
    for path in paths:
        while True:
            with _scan_lock:
                idle = not _active_scans
            if idle:
                break
            time.sleep(0.5)

        try:
            started = _start_scan(
                path=path,
                full_rescan=full_rescan,
                recursive=True,
                extensions=None,
            )
            print(f"[music-scan] scan_id={started['scan_id']} root={started['root_path']}")
        except HTTPException as exc:
            print(f"[music-scan] Omitido ({path}): {exc.detail}")
        except Exception as exc:
            print(f"[music-scan] Error ({path}): {exc}")


@app.on_event("startup")
def on_startup() -> None:
    should_auto_scan = bool(music_config.get("auto_scan_on_start", True))
    if not should_auto_scan:
        return

    paths = _current_library_paths()
    if not paths:
        return

    threading.Thread(
        target=_scan_all_paths_sequential,
        kwargs={"paths": paths, "full_rescan": False},
        daemon=True,
        name="auto-scan-all",
    ).start()


@app.get("/")
def read_root():
    return {
        "message": "Python Music Service online",
        "admin": "Desktop UI disponible con start_all.py",
    }


@app.get("/api/ai/status")
def read_status():
    return {
        "service": "FastAPI ML Service",
        "status": "online",
        "models_loaded": 3,
        "uptime_seconds": int(time.time() - _app_started_at),
    }


@app.get("/api/system/status")
def get_system_status():
    latest_scan = music_index.get_scan_run(_last_scan_id) if _last_scan_id else music_index.get_latest_scan_run()
    node = _probe_url(NODE_STATUS_URL)
    frontend = _probe_url(FRONTEND_STATUS_URL)

    return {
        "python": {
            "online": True,
            "uptime_seconds": int(time.time() - _app_started_at),
            "active_scans": len(_active_scans),
        },
        "node": node,
        "frontend": frontend,
        "latest_scan": latest_scan,
        "digitaldj_plugin": digitaldj_queue.stats(),
    }


@app.get("/api/music/config")
def get_music_config():
    paths = _current_library_paths()
    return {
        "library_paths": paths,
        "library_path": paths[0] if paths else "",
        "auto_scan_on_start": bool(music_config.get("auto_scan_on_start", True)),
        "mixxx_db_path": music_config.get("mixxx_db_path", MIXXX_DB_DEFAULT),
    }


@app.put("/api/music/config")
def update_music_config(request: MusicConfigRequest):
    if request.paths is not None:
        validated: list[str] = []
        for raw_path in request.paths:
            normalized = raw_path.strip()
            if not normalized:
                continue
            root = Path(normalized).expanduser().resolve()
            if not root.exists() or not root.is_dir():
                raise HTTPException(
                    status_code=400,
                    detail=f"Ruta no existe o no es carpeta: {root}",
                )
            validated.append(str(root))
        music_config["library_paths"] = validated
    elif request.path is not None:
        normalized_path = request.path.strip()
        if normalized_path:
            root = Path(normalized_path).expanduser().resolve()
            if not root.exists() or not root.is_dir():
                raise HTTPException(
                    status_code=400,
                    detail=f"La ruta no existe o no es carpeta: {root}",
                )
            music_config["library_paths"] = [str(root)]
        else:
            music_config["library_paths"] = []

    if request.auto_scan_on_start is not None:
        music_config["auto_scan_on_start"] = bool(request.auto_scan_on_start)
        
    if request.mixxx_db_path is not None:
        music_config["mixxx_db_path"] = request.mixxx_db_path.strip()

    _save_music_config(music_config)
    return get_music_config()


@app.post("/api/music/scan")
def start_music_scan(request: MusicScanRequest):
    return _start_scan(
        path=request.path,
        full_rescan=request.full_rescan,
        recursive=True,
        extensions=request.extensions,
    )


@app.post("/api/music/scan/all")
def start_all_scans(full_rescan: bool = False):
    paths = _current_library_paths()
    if not paths:
        raise HTTPException(status_code=400, detail="No hay rutas de biblioteca configuradas")

    threading.Thread(
        target=_scan_all_paths_sequential,
        kwargs={"paths": paths, "full_rescan": full_rescan},
        daemon=True,
        name="scan-all",
    ).start()

    return {
        "status": "in_progress",
        "paths": paths,
        "message": f"Escaneo iniciado para {len(paths)} carpeta(s)",
    }


@app.post("/api/music/queue")
def enqueue_music_track(request: MusicQueueRequest):
    track_path = _resolve_track_path(request.path)
    target = request.target.strip() or "automix-first"
    command = digitaldj_queue.enqueue_track(file_path=track_path, target=target)

    return {
        "status": "queued",
        "target": target,
        "command": command,
        "message": "Cancion encolada para el plugin de DigitalDJ",
        "playlist_file": str(digitaldj_queue.playlist_file),
    }


@app.get("/api/plugin/status")
def get_plugin_status():
    return digitaldj_queue.stats()


@app.get("/api/plugin/commands")
def list_plugin_commands(
    limit: int = Query(default=50, ge=1, le=500),
    status: str | None = Query(default=None),
):
    return {"commands": digitaldj_queue.list_commands(limit=limit, status=status)}


@app.get("/api/plugin/commands/next")
def pull_plugin_command():
    command = digitaldj_queue.pull_next_command()
    if command is None:
        return {"status": "empty", "command": None}

    return {"status": "ok", "command": command}


@app.post("/api/plugin/commands/{command_id}/ack")
def acknowledge_plugin_command(command_id: str, request: DigitalDJCommandAckRequest):
    command = digitaldj_queue.acknowledge_command(
        command_id,
        success=request.success,
        detail=request.detail,
    )
    if command is None:
        raise HTTPException(status_code=404, detail="No existe comando para ese id")

    return {"status": "ok", "command": command}


@app.get("/api/music/scan/latest")
def get_latest_scan_status():
    run = music_index.get_scan_run(_last_scan_id) if _last_scan_id else music_index.get_latest_scan_run()
    if run is None:
        return {
            "status": "not_started",
            "detail": "Todavia no se ha ejecutado ningun escaneo",
        }

    return run


@app.get("/api/music/scan/{scan_id}")
def get_scan_status(scan_id: str):
    run = music_index.get_scan_run(scan_id)
    if run is None:
        raise HTTPException(status_code=404, detail="No existe un escaneo con ese scan_id")

    return run


@app.get("/api/music/catalog")
def get_music_catalog(
    q: str = Query(default=""),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
    sort: str = Query(default="title"),
    include_inactive: bool = Query(default=False),
    root_path: str | None = Query(default=None),
    dedupe: bool = Query(default=True),
):
    return music_index.list_catalog(
        query=q,
        offset=offset,
        limit=limit,
        sort=sort,
        include_inactive=include_inactive,
        root_path=root_path,
        dedupe=dedupe,
    )


@app.get("/api/music/changes")
def get_music_changes(
    since: str | None = Query(default=None),
    limit: int = Query(default=200, ge=1, le=5000),
):
    return music_index.list_changes(since=since, limit=limit)

@app.get("/api/music/stats/tree")
def get_music_stats_tree(dedupe: bool = Query(default=True)):
    return music_index.get_catalog_tree(dedupe=dedupe)


@app.get("/api/mixxx/queue")
def get_mixxx_queue():
    mixxx_db_path = Path(music_config.get("mixxx_db_path", MIXXX_DB_DEFAULT))
    if not mixxx_db_path.exists():
        try:
            ensure_mixxx_db(mixxx_db_path)
        except Exception:
            return {"tracks": [], "total": 0, "db_found": False}

    try:
        conn = sqlite3.connect(str(mixxx_db_path), timeout=3.0)
        try:
            rows = conn.execute(
                """
                SELECT l.title, l.artist, tl.location, pt.position
                FROM PlaylistTracks pt
                JOIN library l ON l.id = pt.track_id
                JOIN track_locations tl ON tl.id = l.location
                WHERE pt.playlist_id = ?
                ORDER BY pt.position
                """,
                (AUTODJ_PLAYLIST_ID,),
            ).fetchall()
            tracks = [
                {
                    "position": r[3],
                    "title": r[0] or "",
                    "artist": r[1] or "",
                    "location": r[2] or "",
                }
                for r in rows
            ]
            return {"tracks": tracks, "total": len(tracks), "db_found": True}
        finally:
            conn.close()
    except Exception as exc:
        return {"tracks": [], "total": 0, "db_found": True, "error": str(exc)}

