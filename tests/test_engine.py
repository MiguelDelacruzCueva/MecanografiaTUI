"""Pruebas unitarias para el motor de sesión de mecanografía."""

import pytest

from typer_tui.engine import TypingSession


class FakeClock:
    """Reloj determinista para probar tiempos de sesión."""

    def __init__(self) -> None:
        self.now = 100.0

    def __call__(self) -> float:
        return self.now


def test_session_statuses_and_completion_spanish_utf8() -> None:
    clock = FakeClock()
    session = TypingSession(target_text="ñá", clock=clock)

    assert not session.is_started
    assert not session.is_finished
    assert session.char_statuses() == ["current", "pending"]

    session.handle_char("ñ")
    assert session.is_started
    assert session.char_statuses() == ["correct", "current"]

    clock.now = 106.0  # 6 segundos = 0.1 minutos
    session.handle_char("x")  # error en 'á'

    assert session.is_finished
    assert session.char_statuses() == ["correct", "incorrect"]

    metrics = session.metrics()
    assert metrics.elapsed_seconds == pytest.approx(6.0)
    assert metrics.correct_chars == 1
    assert metrics.error_chars == 1
    assert metrics.accuracy == pytest.approx(50.0)
    assert metrics.wpm == pytest.approx(2.0)
    assert metrics.raw_wpm == pytest.approx(4.0)
    assert metrics.errors_by_key == {"á": 1}


def test_backspace_enabled_and_disabled() -> None:
    clock = FakeClock()
    s_allow = TypingSession(target_text="abc", allow_backspace=True, clock=clock)
    s_allow.handle_char("z")
    s_allow.handle_backspace()
    s_allow.handle_char("a")
    assert s_allow.typed_chars == ["a"]
    assert s_allow.total_keystrokes == 2
    assert s_allow.correct_keystrokes == 1

    s_strict = TypingSession(target_text="abc", allow_backspace=False, clock=clock)
    s_strict.handle_char("z")
    s_strict.handle_backspace()
    assert s_strict.typed_chars == ["z"]


def test_timed_session_timeout_and_extension() -> None:
    clock = FakeClock()
    session = TypingSession(target_text="uno dos", time_limit=5.0, clock=clock)
    assert session.remaining_seconds() == pytest.approx(5.0)

    session.extend_text("tres cuatro")
    assert session.target_text == "uno dos tres cuatro"

    session.handle_char("u")
    clock.now = 103.0
    assert not session.check_timeout()
    assert session.remaining_seconds() == pytest.approx(2.0)

    clock.now = 105.5
    assert session.check_timeout()
    assert session.is_finished
    assert session.elapsed_seconds() == pytest.approx(5.0)
    assert session.remaining_seconds() == pytest.approx(0.0)


def test_empty_or_invalid_session_raises() -> None:
    with pytest.raises(ValueError):
        TypingSession(target_text="")
    with pytest.raises(ValueError):
        TypingSession(target_text="hola", time_limit=0.0)
