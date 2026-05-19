"""
mixxx_companion.py
==================
Companion para integración con Mixxx DJ.

Conecta el backend de my-modern-app con Mixxx de dos formas:
  1. MIDI SysEx  → envía el comando al script JS dentro de Mixxx en tiempo real
  2. SQLite      → escribe en la BD de Mixxx como respaldo para cuando reinicie

Sin automatización de teclado. Opera completamente en segundo plano.

Uso:
  python mixxx_companion.py
  python mixxx_companion.py --backend-url http://127.0.0.1:3000
  python mixxx_companion.py --once
"""

from __future__ import annotations

import argparse
import ctypes
import ctypes.wintypes
import io
import json
import sqlite3
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from mixxx_db_init import ensure_mixxx_db

# Force UTF-8 output on Windows to avoid charmap encoding errors
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

# ── Rutas por defecto ─────────────────────────────────────────────────────────

MIXXX_DB_DEFAULT = Path.home() / "AppData" / "Local" / "Mixxx" / "mixxxdb.sqlite"
AUTODJ_PLAYLIST_ID = 1

# ── Configuración ──────────────────────────────────────────────────────────────

DEFAULT_BACKEND_URL = "http://127.0.0.1:3000"
DEFAULT_POLL_INTERVAL_MS = 1000

SYSEX_MANUFACTURER_ID = 0x7D  # ID para uso educativo/desarrollo

_FIRST_TARGETS = {"automix-first", "automix_next", "automix-add-next", "playlist-first"}


# ── Control de ventana Mixxx (skip_next via Shift+F10) ────────────────────────

_VK_SHIFT = 0x10
_VK_F10   = 0x79
_KEYEVENTF_KEYUP = 0x0002
_INPUT_KEYBOARD  = 1


class _KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk",         ctypes.c_ushort),
        ("wScan",       ctypes.c_ushort),
        ("dwFlags",     ctypes.c_ulong),
        ("time",        ctypes.c_ulong),
        ("dwExtraInfo", ctypes.c_ulong),
    ]


class _INPUT_UNION(ctypes.Union):
    _fields_ = [("ki", _KEYBDINPUT)]


class _INPUT(ctypes.Structure):
    _fields_ = [("type", ctypes.c_ulong), ("_u", _INPUT_UNION)]


def _find_mixxx_hwnd() -> int | None:
    """Busca el handle de la ventana principal de Mixxx."""
    result: list[int] = []

    EnumProc = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.wintypes.HWND, ctypes.wintypes.LPARAM)

    def _cb(hwnd: int, _: int) -> bool:
        length = ctypes.windll.user32.GetWindowTextLengthW(hwnd)
        if length > 0:
            buf = ctypes.create_unicode_buffer(length + 1)
            ctypes.windll.user32.GetWindowTextW(hwnd, buf, length + 1)
            if "Mixxx" in buf.value and ctypes.windll.user32.IsWindowVisible(hwnd):
                result.append(hwnd)
        return True

    ctypes.windll.user32.EnumWindows(EnumProc(_cb), 0)
    return result[0] if result else None


def trigger_autodj_skip() -> bool:
    """
    Envía Shift+F10 a Mixxx (shortcut de skip_next en Auto DJ).
    Trae Mixxx al frente brevemente, envía la tecla, devuelve el foco.
    Retorna True si Mixxx fue encontrado y la tecla enviada.
    """
    hwnd = _find_mixxx_hwnd()
    if hwnd is None:
        return False

    user32 = ctypes.windll.user32
    prev = user32.GetForegroundWindow()

    user32.SetForegroundWindow(hwnd)
    time.sleep(0.06)

    def _key(vk: int, up: bool = False) -> _INPUT:
        inp = _INPUT()
        inp.type = _INPUT_KEYBOARD
        inp._u.ki.wVk = vk
        inp._u.ki.dwFlags = _KEYEVENTF_KEYUP if up else 0
        return inp

    seq = (_INPUT * 4)(
        _key(_VK_SHIFT),
        _key(_VK_F10),
        _key(_VK_F10, up=True),
        _key(_VK_SHIFT, up=True),
    )
    user32.SendInput(4, seq, ctypes.sizeof(_INPUT))
    time.sleep(0.06)

    if prev and prev != hwnd:
        user32.SetForegroundWindow(prev)

    return True


# ── Logging ────────────────────────────────────────────────────────────────────

def _timestamp() -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S")


def _log(level: str, message: str) -> None:
    print(f"[{_timestamp()}] [{level}] {message}", flush=True)


