"""Abstracción multiplataforma de entrada/salida de terminal (Windows y POSIX)."""

import codecs
from contextlib import contextmanager
import ctypes
from dataclasses import dataclass
import os
import shutil
import sys
import time
from typing import Iterator

_WINDOWS_ARROWS = {
    "H": "up",
    "P": "down",
    "K": "left",
    "M": "right",
}

_POSIX_ARROWS = {
    "A": "up",
    "B": "down",
    "C": "right",
    "D": "left",
}

# Constantes Win32 Console API
_STD_INPUT_HANDLE = -10
_STD_OUTPUT_HANDLE = -11
_ENABLE_PROCESSED_INPUT = 0x0001
_ENABLE_LINE_INPUT = 0x0002
_ENABLE_ECHO_INPUT = 0x0004
_ENABLE_QUICK_EDIT_MODE = 0x0040
_ENABLE_EXTENDED_FLAGS = 0x0080
_ENABLE_VIRTUAL_TERMINAL_INPUT = 0x0200
_ENABLE_VIRTUAL_TERMINAL_PROCESSING = 0x0004

_KEY_EVENT = 0x0001
_WAIT_OBJECT_0 = 0x00000000
_INFINITE = 0xFFFFFFFF

_RIGHT_ALT_PRESSED = 0x0001
_LEFT_ALT_PRESSED = 0x0002
_RIGHT_CTRL_PRESSED = 0x0004
_LEFT_CTRL_PRESSED = 0x0008

_VK_BACK = 0x08
_VK_TAB = 0x09
_VK_RETURN = 0x0D
_VK_MENU = 0x12
_VK_ESCAPE = 0x1B
_VK_LEFT = 0x25
_VK_UP = 0x26
_VK_RIGHT = 0x27
_VK_DOWN = 0x28
_VK_C = 0x43
_VK_R = 0x52


if os.name == "nt":
    from ctypes import wintypes

    class _KEY_EVENT_RECORD(ctypes.Structure):
        _fields_ = [
            ("bKeyDown", wintypes.BOOL),
            ("wRepeatCount", wintypes.WORD),
            ("wVirtualKeyCode", wintypes.WORD),
            ("wVirtualScanCode", wintypes.WORD),
            ("UnicodeChar", wintypes.WCHAR),
            ("dwControlKeyState", wintypes.DWORD),
        ]

    class _COORD(ctypes.Structure):
        _fields_ = [("X", wintypes.SHORT), ("Y", wintypes.SHORT)]

    class _MOUSE_EVENT_RECORD(ctypes.Structure):
        _fields_ = [
            ("dwMousePosition", _COORD),
            ("dwButtonState", wintypes.DWORD),
            ("dwControlKeyState", wintypes.DWORD),
            ("dwEventFlags", wintypes.DWORD),
        ]

    class _EVENT_UNION(ctypes.Union):
        _fields_ = [
            ("KeyEvent", _KEY_EVENT_RECORD),
            ("MouseEvent", _MOUSE_EVENT_RECORD),
        ]

    class _INPUT_RECORD(ctypes.Structure):
        _fields_ = [
            ("EventType", wintypes.WORD),
            ("Event", _EVENT_UNION),
        ]


@dataclass(frozen=True, slots=True)
class KeyEvent:
    """Representa una pulsación de tecla normalizada."""

    kind: str  # 'char', 'backspace', 'esc', 'tab', 'enter', 'ctrl_r', 'ctrl_c', 'up', 'down', 'left', 'right', 'special'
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


def _decode_windows_extended(scan_code: str) -> KeyEvent:
    """Traduce códigos extendidos de msvcrt (flechas y teclas de función)."""
    arrow = _WINDOWS_ARROWS.get(scan_code)
    if arrow:
        return KeyEvent(arrow)
    return KeyEvent("special")


