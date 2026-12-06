"""Pruebas unitarias para el cálculo de métricas."""

import pytest

from typer_tui.metrics import calculate_accuracy, calculate_wpm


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