# ── HTTP helpers ───────────────────────────────────────────────────────────────

def _http_json(
    method: str,
    url: str,
    payload: dict[str, Any] | None = None,
    timeout: float = 3.0,
) -> tuple[bool, int | None, dict[str, Any]]:
    headers: dict[str, str] = {"Accept": "application/json"}
    body: bytes | None = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, method=method, data=body, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="ignore")
            data: Any = {}
            if raw.strip():
                try:
                    data = json.loads(raw)
                except json.JSONDecodeError:
                    data = {"raw": raw}
            return True, resp.status, data if isinstance(data, dict) else {"payload": data}
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="ignore")
        data = {}
        try:
            data = json.loads(raw)
        except Exception:
            data = {"raw": raw}
        return False, exc.code, data if isinstance(data, dict) else {"payload": data}
    except Exception as exc:
        return False, None, {"detail": str(exc)}


# ── MIDI SysEx ─────────────────────────────────────────────────────────────────

class MidiSender:
    """Envía mensajes MIDI SysEx al puerto virtual MyModernApp (loopMIDI)."""

    MIDI_PORT_NAME = "MyModernApp"

    def __init__(self) -> None:
        self._port: Any = None
        self._rtmidi: Any = None
        self._connect()

    def _connect(self) -> None:
        try:
            import rtmidi  # type: ignore[import]
            self._rtmidi = rtmidi
            out = rtmidi.MidiOut()
            ports = out.get_ports()
            _log("INFO", f"Puertos MIDI OUT disponibles: {ports}")
            for i, name in enumerate(ports):
                if self.MIDI_PORT_NAME in name:
                    out.open_port(i)
                    self._port = out
                    _log("INFO", f"Puerto MIDI abierto: {name}")
                    return
            _log("WARN", f"Puerto MIDI '{self.MIDI_PORT_NAME}' no encontrado - solo SQLite")
        except ImportError:
            _log("WARN", "python-rtmidi no instalado - instala con: pip install python-rtmidi")
        except Exception as exc:
            _log("WARN", f"Error abriendo puerto MIDI: {exc}")

    def send_command(self, command: dict[str, Any]) -> bool:
        if self._port is None:
            return False
        try:
            # CC#1 ch1 val=1 — diagnóstico: si llega a Mixxx, el MIDI routing funciona
            self._port.send_message([0xB0, 0x01, 0x01])

            # SysEx con el payload JSON completo
            json_str = json.dumps(command, ensure_ascii=True, separators=(",", ":"))
            json_bytes = list(json_str.encode("ascii"))
            sysex = [0xF0, SYSEX_MANUFACTURER_ID] + json_bytes + [0xF7]
            self._port.send_message(sysex)
            _log("INFO", f"CC#1 + SysEx enviados ({len(sysex)} bytes)")
            return True
        except Exception as exc:
            _log("WARN", f"Error enviando MIDI: {exc}")
            return False

    def is_available(self) -> bool:
        return self._port is not None


# ── SQLite helpers ─────────────────────────────────────────────────────────────

def _read_metadata(file_path: str) -> dict[str, Any]:
    path = Path(file_path)
    result: dict[str, Any] = {
        "title": path.stem,
        "artist": "",
        "duration": 0.0,
        "filetype": path.suffix.lstrip(".").lower() or "?",
    }
    try:
        import mutagen  # type: ignore[import]
        audio = mutagen.File(file_path)
        if audio is None:
            return result
        if hasattr(audio, "info") and hasattr(audio.info, "length"):
            result["duration"] = float(audio.info.length)
        tags = audio.tags or {}
        for title_key in ("TIT2", "title", "\xa9nam", "TITLE"):
            if title_key in tags:
                val = tags[title_key]
                text = str(val[0] if hasattr(val, "__iter__") and not isinstance(val, str) else val).strip()
                if text:
                    result["title"] = text
                break
        for artist_key in ("TPE1", "artist", "\xa9ART", "ARTIST"):
            if artist_key in tags:
                val = tags[artist_key]
                result["artist"] = str(val[0] if hasattr(val, "__iter__") and not isinstance(val, str) else val).strip()
                break
    except Exception:
        pass
    return result


