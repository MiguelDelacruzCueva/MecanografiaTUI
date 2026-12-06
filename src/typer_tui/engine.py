"""Motor de estado de la sesión de mecanografía (desacoplado de la terminal)."""

from dataclasses import dataclass, field
from typing import Callable

from typer_tui.metrics import SessionMetrics, calculate_accuracy, calculate_wpm


@dataclass(slots=True)
class TypingSession:
    """Gestiona el texto objetivo, la entrada del usuario, errores y tiempos."""

    target_text: str
    allow_backspace: bool = True
    clock: Callable[[], float] = field(repr=False, default=lambda: 0.0)
    typed_chars: list[str] = field(default_factory=list, init=False)
    total_keystrokes: int = field(default=0, init=False)
    correct_keystrokes: int = field(default=0, init=False)
    start_time: float | None = field(default=None, init=False)
    end_time: float | None = field(default=None, init=False)

    def __post_init__(self) -> None:
        if not self.target_text:
            raise ValueError("target_text no puede estar vacío")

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
        """Indica si se completó la longitud del texto objetivo."""
        return len(self.typed_chars) >= len(self.target_text)

    def handle_char(self, char: str) -> None:
        """Registra un carácter escrito si la sesión sigue activa."""
        if self.is_finished or not char:
            return

        if self.start_time is None:
            self.start_time = self.clock()

        expected = self.target_text[self.cursor]
        self.total_keystrokes += 1
        if char == expected:
            self.correct_keystrokes += 1

        self.typed_chars.append(char)

        if self.is_finished:
            self.end_time = self.clock()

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
        return max(0.0, end - self.start_time)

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
        return SessionMetrics(
            wpm=calculate_wpm(correct_chars, elapsed),
            raw_wpm=calculate_wpm(self.total_keystrokes, elapsed),
            accuracy=calculate_accuracy(self.correct_keystrokes, self.total_keystrokes),
            elapsed_seconds=elapsed,
            correct_chars=correct_chars,
            error_chars=error_chars,
            total_keystrokes=self.total_keystrokes,
            correct_keystrokes=self.correct_keystrokes,
        )
