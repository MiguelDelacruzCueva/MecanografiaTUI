"""Cálculo de métricas de mecanografía (WPM, WPM bruto, precisión)."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class SessionMetrics:
    """Resultados calculados al finalizar una sesión de escritura."""

    wpm: float
    raw_wpm: float
    accuracy: float
    elapsed_seconds: float
    correct_chars: int
    error_chars: int
    total_keystrokes: int
    correct_keystrokes: int


def calculate_wpm(char_count: int, elapsed_seconds: float) -> float:
    """Calcula palabras por minuto usando el estándar de 5 caracteres por palabra."""
    if char_count <= 0 or elapsed_seconds <= 0:
        return 0.0
    minutes = elapsed_seconds / 60.0
    return (char_count / 5.0) / minutes


def calculate_accuracy(correct_keystrokes: int, total_keystrokes: int) -> float:
    """Calcula el porcentaje de precisión sobre el total de pulsaciones."""
    if total_keystrokes <= 0:
        return 100.0
    clamped = max(0, min(correct_keystrokes, total_keystrokes))
    return (clamped / total_keystrokes) * 100.0
