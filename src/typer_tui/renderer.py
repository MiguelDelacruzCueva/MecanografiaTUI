"""Renderizado ANSI para la pantalla de prueba y resultados (Fase 0)."""

from typer_tui.engine import TypingSession
from typer_tui.metrics import SessionMetrics

RESET = "\x1b[0m"
BOLD = "\x1b[1m"
DIM = "\x1b[2m"

# Colores definidos en la especificación:
# verde = correcto, rojo = incorrecto, amarillo = letra actual, gris = pendiente
GREEN = "\x1b[92m"
RED_ERROR = "\x1b[97;41m"
CURRENT_YELLOW = "\x1b[30;103m"
GRAY = "\x1b[90m"
CYAN = "\x1b[96m"
YELLOW = "\x1b[93m"

STATUS_STYLES = {
    "correct": GREEN,
    "incorrect": RED_ERROR,
    "current": CURRENT_YELLOW,
    "pending": GRAY,
}


def wrap_colored_text(text: str, statuses: list[str], max_width: int) -> list[str]:
    """Envuelve el texto por palabras manteniendo el color ANSI de cada carácter."""
    width = max(1, max_width)
    lines: list[str] = []

    idx = 0
    n = len(text)
    while idx < n:
        # Si queda dentro del ancho, tomar hasta el final
        if n - idx <= width:
            chunk_end = n
        else:
            # Buscar el último espacio dentro del ancho para no exceder `width`
            split_at = text.rfind(" ", idx, idx + width)
            if split_at <= idx:
                chunk_end = idx + width
            else:
                chunk_end = split_at + 1

        line_indices = list(range(idx, chunk_end))
        parts: list[str] = []
        last_style = ""
        for pos in line_indices:
            ch = text[pos]
            style = STATUS_STYLES[statuses[pos]]
            # Si hay un error en espacio, hacerlo visible con subrayado/fondo rojo
            display_ch = "·" if (ch == " " and statuses[pos] == "incorrect") else ch
            if style != last_style:
                parts.append(style)
                last_style = style
            parts.append(display_ch)
        parts.append(RESET)
        lines.append("".join(parts))
        idx = chunk_end

    return lines


def render_typing_screen(session: TypingSession, cols: int) -> str:
    """Construye el frame completo de la sesión activa de escritura."""
    metrics = session.metrics()
    content_width = min(76, max(30, cols - 6))
    statuses = session.char_statuses()
    wrapped_lines = wrap_colored_text(session.target_text, statuses, content_width)

    lines: list[str] = [
        f"  {BOLD}{CYAN}typer{RESET} {DIM}— Fase 0 (Prototipo){RESET}\x1b[K",
        f"  {DIM}{'─' * content_width}{RESET}\x1b[K",
        "\x1b[K",
    ]

    for text_line in wrapped_lines:
        lines.append(f"  {text_line}\x1b[K")

    lines.append("\x1b[K")
    lines.append(f"  {DIM}{'─' * content_width}{RESET}\x1b[K")

    if not session.is_started:
        status_line = f"  {YELLOW}Empieza a escribir para iniciar el cronómetro...{RESET}"
    else:
        progress = f"{len(session.typed_chars)}/{len(session.target_text)}"
        status_line = (
            f"  {CYAN}Progreso:{RESET} {progress}   "
            f"{CYAN}WPM:{RESET} {metrics.wpm:.0f}   "
            f"{CYAN}Precisión:{RESET} {metrics.accuracy:.1f}%"
        )
    lines.append(f"{status_line}\x1b[K")
    lines.append(
        f"  {DIM}Controles: Tab = reiniciar | Backspace = corregir | Esc = salir{RESET}\x1b[K"
    )
    return "\n".join(lines)


def render_results_screen(metrics: SessionMetrics, target_text: str, cols: int) -> str:
    """Construye la pantalla de resultados al completar la frase."""
    content_width = min(76, max(30, cols - 6))
    lines: list[str] = [
        f"  {BOLD}{CYAN}typer{RESET} {DIM}— Resultados (Fase 0){RESET}\x1b[K",
        f"  {DIM}{'─' * content_width}{RESET}\x1b[K",
        "\x1b[K",
        f"  {BOLD}{GREEN}¡Frase completada!{RESET}\x1b[K",
        "\x1b[K",
        f"  {BOLD}WPM:{RESET}          {GREEN}{metrics.wpm:.1f}{RESET}\x1b[K",
        f"  {BOLD}WPM bruto:{RESET}    {CYAN}{metrics.raw_wpm:.1f}{RESET}\x1b[K",
        f"  {BOLD}Precisión:{RESET}    {YELLOW}{metrics.accuracy:.1f}%{RESET}\x1b[K",
        f"  {BOLD}Tiempo:{RESET}       {metrics.elapsed_seconds:.2f} s\x1b[K",
        (
            f"  {BOLD}Caracteres:{RESET}   "
            f"{GREEN}{metrics.correct_chars} correctos{RESET} / "
            f"{RED_ERROR if metrics.error_chars else DIM} {metrics.error_chars} errores {RESET} "
            f"{DIM}({len(target_text)} total){RESET}\x1b[K"
        ),
        "\x1b[K",
        f"  {DIM}{'─' * content_width}{RESET}\x1b[K",
        f"  {DIM}Pulsa Tab o Enter para repetir | Esc para salir{RESET}\x1b[K",
    ]
    return "\n".join(lines)
