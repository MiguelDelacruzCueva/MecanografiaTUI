"""Orquestación CLI/TUI del MVP (menú, 3 modos, temporizador, historial JSON)."""

import argparse
from pathlib import Path
import time

from typer_tui.content import generate_words_text, pick_quote
from typer_tui.engine import TypingSession
from typer_tui.renderer import (
    MODE_LABELS,
    MenuState,
    render_history_screen,
    render_menu_screen,
    render_results_screen,
    render_typing_screen,
)
from typer_tui.storage import SessionRecord, append_session, get_history_path, load_history
from typer_tui.terminal import (
    get_terminal_size,
    read_key,
    read_key_timeout,
    tui_screen,
    write_frame,
)

DURATION_OPTIONS = (15, 30, 60)
WORD_COUNT_OPTIONS = (15, 25, 50)


def _cycle_option(options: tuple[int, ...], current: int, delta: int) -> int:
    if current not in options:
        return options[0]
    idx = options.index(current)
    return options[(idx + delta) % len(options)]


def _build_session(
    mode: str,
    state: MenuState,
    custom_text: str | None = None,
    previous_quote: str | None = None,
) -> tuple[TypingSession, str]:
    """Crea una nueva TypingSession y devuelve la cita usada si aplica."""
    if custom_text is not None:
        return (
            TypingSession(
                target_text=custom_text,
                allow_backspace=state.allow_backspace,
                clock=time.perf_counter,
            ),
            "",
        )

    if mode == "quick_test":
        # Generamos un lote inicial amplio para no quedarnos cortos al inicio
        text = generate_words_text(state.language, 45)
        return (
            TypingSession(
                target_text=text,
                allow_backspace=state.allow_backspace,
                time_limit=float(state.duration_seconds),
                clock=time.perf_counter,
            ),
            "",
        )

    if mode == "words":
        text = generate_words_text(state.language, state.word_count)
        return (
            TypingSession(
                target_text=text,
                allow_backspace=state.allow_backspace,
                clock=time.perf_counter,
            ),
            "",
        )

    quote = pick_quote(state.language, avoid=previous_quote)
    return (
        TypingSession(
            target_text=quote,
            allow_backspace=state.allow_backspace,
            clock=time.perf_counter,
        ),
        quote,
    )


def _run_session_loop(
    mode: str,
    state: MenuState,
    history_path: Path,
    custom_text: str | None = None,
) -> None:
    """Ejecuta sesiones repetibles del modo elegido hasta volver al menú."""
    last_quote: str | None = None
    mode_title = (
        f"Test rápido ({state.duration_seconds}s)"
        if mode == "quick_test"
        else (
            f"Palabras ({state.word_count})"
            if mode == "words"
            else MODE_LABELS.get(mode, "Práctica")
        )
    )

    while True:
        session, used_quote = _build_session(
            mode,
            state,
            custom_text=custom_text,
            previous_quote=last_quote,
        )
        if used_quote:
            last_quote = used_quote

        restarted = False
        while not session.is_finished:
            session.check_timeout()
            if session.is_finished:
                break

            # En modo contrarreloj, añadir más palabras si se acerca el final del buffer
            if mode == "quick_test" and session.remaining_target_chars < 60:
                last_word = session.target_text.rsplit(" ", 1)[-1]
                session.extend_text(
                    generate_words_text(state.language, 25, avoid_first=last_word)
                )

            cols, rows = get_terminal_size()
            write_frame(
                render_typing_screen(session, mode_title, state.language, cols, rows)
            )

            # Espera breve con timeout para refrescar el temporizador en vivo
            timeout = 0.08 if session.is_started else None
            event = read_key_timeout(timeout) if timeout is not None else read_key()
            if event is None:
                continue
            if event.kind in ("esc", "ctrl_c"):
                return
            if event.kind in ("tab", "ctrl_r"):
                restarted = True
                break
            if event.kind == "backspace":
                session.handle_backspace()
            elif event.kind == "char":
                session.handle_char(event.char)

        if restarted:
            continue

        metrics = session.metrics()
        saved_location: str | None = None
        if metrics.total_keystrokes > 0:
            record = SessionRecord.from_metrics(
                mode=mode if custom_text is None else "custom",
                language=state.language,
                duration_setting=state.duration_seconds if mode == "quick_test" else None,
                word_count_setting=state.word_count if mode == "words" else None,
                allow_backspace=state.allow_backspace,
                metrics=metrics,
            )
            saved_location = str(append_session(record, path=history_path))

        while True:
            cols, _ = get_terminal_size()
            write_frame(
                render_results_screen(
                    metrics,
                    mode_title,
                    state.language,
                    cols,
                    saved_path=saved_location,
                )
            )
            event = read_key()
            if event.kind in ("esc", "ctrl_c"):
                return
            if event.kind in ("enter", "tab", "ctrl_r"):
                break


