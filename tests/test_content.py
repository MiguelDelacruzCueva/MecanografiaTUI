"""Pruebas unitarias para diccionarios en español/inglés y citas."""

import random

from typer_tui.content import (
    ENGLISH_WORDS,
    SPANISH_WORDS,
    generate_words_text,
    pick_quote,
)


def test_generate_words_text_counts_and_no_consecutive_duplicates() -> None:
    rng = random.Random(42)
    text_es = generate_words_text("es", 25, rng=rng)
    words_es = text_es.split(" ")
    assert len(words_es) == 25
    assert all(w in SPANISH_WORDS for w in words_es)
    assert all(words_es[i] != words_es[i + 1] for i in range(len(words_es) - 1))

    text_en = generate_words_text("en", 15, rng=rng)
    words_en = text_en.split(" ")
    assert len(words_en) == 15
    assert all(w in ENGLISH_WORDS for w in words_en)


def test_spanish_dictionary_includes_accents_and_enie() -> None:
    joined = " ".join(SPANISH_WORDS)
    assert "ñ" in joined
    assert any(ch in joined for ch in "áéíóú")


def test_pick_quote_avoids_immediate_repeat() -> None:
    rng = random.Random(7)
    first = pick_quote("es", rng=rng)
    second = pick_quote("es", rng=rng, avoid=first)
    assert first != second
    assert len(pick_quote("en", rng=rng)) > 10
