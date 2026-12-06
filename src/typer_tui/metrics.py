"""Cálculo de métricas de mecanografía (WPM, WPM bruto, precisión, consistencia)."""

from dataclasses import dataclass, field
import math


@dataclass(frozen=True, slots=True)
class SessionMetrics:
    """Resultados calculados al finalizar o consultar una sesión de escritura."""

    wpm: float
    raw_wpm: float
    accuracy: float
    elapsed_seconds: float
    correct_chars: int
    error_chars: int
    total_keystrokes: int
    correct_keystrokes: int
    consistency: float = 100.0
    wpm_per_second: tuple[float, ...] = field(default_factory=tuple)
    errors_by_key: dict[str, int] = field(default_factory=dict)

    def top_missed_keys(self, limit: int = 5) -> list[tuple[str, int]]:
        """Devuelve las teclas con más errores ordenadas de mayor a menor."""
        return sorted(
            self.errors_by_key.items(),
            key=lambda item: (-item[1], item[0]),
        )[:limit]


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


def compute_wpm_per_second(
    correct_per_second: dict[int, int],
    elapsed_seconds: float,
) -> tuple[float, ...]:
    """Convierte conteos por segundo en una serie de WPM segundo a segundo."""
    if elapsed_seconds <= 0:
        return ()

    full_seconds = int(elapsed_seconds)
    remainder = elapsed_seconds - full_seconds
    series: list[float] = []

    for sec in range(full_seconds):
        chars = correct_per_second.get(sec, 0)
        series.append(calculate_wpm(chars, 1.0))

    # Incluir el último tramo parcial si es significativo o si la sesión duró < 1s
    if remainder >= 0.3 or not series:
        chars = correct_per_second.get(full_seconds, 0)
        effective_sec = max(0.3, remainder) if series else max(0.1, elapsed_seconds)
        series.append(calculate_wpm(chars, effective_sec))

    return tuple(series)


def calculate_consistency(wpm_samples: tuple[float, ...] | list[float]) -> float:
    """Calcula la consistencia (0-100%) a partir de la desviación estándar de WPM/s.

    Fórmula: max(0, (1 - stdev / media) * 100). Valores altos indican ritmo estable.
    """
    if len(wpm_samples) < 2:
        return 100.0

    mean = sum(wpm_samples) / len(wpm_samples)
    if mean <= 0:
        return 0.0

    variance = sum((sample - mean) ** 2 for sample in wpm_samples) / len(wpm_samples)
    stdev = math.sqrt(variance)
    score = (1.0 - (stdev / mean)) * 100.0
    return max(0.0, min(100.0, score))
