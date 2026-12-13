import argparse
import sys
from pathlib import Path

from . import __version__


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="paintcraft", description="PaintCraft — Simple tools. Powerful pixels."
    )
    parser.add_argument("--version", action="version", version=f"PaintCraft {__version__}")
    parser.add_argument("files", nargs="*", type=Path)
    args = parser.parse_args()

    from PySide6.QtGui import QIcon
    from PySide6.QtWidgets import QApplication

    from .window import Window

    app = QApplication(sys.argv[:1])
    app.setApplicationName("PaintCraft")
    app.setOrganizationName("PaintCraft")
    app.setApplicationVersion(__version__)
    app.setWindowIcon(QIcon(str(Path(__file__).with_name("icon.svg"))))
    window = Window(args.files)
    window.show()
    return app.exec()
