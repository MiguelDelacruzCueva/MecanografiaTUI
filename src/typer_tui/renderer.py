"""Renderizado ANSI para menú MVP, sesión en vivo, resultados e historial."""

from dataclasses import dataclass
from typing import Any

from typer_tui.engine import TypingSession
from typer_tui.metrics import SessionMetrics

RESET = "\x1b[0m"
BOLD = "\x1b[1m"
DIM = "\x1b[2m"

GREEN = "\x1b[92m"
RED_ERROR = "\x1b[97;41m"
RED = "\x1b[91m"
CURRENT_YELLOW = "\x1b[30;103m"
GRAY = "\x1b[90m"
CYAN = "\x1b[96m"
YELLOW = "\x1b[93m"
MAGENTA = "\x1b[95m"

STATUS_STYLES = {
    "correct": GREEN,
    "incorrect": RED_ERROR,
    "current": CURRENT_YELLOW,
    "pending": GRAY,
}

MODE_KEYS = ("quick_test", "words", "quotes")
MODE_LABELS = {
    "quick_test": "Test rápido",
    "words": "Palabras",
    "quotes": "Citas",
}
LANGUAGE_LABELS = {
    "es": "Español",
    "en": "Inglés",
}


@dataclass(slots=True)
class MenuState:
    """Estado actual de selección y configuración en el menú principal."""

    selected_index: int = 0
    duration_seconds: int = 30
    word_count: int = 25
    language: str = "es"
    allow_backspace: bool = True

    @property
    def selected_mode(self) -> str:
        return MODE_KEYS[self.selected_index % len(MODE_KEYS)]


def wrap_colored_text_with_cursor(
    text: str,
    statuses: list[str],
    max_width: int,
    cursor: int,
) -> tuple[list[str], int]:
    """Envuelve texto conservando estilos ANSI e indica la línea del cursor."""
    width = max(1, max_width)
    lines: list[str] = []
    cursor_line = 0

    idx = 0
    n = len(text)
    while idx < n:
        if n - idx <= width:
            chunk_end = n
        else:
            split_at = text.rfind(" ", idx, idx + width)
            if split_at <= idx:
                chunk_end = idx + width
            else:
                chunk_end = split_at + 1

        if idx <= cursor < chunk_end or (cursor >= n and chunk_end == n):
            cursor_line = len(lines)

        parts: list[str] = []
        last_style = ""
        for pos in range(idx, chunk_end):
            ch = text[pos]
            style = STATUS_STYLES[statuses[pos]]
            display_ch = "·" if (ch == " " and statuses[pos] == "incorrect") else ch
            if style != last_style:
                parts.append(style)
                last_style = style
            parts.append(display_ch)
        parts.append(RESET)
        lines.append("".join(parts))
        idx = chunk_end

    return lines, cursor_line


def wrap_colored_text(text: str, statuses: list[str], max_width: int) -> list[str]:
    """Envuelve el texto por palabras manteniendo el color ANSI de cada carácter."""
    lines, _ = wrap_colored_text_with_cursor(text, statuses, max_width, cursor=0)
    return lines