class MixxxDB:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=5.0)
        conn.execute("PRAGMA journal_mode=WAL")
        return conn

    def ensure_track(self, file_path: str) -> int:
        path = Path(file_path)
        # Mixxx stores paths with forward slashes on Windows; normalise before lookup
        norm_path = file_path.replace("\\", "/")
        conn = self._connect()
        try:
            row = conn.execute(
                "SELECT id FROM track_locations WHERE location = ? OR location = ?",
                (norm_path, file_path),
            ).fetchone()
            if row:
                location_id: int = row[0]
            else:
                try:
                    filesize = path.stat().st_size
                except OSError:
                    filesize = 0
                norm_dir = str(path.parent).replace("\\", "/")
                conn.execute(
                    """INSERT INTO track_locations
                       (location, filename, directory, filesize, fs_deleted, needs_verification)
                       VALUES (?, ?, ?, ?, 0, 0)""",
                    (norm_path, path.name, norm_dir, filesize),
                )
                conn.commit()
                location_id = conn.execute(
                    "SELECT id FROM track_locations WHERE location = ?", (norm_path,)
                ).fetchone()[0]

            row = conn.execute(
                "SELECT id FROM library WHERE location = ?", (location_id,)
            ).fetchone()
            if row:
                return row[0]

            meta = _read_metadata(file_path)
            conn.execute(
                """INSERT INTO library
                   (artist, title, duration, location, filetype,
                    mixxx_deleted, played, header_parsed, timesplayed, rating)
                   VALUES (?, ?, ?, ?, ?, 0, 0, 0, 0, 0)""",
                (meta["artist"], meta["title"], meta["duration"], location_id, meta["filetype"]),
            )
            conn.commit()
            return conn.execute(
                "SELECT id FROM library WHERE location = ?", (location_id,)
            ).fetchone()[0]
        finally:
            conn.close()

    def add_to_autodj(self, track_id: int, position: str = "end") -> None:
        conn = self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE")
            existing = conn.execute(
                "SELECT id, position FROM PlaylistTracks WHERE playlist_id = ? AND track_id = ?",
                (AUTODJ_PLAYLIST_ID, track_id),
            ).fetchone()

            if position in ("first", "next"):
                if existing:
                    old_pos = existing[1]
                    conn.execute(
                        "UPDATE PlaylistTracks SET position = position - 1 WHERE playlist_id = ? AND position > ?",
                        (AUTODJ_PLAYLIST_ID, old_pos),
                    )
                    conn.execute("DELETE FROM PlaylistTracks WHERE id = ?", (existing[0],))
                conn.execute(
                    "UPDATE PlaylistTracks SET position = position + 1 WHERE playlist_id = ?",
                    (AUTODJ_PLAYLIST_ID,),
                )
                conn.execute(
                    "INSERT INTO PlaylistTracks (playlist_id, track_id, position, pl_datetime_added) VALUES (?, ?, 1, datetime('now'))",
                    (AUTODJ_PLAYLIST_ID, track_id),
                )
            else:
                max_row = conn.execute(
                    "SELECT MAX(position) FROM PlaylistTracks WHERE playlist_id = ?",
                    (AUTODJ_PLAYLIST_ID,),
                ).fetchone()
                new_pos = (max_row[0] or 0) + 1
                conn.execute(
                    "INSERT INTO PlaylistTracks (playlist_id, track_id, position, pl_datetime_added) VALUES (?, ?, ?, datetime('now'))",
                    (AUTODJ_PLAYLIST_ID, track_id, new_pos),
                )
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def queue_length(self) -> int:
        conn = self._connect()
        try:
            row = conn.execute(
                "SELECT COUNT(*) FROM PlaylistTracks WHERE playlist_id = ?",
                (AUTODJ_PLAYLIST_ID,),
            ).fetchone()
            return row[0] if row else 0
        finally:
            conn.close()


# ── Companion ──────────────────────────────────────────────────────────────────