def _decode_win32_key_event(
    *,
    key_down: bool,
    vk_code: int,
    unicode_char: str,
    control_state: int,
) -> KeyEvent | None:
    """Traduce un KEY_EVENT_RECORD de Win32 a KeyEvent, o None si debe ignorarse."""
    # Aceptar pulsaciones normales y liberación de Alt usada en Alt+Numpad (p. ej. Alt+164 -> ñ)
    is_alt_numpad_release = (
        not key_down and vk_code == _VK_MENU and unicode_char not in ("", "\x00")
    )
    if not key_down and not is_alt_numpad_release:
        return None

    has_ctrl = bool(control_state & (_LEFT_CTRL_PRESSED | _RIGHT_CTRL_PRESSED))
    has_right_alt = bool(control_state & _RIGHT_ALT_PRESSED)
    # En teclados en español, AltGr se reporta como Ctrl + RightAlt: no tratarlo como Ctrl
    ctrl_only = has_ctrl and not has_right_alt

    if vk_code == _VK_UP:
        return KeyEvent("up")
    if vk_code == _VK_DOWN:
        return KeyEvent("down")
    if vk_code == _VK_LEFT:
        return KeyEvent("left")
    if vk_code == _VK_RIGHT:
        return KeyEvent("right")
    if vk_code == _VK_ESCAPE:
        return KeyEvent("esc")
    if vk_code == _VK_BACK:
        return KeyEvent("backspace")
    if vk_code == _VK_TAB:
        return KeyEvent("tab")
    if vk_code == _VK_RETURN:
        return KeyEvent("enter")

    if (ctrl_only and vk_code == _VK_C) or unicode_char == "\x03":
        return KeyEvent("ctrl_c")
    if (ctrl_only and vk_code == _VK_R) or unicode_char == "\x12":
        return KeyEvent("ctrl_r")

    if unicode_char in ("", "\x00"):
        return None
    if unicode_char.isprintable():
        return KeyEvent("char", unicode_char)
    return None


def _decode_posix_escape_seq(seq: str) -> KeyEvent:
    """Traduce secuencias ANSI tras ESC en sistemas POSIX."""
    if len(seq) >= 2 and seq[0] in ("[", "O"):
        arrow = _POSIX_ARROWS.get(seq[1])
        if arrow:
            return KeyEvent(arrow)
    return KeyEvent("special")