def render_wpm_chart(wpm_series: tuple[float, ...] | list[float], max_width: int) -> list[str]:
    """Genera un gráfico ASCII compacto de WPM segundo a segundo."""
    if not wpm_series:
        return [f"  {DIM}Sin suficientes datos por segundo para graficar.{RESET}\x1b[K"]

    max_bars = max(8, min(32, max_width - 12))
    values = list(wpm_series)
    if len(values) > max_bars:
        # Agrupar muestras consecutivas para ajustarlas al ancho disponible
        step = len(values) / max_bars
        sampled: list[float] = []
        for i in range(max_bars):
            start = int(i * step)
            end = max(start + 1, int((i + 1) * step))
            chunk = values[start:end]
            sampled.append(sum(chunk) / len(chunk))
        values = sampled

    peak = max(values)
    scale_top = max(10.0, peak)
    height = 4
    lines: list[str] = [
        f"  {BOLD}WPM por segundo{RESET} {DIM}(pico: {peak:.0f} WPM){RESET}\x1b[K"
    ]

    for row in range(height, 0, -1):
        threshold = (row / height) * scale_top
        half_threshold = ((row - 0.5) / height) * scale_top
        label = f"{scale_top:3.0f}" if row == height else ("  0" if row == 1 else "   ")
        bars: list[str] = []
        for val in values:
            if val >= threshold:
                bars.append(f"{CYAN}█{RESET}")
            elif val >= half_threshold:
                bars.append(f"{CYAN}▄{RESET}")
            else:
                bars.append(" ")
        lines.append(f"  {DIM}{label} │{RESET} {''.join(bars)}\x1b[K")

    axis = "─" * (len(values) + 1)
    lines.append(f"  {DIM}    └{axis}{RESET}\x1b[K")
    return lines


def render_menu_screen(state: MenuState, cols: int, total_sessions: int = 0) -> str:
    """Construye la pantalla inicial con los 3 modos de juego y configuración."""
    content_width = min(74, max(36, cols - 6))
    lang_label = LANGUAGE_LABELS.get(state.language, state.language)
    bs_label = "Permitido" if state.allow_backspace else "Estricto (sin borrar)"

    mode_rows = [
        (
            "1. Test rápido",
            f"◄ {state.duration_seconds}s ►  Contrarreloj con palabras aleatorias",
        ),
        (
            "2. Palabras",
            f"◄ {state.word_count} palabras ►  Completa una cantidad fija",
        ),
        (
            "3. Citas",
            "Frases y citas completas para practicar ritmo real",
        ),
    ]

    lines: list[str] = [
        f"  {BOLD}{CYAN}typer{RESET} {DIM}— Práctica de mecanografía en terminal (MVP){RESET}\x1b[K",
        f"  {DIM}{'─' * content_width}{RESET}\x1b[K",
        "\x1b[K",
        f"  {BOLD}Elige un modo de juego:{RESET}\x1b[K",
        "\x1b[K",
    ]

    for idx, (title, desc) in enumerate(mode_rows):
        selected = idx == state.selected_index
        pointer = f"{YELLOW}▶{RESET}" if selected else " "
        title_style = f"{BOLD}{YELLOW}" if selected else f"{BOLD}"
        desc_style = "" if selected else DIM
        lines.append(f"  {pointer} {title_style}{title:<16}{RESET} {desc_style}{desc}{RESET}\x1b[K")

    lines.extend(
        [
            "\x1b[K",
            f"  {DIM}{'─' * content_width}{RESET}\x1b[K",
            (
                f"  {CYAN}[L]{RESET} Idioma: {BOLD}{lang_label}{RESET}   "
                f"{CYAN}[B]{RESET} Backspace: {BOLD}{bs_label}{RESET}\x1b[K"
            ),
            (
                f"  {CYAN}[H]{RESET} Historial y estadísticas "
                f"{DIM}({total_sessions} sesiones guardadas){RESET}\x1b[K"
            ),
            "\x1b[K",
            (
                f"  {DIM}↑/↓: modo | ←/→: ajustar valor | Enter: empezar | Esc: salir{RESET}\x1b[K"
            ),
        ]
    )
    return "\n".join(lines)