class MixxxCompanion:
    def __init__(
        self,
        backend_url: str,
        db: MixxxDB,
        midi: MidiSender,
        poll_interval_ms: int,
    ) -> None:
        self.backend_url = backend_url.rstrip("/")
        self.db = db
        self.midi = midi
        self.poll_interval = poll_interval_ms / 1000.0
        self.next_url = f"{self.backend_url}/api/plugin/commands/next"

    def _ack(self, command_id: str, success: bool, detail: str) -> None:
        url = f"{self.backend_url}/api/plugin/commands/{command_id}/ack"
        ok, status, _ = _http_json("POST", url, {"success": success, "detail": detail})
        if not ok:
            _log("ERROR", f"ACK fallido ({command_id}) [{status}]")

    def run_once(self) -> bool:
        ok, status, payload = _http_json("GET", self.next_url)
        if not ok:
            _log("ERROR", f"No se pudo obtener comando ({status}): {payload}")
            return False

        command = payload.get("command")
        if command is None:
            return True

        if not isinstance(command, dict):
            return False

        command_id = str(command.get("id", "")).strip()
        if not command_id:
            return False

        command_type = str(command.get("type", "")).strip().lower()
        file_path = str(command.get("file_path", "")).strip()
        target = str(command.get("target", "end")).strip().lower()

        if command_type != "load_and_play":
            self._ack(command_id, False, f"Tipo no soportado: {command_type}")
            return False

        if not file_path:
            self._ack(command_id, False, "Comando sin file_path")
            return False

        if not Path(file_path).exists():
            self._ack(command_id, False, f"Archivo no encontrado: {file_path}")
            return False

        position = "first" if target in _FIRST_TARGETS else "end"
        track_name = Path(file_path).name

        try:
            _log("INFO", f"Procesando: {track_name} -> {position}")

            # 1. SQLite: persistencia para cuando Mixxx reinicie
            track_id = self.db.ensure_track(file_path)
            self.db.add_to_autodj(track_id, position)
            queue_len = self.db.queue_length()
            _log("INFO", f"SQLite OK - {track_name} en BD (cola total: {queue_len})")

            # 2. Skip inmediato en Mixxx via Shift+F10 (Auto DJ skip_next)
            #    Solo aplica cuando la cancion va al inicio de la cola
            if position in ("first", "next"):
                skip_ok = trigger_autodj_skip()
                if skip_ok:
                    _log("INFO", "Shift+F10 enviado a Mixxx -> skip_next activado")
                else:
                    _log("WARN", "Mixxx no encontrado - skip manual necesario")

            # 3. MIDI SysEx (complementario, puede fallar sin efecto)
            midi_payload = {
                "id": command_id,
                "type": "load_and_play",
                "file_path": file_path,
                "target": target,
            }
            self.midi.send_command(midi_payload)

            detail = f"'{track_name}' en cola (posicion: {position}, total BD: {queue_len})"
            self._ack(command_id, True, detail)
            return True

        except sqlite3.OperationalError as exc:
            detail = f"Error de BD Mixxx: {exc}"
            _log("ERROR", detail)
            self._ack(command_id, False, detail)
            return False
        except Exception as exc:
            detail = f"Error inesperado: {exc}"
            _log("ERROR", detail)
            self._ack(command_id, False, detail)
            return False

    def run(self) -> None:
        _log("INFO", f"Mixxx Companion iniciado | backend={self.backend_url}")
        _log("INFO", f"BD Mixxx: {self.db.db_path}")

        if not self.db.db_path.exists():
            _log("INFO", f"BD de Mixxx no encontrada, creando: {self.db.db_path}")
            try:
                ensure_mixxx_db(self.db.db_path)
                _log("INFO", "BD de Mixxx creada exitosamente con esquema compatible")
            except Exception as exc:
                _log("ERROR", f"No se pudo crear la BD de Mixxx: {exc}")
                sys.exit(1)

        try:
            q = self.db.queue_length()
            _log("INFO", f"Auto DJ actual: {q} canciones en cola")
        except Exception as exc:
            _log("WARN", f"No se pudo leer cola: {exc}")

        midi_status = "activo" if self.midi.is_available() else "no disponible (solo SQLite)"
        _log("INFO", f"Canal MIDI SysEx: {midi_status}")
        _log("INFO", "Escuchando comandos en segundo plano...")

        while True:
            try:
                self.run_once()
            except KeyboardInterrupt:
                _log("INFO", "Detenido.")
                break
            except Exception as exc:
                _log("ERROR", f"Error no controlado: {exc}")
            time.sleep(self.poll_interval)


# ── Entry point ────────────────────────────────────────────────────────────────

def main() -> int:
    parser = argparse.ArgumentParser(description="Mixxx companion para my-modern-app")
    parser.add_argument("--backend-url", default=DEFAULT_BACKEND_URL)
    parser.add_argument("--db-path", default=str(MIXXX_DB_DEFAULT))
    parser.add_argument("--poll-interval", type=int, default=DEFAULT_POLL_INTERVAL_MS)
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()

    db   = MixxxDB(Path(args.db_path))
    midi = MidiSender()
    companion = MixxxCompanion(
        backend_url=args.backend_url,
        db=db,
        midi=midi,
        poll_interval_ms=args.poll_interval,
    )

    if args.once:
        return 0 if companion.run_once() else 1

    companion.run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
