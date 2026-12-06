"""Punto de entrada CLI para el prototipo Fase 0."""

import argparse
import time

from typer_tui.engine import TypingSession
from typer_tui.renderer import render_results_screen, render_typing_screen
from typer_tui.terminal import get_terminal_size, read_key, tui_screen, write_frame

DEFAULT_PHRASE = (
    "La práctica constante mejora tu velocidad y precisión al escribir "
    "en español, incluso usando la ñ y las tildes."
)


def run_phase0(phrase: str = DEFAULT_PHRASE, allow_backspace: bool = True) -> None:
    """Ejecuta el bucle interactivo del prototipo Fase 0."""
    with tui_screen():
        while True:
            session = TypingSession(
                target_text=phrase,
                allow_backspace=allow_backspace,
                clock=time.perf_counter,
            )

            while not session.is_finished:
                cols, _ = get_terminal_size()
                write_frame(render_typing_screen(session, cols))

                event = read_key()
                if event.kind in ("esc", "ctrl_c"):
                    return
                if event.kind in ("tab", "ctrl_r"):
                    session = TypingSession(
                        target_text=phrase,
                        allow_backspace=allow_backspace,
                        clock=time.perf_counter,
                    )
                    continue
                if event.kind == "backspace":
                    session.handle_backspace()
                elif event.kind == "char":
                    session.handle_char(event.char)

            # Pantalla de resultados al completar la frase
            while True:
                cols, _ = get_terminal_size()
                write_frame(render_results_screen(session.metrics(), phrase, cols))
                event = read_key()
                if event.kind in ("esc", "ctrl_c"):
                    return
                if event.kind in ("tab", "enter", "ctrl_r"):
                    break


def main(argv: list[str] | None = None) -> int:
    """Analiza argumentos mínimos y arranca la aplicación."""
    parser = argparse.ArgumentParser(
        prog="typer",
        description="Prototipo Fase 0 de mecanografía en terminal.",
    )
    parser.add_argument(
        "--text",
        default=DEFAULT_PHRASE,
        help="Frase fija personalizada para practicar.",
    )
    parser.add_argument(
        "--no-backspace",
        action="store_true",
        help="Desactiva la tecla Backspace para no corregir errores.",
    )
    args = parser.parse_args(argv)

    if not args.text.strip():
        parser.error("El texto de práctica no puede estar vacío.")

    try:
        run_phase0(phrase=args.text, allow_backspace=not args.no_backspace)
    except KeyboardInterrupt:
        return 0
    return 0
