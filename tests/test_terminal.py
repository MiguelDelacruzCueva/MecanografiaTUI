"""Pruebas unitarias para la decodificación de eventos de consola en Windows."""

from typer_tui.terminal import (
    _LEFT_CTRL_PRESSED,
    _RIGHT_ALT_PRESSED,
    _VK_C,
    _VK_DOWN,
    _VK_ESCAPE,
    _VK_MENU,
    _VK_R,
    _VK_UP,
    _decode_win32_key_event,
)


def test_win32_decodes_spanish_characters_and_altgr() -> None:
    # 'ñ' directo y 'Ñ'
    ev_enie = _decode_win32_key_event(
        key_down=True, vk_code=0xC0, unicode_char="ñ", control_state=0
    )
    assert ev_enie is not None and ev_enie.kind == "char" and ev_enie.char == "ñ"

    ev_cap_enie = _decode_win32_key_event(
        key_down=True, vk_code=0xC0, unicode_char="Ñ", control_state=0x0010
    )
    assert ev_cap_enie is not None and ev_cap_enie.kind == "char" and ev_cap_enie.char == "Ñ"

    # Tecla muerta (ej. acento agudo antes de vocal) tiene UnicodeChar == '\x00' y se ignora
    ev_dead = _decode_win32_key_event(
        key_down=True, vk_code=0xDE, unicode_char="\x00", control_state=0
    )
    assert ev_dead is None

    # Vocal acentuada resultante
    ev_accent = _decode_win32_key_event(
        key_down=True, vk_code=0x41, unicode_char="á", control_state=0
    )
    assert ev_accent is not None and ev_accent.kind == "char" and ev_accent.char == "á"

    # AltGr en Windows se reporta como Ctrl + RightAlt: debe producir el símbolo ('@')
    ev_altgr = _decode_win32_key_event(
        key_down=True,
        vk_code=0x32,
        unicode_char="@",
        control_state=_LEFT_CTRL_PRESSED | _RIGHT_ALT_PRESSED,
    )
    assert ev_altgr is not None and ev_altgr.kind == "char" and ev_altgr.char == "@"

    # Alt+Numpad (ej. Alt+164 -> 'ñ') llega al soltar Alt
    ev_alt_numpad = _decode_win32_key_event(
        key_down=False, vk_code=_VK_MENU, unicode_char="ñ", control_state=0
    )
    assert ev_alt_numpad is not None and ev_alt_numpad.kind == "char" and ev_alt_numpad.char == "ñ"


def test_win32_decodes_arrows_and_control_shortcuts() -> None:
    assert _decode_win32_key_event(
        key_down=True, vk_code=_VK_UP, unicode_char="\x00", control_state=0
    ).kind == "up"
    assert _decode_win32_key_event(
        key_down=True, vk_code=_VK_DOWN, unicode_char="\x00", control_state=0
    ).kind == "down"
    assert _decode_win32_key_event(
        key_down=True, vk_code=_VK_ESCAPE, unicode_char="\x1b", control_state=0
    ).kind == "esc"
    assert _decode_win32_key_event(
        key_down=True,
        vk_code=_VK_C,
        unicode_char="\x03",
        control_state=_LEFT_CTRL_PRESSED,
    ).kind == "ctrl_c"
    assert _decode_win32_key_event(
        key_down=True,
        vk_code=_VK_R,
        unicode_char="\x12",
        control_state=_LEFT_CTRL_PRESSED,
    ).kind == "ctrl_r"

    # Liberación normal de tecla debe ignorarse
    assert (
        _decode_win32_key_event(
            key_down=False, vk_code=0x41, unicode_char="a", control_state=0
        )
        is None
    )
