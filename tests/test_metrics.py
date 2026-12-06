"""Pruebas unitarias para el cálculo de métricas y consistencia."""

import pytest

from typer_tui.metrics import (
    SessionMetrics,
    calculate_accuracy,
    calculate_consistency,
    calculate_wpm,
    compute_wpm_per_second,
)


def test_calculate_wpm_standard_formula() -> None:
    # 250 caracteres correctos en 60s => (250 / 5) / 1 = 50 WPM
    assert calculate_wpm(250, 60.0) == pytest.approx(50.0)
    # 50 caracteres en 30s => (50 / 5) / 0.5 = 20 WPM
    assert calculate_wpm(50, 30.0) == pytest.approx(20.0)


def test_calculate_wpm_edge_cases() -> None:
    assert calculate_wpm(0, 60.0) == 0.0
    assert calculate_wpm(100, 0.0) == 0.0
    assert calculate_wpm(-5, 10.0) == 0.0


def test_calculate_accuracy() -> None:
    assert calculate_accuracy(9, 10) == pytest.approx(90.0)
    assert calculate_accuracy(0, 0) == pytest.approx(100.0)
    assert calculate_accuracy(0, 5) == pytest.approx(0.0)


def test_consistency_and_wpm_per_second() -> None:
    # Ritmo constante: 5 caracteres por segundo = 60 WPM cada segundo
    series = compute_wpm_per_second({0: 5, 1: 5, 2: 5}, elapsed_seconds=3.0)
    assert series == (60.0, 60.0, 60.0)
    assert calculate_consistency(series) == pytest.approx(100.0)

    # Ritmo variable debe dar menor consistencia
    variable_consistency = calculate_consistency((30.0, 90.0))
    assert 0.0 < variable_consistency < 100.0


def test_top_missed_keys_sorting() -> None:
    metrics = SessionMetrics(
        wpm=40.0,
        raw_wpm=42.0,
        accuracy=90.0,
        elapsed_seconds=10.0,
        correct_chars=33,
        error_chars=3,
        total_keystrokes=36,
        correct_keystrokes=33,
        errors_by_key={"a": 1, "ñ": 4, "q": 2},
    )
    assert metrics.top_missed_keys(limit=2) == [("ñ", 4), ("q", 2)]