def render_typing_screen(
    session: TypingSession,
    mode_title: str,
    language: str,
    cols: int,
    rows: int = 24,
) -> str:
    """Construye el frame en vivo de la sesión activa de escritura."""
    metrics = session.metrics()
    content_width = min(76, max(32, cols - 6))
    lang_label = LANGUAGE_LABELS.get(language, language)

    remaining = session.remaining_seconds()
    if remaining is not None:
        timer_color = RED if (session.is_started and remaining <= 5.0) else YELLOW
        timer_text = f"{timer_color}{remaining:0.0f}s{RESET}"
        progress_text = f"{CYAN}Tiempo:{RESET} {timer_text}"
    else:
        done_words, total_words = session.word_progress()
        elapsed = session.elapsed_seconds()
        progress_text = (
            f"{CYAN}Tiempo:{RESET} {elapsed:0.0f}s   "
            f"{CYAN}Progreso:{RESET} {done_words}/{total_words} pal."
        )

    statuses = session.char_statuses()
    wrapped_lines, cursor_line = wrap_colored_text_with_cursor(
        session.target_text,
        statuses,
        content_width,
        session.cursor,
    )

    max_visible_lines = max(3, min(8, rows - 10))
    if len(wrapped_lines) <= max_visible_lines:
        visible_lines = wrapped_lines
    else:
        start_line = max(0, min(cursor_line - 1, len(wrapped_lines) - max_visible_lines))
        visible_lines = wrapped_lines[start_line : start_line + max_visible_lines]

    lines: list[str] = [
        (
            f"  {BOLD}{CYAN}typer{RESET} {DIM}— {mode_title} ({lang_label}){RESET}\x1b[K"
        ),
        (
            f"  {progress_text}   "
            f"{CYAN}WPM:{RESET} {BOLD}{metrics.wpm:.0f}{RESET}   "
            f"{CYAN}Precisión:{RESET} {BOLD}{metrics.accuracy:.1f}%{RESET}\x1b[K"
        ),
        f"  {DIM}{'─' * content_width}{RESET}\x1b[K",
        "\x1b[K",
    ]

    for text_line in visible_lines:
        lines.append(f"  {text_line}\x1b[K")

    lines.append("\x1b[K")
    lines.append(f"  {DIM}{'─' * content_width}{RESET}\x1b[K")

    if not session.is_started:
        lines.append(f"  {YELLOW}Empieza a escribir para iniciar el cronómetro...{RESET}\x1b[K")
    else:
        lines.append(
            f"  {DIM}Caracteres: {metrics.correct_chars} ok / {metrics.error_chars} err{RESET}\x1b[K"
        )

    lines.append(
        f"  {DIM}Controles: Tab / Ctrl+R = reiniciar | Esc = volver al menú{RESET}\x1b[K"
    )
    return "\n".join(lines)


def render_results_screen(
    metrics: SessionMetrics,
    mode_title: str,
    language: str,
    cols: int,
    saved_path: str | None = None,
) -> str:
    """Construye la pantalla final con métricas, teclas falladas y gráfico WPM."""
    content_width = min(76, max(34, cols - 6))
    lang_label = LANGUAGE_LABELS.get(language, language)
    missed = metrics.top_missed_keys(limit=5)
    missed_text = (
        ", ".join(f"{RED}'{key}'{RESET} ({count})" for key, count in missed)
        if missed
        else f"{GREEN}Ninguna (0 errores){RESET}"
    )

    lines: list[str] = [
        f"  {BOLD}{CYAN}typer{RESET} {DIM}— Resultados · {mode_title} ({lang_label}){RESET}\x1b[K",
        f"  {DIM}{'─' * content_width}{RESET}\x1b[K",
        "\x1b[K",
        (
            f"  {BOLD}WPM:{RESET} {GREEN}{metrics.wpm:.1f}{RESET}   "
            f"{BOLD}Bruto:{RESET} {CYAN}{metrics.raw_wpm:.1f}{RESET}   "
            f"{BOLD}Precisión:{RESET} {YELLOW}{metrics.accuracy:.1f}%{RESET}   "
            f"{BOLD}Consistencia:{RESET} {MAGENTA}{metrics.consistency:.1f}%{RESET}\x1b[K"
        ),
        (
            f"  {BOLD}Tiempo:{RESET} {metrics.elapsed_seconds:.2f} s   "
            f"{BOLD}Correctos:{RESET} {GREEN}{metrics.correct_chars}{RESET}   "
            f"{BOLD}Errores:{RESET} {RED if metrics.error_chars else DIM}{metrics.error_chars}{RESET}\x1b[K"
        ),
        f"  {BOLD}Teclas más falladas:{RESET} {missed_text}\x1b[K",
        "\x1b[K",
    ]

    lines.extend(render_wpm_chart(metrics.wpm_per_second, content_width))
    lines.append("\x1b[K")

    if saved_path:
        lines.append(f"  {DIM}Guardado en: {saved_path}{RESET}\x1b[K")

    lines.extend(
        [
            f"  {DIM}{'─' * content_width}{RESET}\x1b[K",
            f"  {DIM}Enter / Tab / Ctrl+R: repetir | Esc: menú principal{RESET}\x1b[K",
        ]
    )
    return "\n".join(lines)


