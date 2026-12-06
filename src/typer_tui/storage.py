"""Persistencia local del historial de sesiones en formato JSON."""

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import json
import os
from pathlib import Path
from typing import Any


@dataclass(frozen=True, slots=True)
class SessionRecord:
    """Registro serializable de una sesión completada."""

    timestamp: str
    mode: str
    language: str
    duration_setting: int | None
    word_count_setting: int | None
    allow_backspace: bool
    elapsed_seconds: float
    wpm: float
    raw_wpm: float
    accuracy: float
    consistency: float
    correct_chars: int
    error_chars: int
    errors_by_key: dict[str, int]
    wpm_per_second: list[float]

    @classmethod
    def from_metrics(
        cls,
        *,
        mode: str,
        language: str,
        duration_setting: int | None,
        word_count_setting: int | None,
        allow_backspace: bool,
        metrics: Any,
    ) -> "SessionRecord":
        """Construye un registro a partir de `SessionMetrics`."""
        now_iso = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
        return cls(
            timestamp=now_iso,
            mode=mode,
            language=language,
            duration_setting=duration_setting,
            word_count_setting=word_count_setting,
            allow_backspace=allow_backspace,
            elapsed_seconds=round(metrics.elapsed_seconds, 2),
            wpm=round(metrics.wpm, 2),
            raw_wpm=round(metrics.raw_wpm, 2),
            accuracy=round(metrics.accuracy, 2),
            consistency=round(metrics.consistency, 2),
            correct_chars=metrics.correct_chars,
            error_chars=metrics.error_chars,
            errors_by_key=dict(metrics.errors_by_key),
            wpm_per_second=[round(v, 1) for v in metrics.wpm_per_second],
        )


def get_history_path() -> Path:
    """Devuelve la ruta estándar del archivo JSON según el sistema operativo."""
    env_override = os.environ.get("TYPER_HISTORY_PATH")
    if env_override:
        return Path(env_override).expanduser()

    if os.name == "nt":
        appdata = os.environ.get("APPDATA")
        if appdata:
            return Path(appdata) / "typer" / "history.json"
    return Path.home() / ".typer" / "history.json"


def load_history(path: Path | None = None) -> list[dict[str, Any]]:
    """Carga el historial JSON desde disco; devuelve lista vacía si no existe o falla."""
    target = path or get_history_path()
    if not target.exists():
        return []
    try:
        raw = target.read_text(encoding="utf-8")
        data = json.loads(raw)
        if isinstance(data, list):
            return [item for item in data if isinstance(item, dict)]
    except (OSError, json.JSONDecodeError):
        return []
    return []


def append_session(record: SessionRecord, path: Path | None = None) -> Path:
    """Añade una sesión al archivo JSON local y devuelve la ruta guardada."""
    target = path or get_history_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    history = load_history(target)
    history.append(asdict(record))
    payload = json.dumps(history, ensure_ascii=False, indent=2)
    target.write_text(payload, encoding="utf-8")
    return target
