"""Pruebas unitarias para el renderizado y envoltura de texto."""

from typer_tui.engine import TypingSession
from typer_tui.renderer import render_results_screen, render_typing_screen, wrap_colored_text


def test_wrap_colored_text_preserves_utf8_characters() -> None:
    text = "hola mundo ñandú"
    statuses = ["correct"] * 4 + ["current"] + ["pending"] * (len(text) - 5)
    lines = wrap_colored_text(text, statuses, max_width=10)
    assert len(lines) >= 2
    joined = "".join(lines)
    assert "hola" in joined
    assert "ñandú" in joined


def test_render_screens_include_expected_sections() -> None:
    session = TypingSession(target_text="hola")
    typing_frame = render_typing_screen(session, cols=80)
    assert "Fase 0" in typing_frame
    assert "Empieza a escribir" in typing_frame

    session.handle_char("h")
    session.handle_char("o")
    session.handle_char("l")
    session.handle_char("a")
    results_frame = render_results_screen(session.metrics(), "hola", cols=80)
    assert "¡Frase completada!" in results_frame
    assert "WPM:" in results_frame
    assert "Precisión:" in results_frame