def render_history_screen(
    records: list[dict[str, Any]],
    history_path: str,
    cols: int,
    rows: int = 24,
) -> str:
    """Muestra resumen estadístico y las sesiones recientes guardadas en JSON."""
    content_width = min(76, max(40, cols - 6))
    lines: list[str] = [
        f"  {BOLD}{CYAN}typer{RESET} {DIM}— Historial y estadísticas{RESET}\x1b[K",
        f"  {DIM}{'─' * content_width}{RESET}\x1b[K",
        "\x1b[K",
    ]

    if not records:
        lines.extend(
            [
                f"  {YELLOW}Todavía no hay sesiones guardadas.{RESET}\x1b[K",
                f"  {DIM}Completa un test para registrar tu progreso en {history_path}.{RESET}\x1b[K",
            ]
        )
    else:
        wpm_values = [float(r.get("wpm", 0.0)) for r in records]
        acc_values = [float(r.get("accuracy", 0.0)) for r in records]
        best_wpm = max(wpm_values)
        avg_wpm = sum(wpm_values) / len(wpm_values)
        avg_acc = sum(acc_values) / len(acc_values)

        lines.extend(
            [
                (
                    f"  {BOLD}Sesiones:{RESET} {len(records)}   "
                    f"{BOLD}Mejor WPM:{RESET} {GREEN}{best_wpm:.1f}{RESET}   "
                    f"{BOLD}WPM promedio:{RESET} {CYAN}{avg_wpm:.1f}{RESET}   "
                    f"{BOLD}Precisión media:{RESET} {YELLOW}{avg_acc:.1f}%{RESET}\x1b[K"
                ),
                "\x1b[K",
                f"  {DIM}{'Fecha':<17} {'Modo':<13} {'Idioma':<7} {'WPM':>6} {'Prec.':>7} {'Cons.':>7}{RESET}\x1b[K",
                f"  {DIM}{'─' * min(62, content_width)}{RESET}\x1b[K",
            ]
        )

        max_rows = max(4, min(10, rows - 12))
        for item in reversed(records[-max_rows:]):
            ts = str(item.get("timestamp", ""))[:16].replace("T", " ")
            mode = MODE_LABELS.get(str(item.get("mode", "")), str(item.get("mode", "")))
            lang = str(item.get("language", "es")).upper()
            wpm = float(item.get("wpm", 0.0))
            acc = float(item.get("accuracy", 0.0))
            cons = float(item.get("consistency", 100.0))
            lines.append(
                f"  {ts:<17} {mode:<13} {lang:<7} {GREEN}{wpm:6.1f}{RESET} {acc:6.1f}% {cons:6.1f}%\x1b[K"
            )

        lines.append("\x1b[K")
        lines.append(f"  {DIM}Archivo: {history_path}{RESET}\x1b[K")

    lines.extend(
        [
            f"  {DIM}{'─' * content_width}{RESET}\x1b[K",
            f"  {DIM}Pulsa Esc o Enter para volver al menú{RESET}\x1b[K",
        ]
    )
    return "\n".join(lines)