def enable_terminal_utf8_and_ansi() -> None:
    """Habilita UTF-8 en salida y secuencias ANSI (VT100 en Windows)."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stdin, "reconfigure"):
        sys.stdin.reconfigure(encoding="utf-8", errors="replace")

    if os.name != "nt":
        return

    try:
        kernel32 = ctypes.windll.kernel32
        # Solo configuramos la página de salida UTF-8; la entrada usa ReadConsoleInputW (UTF-16)
        # para evitar bloqueos de SetConsoleCP(65001) con caracteres como ñ o tildes.
        kernel32.SetConsoleOutputCP(65001)

        handle = kernel32.GetStdHandle(_STD_OUTPUT_HANDLE)
        if handle not in (0, -1):
            mode = ctypes.c_uint32()
            if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
                kernel32.SetConsoleMode(
                    handle, mode.value | _ENABLE_VIRTUAL_TERMINAL_PROCESSING
                )
    except Exception:
        pass


def get_terminal_size() -> tuple[int, int]:
    """Devuelve (columnas, filas) de la terminal actual."""
    size = shutil.get_terminal_size(fallback=(80, 24))
    return max(40, size.columns), max(16, size.lines)


def _get_win32_console_input_handle() -> int | None:
    """Devuelve el handle de entrada si apunta a una consola Win32 real."""
    if os.name != "nt":
        return None
    try:
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.GetStdHandle(_STD_INPUT_HANDLE)
        if handle in (0, -1):
            return None
        mode = ctypes.c_uint32()
        if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            return int(handle)
    except Exception:
        return None
    return None


def _read_win32_console_key(handle: int, timeout: float | None) -> KeyEvent | None:
    """Lee una tecla usando ReadConsoleInputW nativo (soporte completo UTF-16)."""
    kernel32 = ctypes.windll.kernel32
    record = _INPUT_RECORD()
    events_read = ctypes.c_uint32()
    deadline = None if timeout is None else time.monotonic() + max(0.0, timeout)

    while True:
        if deadline is None:
            wait_ms = _INFINITE
        else:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                # Comprobar si hay eventos ya en cola antes de agotar timeout
                pending = ctypes.c_uint32()
                if (
                    not kernel32.GetNumberOfConsoleInputEvents(
                        handle, ctypes.byref(pending)
                    )
                    or pending.value == 0
                ):
                    return None
                wait_ms = 0
            else:
                wait_ms = max(1, int(remaining * 1000))

        wait_res = kernel32.WaitForSingleObject(handle, wait_ms)
        if wait_res != _WAIT_OBJECT_0:
            if deadline is not None:
                return None
            continue

        if not kernel32.ReadConsoleInputW(
            handle, ctypes.byref(record), 1, ctypes.byref(events_read)
        ):
            return None
        if events_read.value == 0:
            continue
        if record.EventType != _KEY_EVENT:
            continue

        key = record.Event.KeyEvent
        event = _decode_win32_key_event(
            key_down=bool(key.bKeyDown),
            vk_code=int(key.wVirtualKeyCode),
            unicode_char=str(key.UnicodeChar),
            control_state=int(key.dwControlKeyState),
        )
        if event is not None:
            return event


def _read_msvcrt_fallback(timeout: float | None) -> KeyEvent | None:
    """Respaldo seguro con msvcrt si stdin no es un handle de consola Win32."""
    import msvcrt

    if timeout is not None:
        deadline = time.monotonic() + max(0.0, timeout)
        while not msvcrt.kbhit():
            if time.monotonic() >= deadline:
                return None
            time.sleep(0.01)

    ch = msvcrt.getwch()
    if ch in ("\x00", "\xe0") and msvcrt.kbhit():
        scan_code = msvcrt.getwch()
        return _decode_windows_extended(scan_code)
    return _decode_char(ch)


def _read_posix_char(fd: int, timeout: float | None) -> KeyEvent | None:
    """Lee una tecla UTF-8 o secuencia de escape desde un descriptor POSIX."""
    import select

    ready, _, _ = select.select([fd], [], [], timeout)
    if not ready:
        return None

    decoder = codecs.getincrementaldecoder("utf-8")(errors="replace")
    first_char = ""
    for _ in range(4):
        raw_byte = os.read(fd, 1)
        if not raw_byte:
            return None
        first_char = decoder.decode(raw_byte, final=False)
        if first_char:
            break

    if not first_char:
        return KeyEvent("special")

    if first_char == "\x1b":
        seq = ""
        while len(seq) < 4:
            more, _, _ = select.select([fd], [], [], 0.01)
            if not more:
                break
            seq += os.read(fd, 1).decode("latin1", errors="ignore")
        if not seq:
            return KeyEvent("esc")
        return _decode_posix_escape_seq(seq)

    return _decode_char(first_char)


def read_key_timeout(timeout: float | None = 0.05) -> KeyEvent | None:
    """Lee una tecla esperando como máximo `timeout` segundos (None = bloqueante)."""
    if os.name == "nt":
        handle = _get_win32_console_input_handle()
        if handle is not None:
            return _read_win32_console_key(handle, timeout)
        return _read_msvcrt_fallback(timeout)

    fd = sys.stdin.fileno()
    return _read_posix_char(fd, timeout)


def read_key() -> KeyEvent:
    """Lee una tecla en modo bloqueante."""
    while True:
        event = read_key_timeout(timeout=None)
        if event is not None:
            return event


@contextmanager
def _windows_console_input_mode() -> Iterator[None]:
    """Desactiva QuickEdit, VT input y modo procesado mientras corre la TUI."""
    handle = _get_win32_console_input_handle()
    if handle is None:
        yield
        return

    kernel32 = ctypes.windll.kernel32
    old_mode = ctypes.c_uint32()
    if not kernel32.GetConsoleMode(handle, ctypes.byref(old_mode)):
        yield
        return

    new_mode = old_mode.value
    new_mode &= ~(
        _ENABLE_PROCESSED_INPUT
        | _ENABLE_LINE_INPUT
        | _ENABLE_ECHO_INPUT
        | _ENABLE_QUICK_EDIT_MODE
        | _ENABLE_VIRTUAL_TERMINAL_INPUT
    )
    new_mode |= _ENABLE_EXTENDED_FLAGS
    kernel32.SetConsoleMode(handle, new_mode)
    try:
        yield
    finally:
        kernel32.SetConsoleMode(handle, old_mode.value | _ENABLE_EXTENDED_FLAGS)


@contextmanager
def _posix_raw_input() -> Iterator[None]:
    """Activa lectura de teclado sin buffer de línea ni eco en POSIX."""
    if os.name == "nt" or not sys.stdin.isatty():
        yield
        return

    import termios

    fd = sys.stdin.fileno()
    old_settings = termios.tcgetattr(fd)
    new_settings = termios.tcgetattr(fd)
    new_settings[0] &= ~(termios.IXON | termios.ICRNL)
    new_settings[3] &= ~(termios.ICANON | termios.ECHO | termios.IEXTEN | termios.ISIG)
    new_settings[6][termios.VMIN] = 1
    new_settings[6][termios.VTIME] = 0
    try:
        termios.tcsetattr(fd, termios.TCSADRAIN, new_settings)
        yield
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)


@contextmanager
def _raw_input_context() -> Iterator[None]:
    if os.name == "nt":
        with _windows_console_input_mode():
            yield
    else:
        with _posix_raw_input():
            yield


@contextmanager
def tui_screen() -> Iterator[None]:
    """Gestiona el buffer alternativo de pantalla, entrada raw y restauración segura."""
    enable_terminal_utf8_and_ansi()
    with _raw_input_context():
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
