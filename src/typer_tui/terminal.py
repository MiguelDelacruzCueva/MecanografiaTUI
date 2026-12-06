"""Abstracción de entrada/salida de terminal con soporte nativo para Windows y UTF-8."""

from contextlib import contextmanager
from dataclasses import dataclass
import os
import shutil
import sys
from typing import Iterator


@dataclass(frozen=True, slots=True)
class KeyEvent:
    """Representa una pulsación de tecla normalizada."""

    kind: str  # 'char', 'backspace', 'esc', 'tab', 'enter', 'ctrl_r', 'ctrl_c', 'special'
    char: str = ""


def _decode_char(ch: str) -> KeyEvent:
    """Convierte un carácter crudo leído de la terminal en un KeyEvent."""
    if ch == "\x1b":
        return KeyEvent("esc")
    if ch == "\x03":
        return KeyEvent("ctrl_c")
    if ch == "\x12":
        return KeyEvent("ctrl_r")
    if ch == "\t":
        return KeyEvent("tab")
    if ch in ("\x08", "\x7f"):
        return KeyEvent("backspace")
    if ch in ("\r", "\n"):
        return KeyEvent("enter")
    if ch.isprintable():
        return KeyEvent("char", ch)
    return KeyEvent("special")


def enable_windows_vt_and_utf8() -> None:
    """Habilita colores ANSI (VT100) y UTF-8 en la consola de Windows."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stdin, "reconfigure"):
        sys.stdin.reconfigure(encoding="utf-8", errors="replace")

    if os.name != "nt":
        return

    try:
        import ctypes

        kernel32 = ctypes.windll.kernel32
        # UTF-8 en entrada y salida de consola
        kernel32.SetConsoleCP(65001)
        kernel32.SetConsoleOutputCP(65001)

        # STD_OUTPUT_HANDLE = -11, ENABLE_VIRTUAL_TERMINAL_PROCESSING = 0x0004
        handle = kernel32.GetStdHandle(-11)
        if handle not in (0, -1):
            mode = ctypes.c_uint32()
            if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
                kernel32.SetConsoleMode(handle, mode.value | 0x0004)
    except Exception:
        # Si la salida está redirigida o no es una consola estándar, no fallamos.
        pass


def get_terminal_size() -> tuple[int, int]:
    """Devuelve (columnas, filas) de la terminal actual."""
    size = shutil.get_terminal_size(fallback=(80, 24))
    return max(40, size.columns), max(12, size.lines)


def read_key() -> KeyEvent:
    """Lee una tecla en modo raw (bloqueante) manejando teclas especiales."""
    if os.name == "nt":
        import msvcrt

        ch = msvcrt.getwch()
        if ch in ("\x00", "\xe0"):
            # Consumir el segundo código de exploración (flechas, F1-F12, Supr, etc.)
            msvcrt.getwch()
            return KeyEvent("special")
        return _decode_char(ch)

    import termios
    import tty

    fd = sys.stdin.fileno()
    old_settings = termios.tcgetattr(fd)
    try:
        tty.setraw(fd)
        ch = sys.stdin.read(1)
        if ch == "\x1b":
            # Secuencia de escape posible (flechas, etc.) — comprobar si hay más bytes
            import select

            ready, _, _ = select.select([sys.stdin], [], [], 0.01)
            if ready:
                sys.stdin.read(2)
                return KeyEvent("special")
            return KeyEvent("esc")
        return _decode_char(ch)
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)


@contextmanager
def tui_screen() -> Iterator[None]:
    """Gestiona el buffer alternativo de pantalla y oculta/restaura el cursor."""
    enable_windows_vt_and_utf8()
    sys.stdout.write("\x1b[?1049h\x1b[?25l\x1b[2J\x1b[H")
    sys.stdout.flush()
    try:
        yield
    finally:
        sys.stdout.write("\x1b[0m\x1b[?25h\x1b[?1049l")
        sys.stdout.flush()


def write_frame(frame: str) -> None:
    """Escribe un frame completo en una sola operación para evitar parpadeos."""
    sys.stdout.write("\x1b[H" + frame + "\x1b[J")
    sys.stdout.flush()
