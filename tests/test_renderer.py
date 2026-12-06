"""Pruebas unitarias para renderizado MVP y decodificación de teclas."""

from typer_tui.engine import TypingSession
from typer_tui.renderer import (
    MenuState,
    render_history_screen,
    render_menu_screen,
    render_results_screen,
    render_typing_screen,
    render_wpm_chart,
    wrap_colored_text,
)
from typer_tui.terminal import _decode_posix_escape_seq, _decode_windows_extended


def test_wrap_colored_text_preserves_utf8_characters() -> None:
    text = "hola mundo ñandú"
    statuses = ["correct"] * 4 + ["current"] + ["pending"] * (len(text) - 5)
    lines = wrap_colored_text(text, statuses, max_width=10)
    assert len(lines) >= 2
    joined = "".join(lines)
    assert "hola" in joined
    assert "ñandú" in joined


def test_render_menu_typing_results_and_history() -> None:
    menu_frame = render_menu_screen(MenuState(), cols=80, total_sessions=3)
    assert "Test rápido" in menu_frame
    assert "Palabras" in menu_frame
    assert "Citas" in menu_frame
    assert "3 sesiones guardadas" in menu_frame

    session = TypingSession(target_text="hola")
    typing_frame = render_typing_screen(session, "Palabras (25)", "es", cols=80, rows=24)
    assert "Palabras (25)" in typing_frame
    assert "Empieza a escribir" in typing_frame

    for ch in "hola":
        session.handle_char(ch)
    results_frame = render_results_screen(
        session.metrics(),
        "Palabras (25)",
        "es",
        cols=80,
        saved_path="/tmp/history.json",
    )
    assert "WPM:" in results_frame
    assert "Consistencia:" in results_frame
    assert "/tmp/history.json" in results_frame

    history_frame = render_history_screen(
        [
            {
                "timestamp": "2026-12-06T11:30:00",
                "mode": "quick_test",
                "language": "es",
                "wpm": 55.2,
                "accuracy": 97.1,
                "consistency": 89.0,
            }
        ],
        "/tmp/history.json",
        cols=80,
        rows=24,
    )
    assert "Historial y estadísticas" in history_frame
    assert "55.2" in history_frame


def test_render_wpm_chart_downsamples_long_series() -> None:
    chart_lines = render_wpm_chart([40.0 + (i % 15) for i in range(60)], max_width=60)
    assert len(chart_lines) == 6
    assert "WPM por segundo" in chart_lines[0]


def test_arrow_key_decoders_cross_platform() -> None:
    assert _decode_windows_extended("H").kind == "up"
    assert _decode_windows_extended("P").kind == "down"
    assert _decode_windows_extended("K").kind == "left"
    assert _decode_windows_extended("M").kind == "right"

    assert _decode_posix_escape_seq("[A").kind == "up"
    assert _decode_posix_escape_seq("[B").kind == "down"
    assert _decode_posix_escape_seq("[C").kind == "right"
    assert _decode_posix_escape_seq("[D").kind == "left"
