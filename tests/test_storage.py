"""Pruebas unitarias para persistencia local del historial en JSON."""

import os
from pathlib import Path

from typer_tui.metrics import SessionMetrics
from typer_tui.storage import (
    SessionRecord,
    append_session,
    get_history_path,
    load_history,
)


def test_append_and_load_history_roundtrip(tmp_path: Path) -> None:
    history_file = tmp_path / "typer" / "history.json"
    metrics = SessionMetrics(
        wpm=64.5,
        raw_wpm=68.0,
        accuracy=96.2,
        elapsed_seconds=30.0,
        correct_chars=161,
        error_chars=4,
        total_keystrokes=170,
        correct_keystrokes=164,
        consistency=88.4,
        wpm_per_second=(60.0, 66.0, 67.5),
        errors_by_key={"ñ": 2, "á": 1},
    )
    record = SessionRecord.from_metrics(
        mode="quick_test",
        language="es",
        duration_setting=30,
        word_count_setting=None,
        allow_backspace=True,
        metrics=metrics,
    )

    saved_path = append_session(record, path=history_file)
    assert saved_path == history_file
    assert history_file.exists()

    loaded = load_history(history_file)
    assert len(loaded) == 1
    assert loaded[0]["mode"] == "quick_test"
    assert loaded[0]["language"] == "es"
    assert loaded[0]["wpm"] == 64.5
    assert loaded[0]["errors_by_key"] == {"ñ": 2, "á": 1}


def test_load_history_handles_corrupt_json(tmp_path: Path) -> None:
    corrupt = tmp_path / "broken.json"
    corrupt.write_text("{not valid json", encoding="utf-8")
    assert load_history(corrupt) == []


def test_get_history_path_respects_env_and_platform(monkeypatch, tmp_path: Path) -> None:
    custom = tmp_path / "custom_hist.json"
    monkeypatch.setenv("TYPER_HISTORY_PATH", str(custom))
    assert get_history_path() == custom

    monkeypatch.delenv("TYPER_HISTORY_PATH", raising=False)
    path = get_history_path()
    assert path.name == "history.json"
    if os.name == "nt":
        assert path.parent.name == "typer"
    else:
        assert path.parent.name == ".typer"
