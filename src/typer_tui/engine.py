"""Motor de estado de la sesión de mecanografía (desacoplado de la terminal)."""

from dataclasses import dataclass, field
from typing import Callable

from typer_tui.metrics import (
    SessionMetrics,
    calculate_accuracy,
    calculate_consistency,
    calculate_wpm,
    compute_wpm_per_second,
)


@dataclass(slots=True)
class TypingSession:
    """Gestiona el texto objetivo, entrada del usuario, temporizador y métricas."""

    target_text: str
    allow_backspace: bool = True
    time_limit: float | None = None
    clock: Callable[[], float] = field(repr=False, default=lambda: 0.0)
    typed_chars: list[str] = field(default_factory=list, init=False)
    total_keystrokes: int = field(default=0, init=False)
    correct_keystrokes: int = field(default=0, init=False)
    errors_by_key: dict[str, int] = field(default_factory=dict, init=False)
    correct_per_second: dict[int, int] = field(default_factory=dict, init=False)
    start_time: float | None = field(default=None, init=False)
    end_time: float | None = field(default=None, init=False)
    _timed_out: bool = field(default=False, init=False)

    def __post_init__(self) -> None:
        if not self.target_text:
            raise ValueError("target_text no puede estar vacío")
        if self.time_limit is not None and self.time_limit <= 0:
            raise ValueError("time_limit debe ser positivo")

    @property
    def cursor(self) -> int:
        """Índice del siguiente carácter que debe escribir el usuario."""
        return len(self.typed_chars)

    @property
    def is_started(self) -> bool:
        """Indica si el usuario ya realizó la primera pulsación."""
        return self.start_time is not None

    @property
    def is_finished(self) -> bool:
        """Indica si la sesión terminó por completar el texto o agotar el tiempo."""
        return self._timed_out or len(self.typed_chars) >= len(self.target_text)

    @property
    def remaining_target_chars(self) -> int:
        """Cantidad de caracteres pendientes en el buffer actual."""
        return max(0, len(self.target_text) - len(self.typed_chars))

    def extend_text(self, extra_text: str) -> None:
        """Añade más palabras al texto objetivo (útil en modo contrarreloj)."""
        cleaned = extra_text.strip()
        if cleaned:
            self.target_text = f"{self.target_text} {cleaned}"

    def check_timeout(self) -> bool:
        """Comprueba si se agotó el temporizador y cierra la sesión si corresponde."""
        if self.time_limit is None or self.start_time is None or self.is_finished:
            return self._timed_out
        if self.clock() - self.start_time >= self.time_limit:
            self._timed_out = True
            self.end_time = self.start_time + self.time_limit
            return True
        return False

    def remaining_seconds(self) -> float | None:
        """Devuelve los segundos restantes si hay límite de tiempo, o None."""
        if self.time_limit is None:
            return None
        if self.start_time is None:
            return self.time_limit
        return max(0.0, self.time_limit - self.elapsed_seconds())

    def handle_char(self, char: str) -> None:
        """Registra un carácter escrito si la sesión sigue activa."""
        if self.check_timeout() or self.is_finished or not char:
            return

        now = self.clock()
        if self.start_time is None:
            self.start_time = now

        expected = self.target_text[self.cursor]
        self.total_keystrokes += 1
        bucket = max(0, int(now - self.start_time))

        if char == expected:
            self.correct_keystrokes += 1
            self.correct_per_second[bucket] = self.correct_per_second.get(bucket, 0) + 1
        else:
            key_label = "espacio" if expected == " " else expected
            self.errors_by_key[key_label] = self.errors_by_key.get(key_label, 0) + 1

        self.typed_chars.append(char)

        if len(self.typed_chars) >= len(self.target_text):
            self.end_time = now

    def handle_backspace(self) -> None:
        """Elimina el último carácter escrito si está permitido."""
        if not self.allow_backspace or self.is_finished or not self.typed_chars:
            return
        self.typed_chars.pop()

    def elapsed_seconds(self) -> float:
        """Devuelve los segundos transcurridos desde la primera tecla."""
        if self.start_time is None:
            return 0.0
        end = self.end_time if self.end_time is not None else self.clock()
        elapsed = max(0.0, end - self.start_time)
        if self.time_limit is not None:
            return min(elapsed, self.time_limit)
        return elapsed

    def word_progress(self) -> tuple[int, int]:
        """Devuelve (palabras_completadas, total_palabras) según el cursor actual."""
        total_words = len(self.target_text.split(" "))
        typed_prefix = self.target_text[: self.cursor]
        completed = typed_prefix.count(" ")
        if self.is_finished and not self._timed_out:
            completed = total_words
        return min(completed, total_words), total_words

    def char_statuses(self) -> list[str]:
        """Devuelve el estado visual de cada posición del texto objetivo.

        Estados posibles: 'correct', 'incorrect', 'current', 'pending'.
        """
        statuses: list[str] = []
        typed_len = len(self.typed_chars)
        for idx, expected in enumerate(self.target_text):
            if idx < typed_len:
                statuses.append("correct" if self.typed_chars[idx] == expected else "incorrect")
            elif idx == typed_len:
                statuses.append("current")
            else:
                statuses.append("pending")
        return statuses

    def metrics(self) -> SessionMetrics:
        """Calcula las métricas actuales o finales de la sesión."""
        elapsed = self.elapsed_seconds()
        correct_chars = sum(
            1
            for typed, expected in zip(self.typed_chars, self.target_text)
            if typed == expected
        )
        error_chars = len(self.typed_chars) - correct_chars
        wpm_series = compute_wpm_per_second(self.correct_per_second, elapsed)
        consistency = calculate_consistency(wpm_series)

        return SessionMetrics(
            wpm=calculate_wpm(correct_chars, elapsed),
            raw_wpm=calculate_wpm(self.total_keystrokes, elapsed),
            accuracy=calculate_accuracy(self.correct_keystrokes, self.total_keystrokes),
            elapsed_seconds=elapsed,
            correct_chars=correct_chars,
            error_chars=error_chars,
            total_keystrokes=self.total_keystrokes,
            correct_keystrokes=self.correct_keystrokes,
            consistency=consistency,
            wpm_per_second=wpm_series,
            errors_by_key=dict(self.errors_by_key),
        )
