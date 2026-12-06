"""Script directo para ejecutar Fase 0 sin instalar el paquete."""

from pathlib import Path
import sys

SRC_DIR = Path(__file__).resolve().parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from typer_tui.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