def _run_history_view(history_path: Path) -> None:
    """Muestra la pantalla de historial guardado en JSON."""
    records = load_history(history_path)
    while True:
        cols, rows = get_terminal_size()
        write_frame(render_history_screen(records, str(history_path), cols, rows))
        event = read_key()
        if event.kind in ("esc", "ctrl_c", "enter"):
            return
        if event.kind == "char" and event.char.lower() in ("q", "h"):
            return


def run_app(
    initial_state: MenuState | None = None,
    custom_text: str | None = None,
    history_path: Path | None = None,
) -> None:
    """Bucle principal TUI con menú interactivo e historial local."""
    state = initial_state or MenuState()
    resolved_history = history_path or get_history_path()

    with tui_screen():
        if custom_text is not None:
            _run_session_loop("custom", state, resolved_history, custom_text=custom_text)
            return

        while True:
            total_sessions = len(load_history(resolved_history))
            cols, _ = get_terminal_size()
            write_frame(render_menu_screen(state, cols, total_sessions=total_sessions))

            event = read_key()
            if event.kind in ("esc", "ctrl_c"):
                return
            if event.kind == "up":
                state.selected_index = (state.selected_index - 1) % 3
            elif event.kind == "down":
                state.selected_index = (state.selected_index + 1) % 3
            elif event.kind in ("left", "right"):
                delta = -1 if event.kind == "left" else 1
                if state.selected_mode == "quick_test":
                    state.duration_seconds = _cycle_option(
                        DURATION_OPTIONS, state.duration_seconds, delta
                    )
                elif state.selected_mode == "words":
                    state.word_count = _cycle_option(
                        WORD_COUNT_OPTIONS, state.word_count, delta
                    )
            elif event.kind == "enter":
                _run_session_loop(state.selected_mode, state, resolved_history)
            elif event.kind == "char":
                lower = event.char.lower()
                if lower == "q":
                    return
                if lower in ("1", "2", "3"):
                    state.selected_index = int(lower) - 1
                    _run_session_loop(state.selected_mode, state, resolved_history)
                elif lower == "l":
                    state.language = "en" if state.language == "es" else "es"
                elif lower == "b":
                    state.allow_backspace = not state.allow_backspace
                elif lower == "h":
                    _run_history_view(resolved_history)


def main(argv: list[str] | None = None) -> int:
    """Analiza argumentos CLI y ejecuta el MVP de Typer."""
    parser = argparse.ArgumentParser(
        prog="typer",
        description="Aplicación CLI/TUI de mecanografía (MVP).",
    )
    parser.add_argument(
        "--text",
        default=None,
        help="Frase personalizada para practicar directamente sin menú.",
    )
    parser.add_argument(
        "--lang",
        choices=("es", "en"),
        default="es",
        help="Idioma inicial para diccionarios y citas (es o en).",
    )
    parser.add_argument(
        "--no-backspace",
        action="store_true",
        help="Desactiva Backspace para practicar en modo estricto.",
    )
    args = parser.parse_args(argv)

    if args.text is not None and not args.text.strip():
        parser.error("El texto de práctica no puede estar vacío.")

    state = MenuState(
        language=args.lang,
        allow_backspace=not args.no_backspace,
    )

    try:
        run_app(initial_state=state, custom_text=args.text)
    except KeyboardInterrupt:
        return 0
    return 0
