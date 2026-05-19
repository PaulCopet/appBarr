from __future__ import annotations

import json
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ACTIVE_STATUSES = {"pending", "in_progress"}
FINAL_STATUSES = {"done", "failed"}
IN_PROGRESS_REQUEUE_SECONDS = 120


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def parse_iso_datetime(value: str) -> datetime | None:
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None

    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)

    return parsed


class DigitalDJPluginQueue:
    """File-backed queue used by a DigitalDJ companion plugin."""

    def __init__(self, storage_dir: Path):
        self._storage_dir = storage_dir
        self._queue_file = storage_dir / "commands.json"
        self._playlist_file = storage_dir / "digitaldj_queue.m3u8"
        self._lock = threading.Lock()

        self._storage_dir.mkdir(parents=True, exist_ok=True)
        if not self._queue_file.exists():
            self._queue_file.write_text("[]\n", encoding="utf-8")
            self._write_playlist([])

    @property
    def queue_file(self) -> Path:
        return self._queue_file

    @property
    def playlist_file(self) -> Path:
        return self._playlist_file

    def _read_commands(self) -> list[dict[str, Any]]:
        try:
            payload = json.loads(self._queue_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return []

        if not isinstance(payload, list):
            return []

        normalized: list[dict[str, Any]] = []
        for item in payload:
            if isinstance(item, dict):
                normalized.append(item)
        return normalized

    def _write_commands(self, commands: list[dict[str, Any]]) -> None:
        self._queue_file.write_text(
            json.dumps(commands, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    def _write_playlist(self, commands: list[dict[str, Any]]) -> None:
        lines = ["#EXTM3U"]
        for command in commands:
            status = str(command.get("status", "")).strip().lower()
            if status not in ACTIVE_STATUSES:
                continue

            file_path = str(command.get("file_path", "")).strip()
            if not file_path:
                continue

            title = str(command.get("title", "")).strip() or Path(file_path).stem
            lines.append(f"#EXTINF:-1,{title}")
            lines.append(file_path)

        self._playlist_file.write_text("\n".join(lines) + "\n", encoding="utf-8")

    def _recover_stale_in_progress(self, commands: list[dict[str, Any]]) -> bool:
        now = datetime.now(timezone.utc)
        changed = False

        for command in commands:
            status = str(command.get("status", "")).strip().lower()
            if status != "in_progress":
                continue

            picked_raw = str(command.get("picked_at", "")).strip()
            picked_at = parse_iso_datetime(picked_raw)

            if picked_at is None:
                command["status"] = "pending"
                command["requeued_at"] = utc_now_iso()
                changed = True
                continue

            elapsed = (now - picked_at).total_seconds()
            if elapsed >= IN_PROGRESS_REQUEUE_SECONDS:
                command["status"] = "pending"
                command["requeued_at"] = utc_now_iso()
                changed = True

        return changed

    def enqueue_track(
        self,
        file_path: str,
        title: str | None = None,
        *,
        target: str = "automix-first",
    ) -> dict[str, Any]:
        with self._lock:
            commands = self._read_commands()
            normalized_target = target.strip().lower() or "automix-first"
            priority = "front" if normalized_target.endswith("-first") else "back"

            command = {
                "id": f"cmd-{uuid.uuid4().hex[:12]}",
                "type": "load_and_play",
                "file_path": file_path,
                "title": title or Path(file_path).stem,
                "target": normalized_target,
                "priority": priority,
                "status": "pending",
                "created_at": utc_now_iso(),
            }

            if priority == "front":
                commands.insert(0, command)
            else:
                commands.append(command)

            self._write_commands(commands)
            self._write_playlist(commands)
            return command

    def pull_next_command(self) -> dict[str, Any] | None:
        with self._lock:
            commands = self._read_commands()

            recovered = self._recover_stale_in_progress(commands)
            if recovered:
                self._write_commands(commands)
                self._write_playlist(commands)

            for command in commands:
                if str(command.get("status", "")).strip().lower() != "pending":
                    continue

                command["status"] = "in_progress"
                command["picked_at"] = utc_now_iso()
                self._write_commands(commands)
                self._write_playlist(commands)
                return command

            return None

    def acknowledge_command(
        self,
        command_id: str,
        *,
        success: bool,
        detail: str | None = None,
    ) -> dict[str, Any] | None:
        with self._lock:
            commands = self._read_commands()
            for command in commands:
                current_id = str(command.get("id", "")).strip()
                if current_id != command_id:
                    continue

                command["status"] = "done" if success else "failed"
                command["acknowledged_at"] = utc_now_iso()
                if detail:
                    command["detail"] = detail

                self._write_commands(commands)
                self._write_playlist(commands)
                return command

            return None

    def list_commands(self, *, limit: int = 50, status: str | None = None) -> list[dict[str, Any]]:
        with self._lock:
            commands = self._read_commands()

        normalized_status = status.strip().lower() if status else ""
        if normalized_status:
            commands = [
                command
                for command in commands
                if str(command.get("status", "")).strip().lower() == normalized_status
            ]

        if limit <= 0:
            return []

        commands_sorted = sorted(
            commands,
            key=lambda command: str(command.get("created_at", "")),
            reverse=True,
        )
        return commands_sorted[:limit]

    def stats(self) -> dict[str, Any]:
        with self._lock:
            commands = self._read_commands()

        counters: dict[str, int] = {
            "pending": 0,
            "in_progress": 0,
            "done": 0,
            "failed": 0,
        }

        for command in commands:
            status = str(command.get("status", "")).strip().lower()
            if status in counters:
                counters[status] += 1

        counters["total"] = len(commands)
        counters["active"] = counters["pending"] + counters["in_progress"]

        return {
            "queue_file": str(self._queue_file),
            "playlist_file": str(self._playlist_file),
            "counts": counters,
        }
