"""Line glyphs on a 24-unit grid, tinted from the active desktop palette."""

from PySide6.QtGui import QIcon, QPalette, QPixmap
from PySide6.QtWidgets import QApplication

PATHS = {
    "select": "M4 8V4h4m8 0h4v4m0 8v4h-4m-8 0H4v-4M4 11v2m16-2v2M11 4h2m-2 16h2",
    "crop": "M6 2v16h16M2 6h16v16",
    "pencil": "M3 21l2-6L17 3l4 4L9 19zM14 6l4 4",
    "brush": "M10 14c-6-2-4 5-8 6q10 3 10-4L21 5q1-4-3-2zM9 13l4 4",
    "eraser": "M3 14 14 3l7 7-10 11H9zM8 9l7 7m-5 5h11",
    "bucket": "M3 12l9-9 9 9-9 9zM3 12h18M5 2l7 8M21 16q-3 5 0 5t0-5",
    "picker": "M4 17 15 6l3 3L7 20l-4 1zM12 5l7 7m-4-5 4-4q3-1 2 2l-4 4",
    "highlight": "M3 21h18M5 16 17 3l5 5-12 12zM8 13l5 5",
    "line": "M4 20 20 4",
    "rect": "M3 5h18v14H3z",
    "ellipse": "M21 12a9 7 0 1 1-18 0 9 7 0 1 1 18 0",
    "arrow": "M3 21 20 4M9 4h11v11",
    "text": "M4 8V4h16v4M12 4v16m-4 0h8",
    "marker": "M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0M10 10l2-2v8m-2 0h4",
    "pixelate": "M3 3h18v18H3zM9 3v18m6-18v12M3 9h12M3 15h18M5 5l2 2m4 4 2 2m4 4 2 2",
    "blur": "M12 2Q5 11 5 15a7 7 0 0 0 14 0Q19 11 12 2M9 15q0 3 3 3",
    "redact": "M12 2 3 6q0 12 9 16 9-4 9-16zM8 12h8M8 14h8",
    "hand": "M7 14V6q2-3 3 0v5-8q2-2 3 0v8-6q2-2 3 0v7-4q3-2 3 1v7q0 6-7 6-4 0-6-4L2 12q1-3 5 2",
    "zoom": "M16 16l6 6M18 10a8 8 0 1 1-16 0 8 8 0 1 1 16 0M6 10h8m-4-4v8",
    "new": "M5 3h10l4 4v14H5zM8 13h8m-4-4v8",
    "open": "M3 19V5h7l3 3h7v3M3 19l3-8h16l-3 8z",
    "save": "M3 3h14l4 4v14H3zM8 3v6h8V3M7 21v-8h10v8",
    "save_as": "M3 20V3h14l3 3M8 3v6h8V3M9 21l2-5 8-8 3 3-8 8z",
    "undo": "M9 5 3 11l6 6M3 11h10q8 0 8 9",
    "redo": "M15 5l6 6-6 6m6-6H11q-8 0-8 9",
    "copy": "M8 8h13v13H8zM15 5V3H3v12h2",
    "cut": "M5 3l15 18M5 21 20 3M8 6a3 3 0 1 1-6 0 3 3 0 1 1 6 0M8 18a3 3 0 1 1-6 0 3 3 0 1 1 6 0",
    "paste": "M8 5H4v16h16V5h-4M8 3h8v4H8zM8 12h8m-8 4h5",
    "export": "M12 15V2m-6 6 6-6 6 6M4 14v7h16v-7",
    "secure": "M12 2 3 6q0 12 9 16 9-4 9-16zM8 12l3 3 5-6",
}


def icon(name: str) -> QIcon:
    tint = QApplication.palette().color(QPalette.ColorRole.WindowText).name()
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 24 24">'
        f'<path fill="none" stroke="{tint}" stroke-width="1.8" stroke-linecap="round" '
        f'stroke-linejoin="round" d="{PATHS[name]}"/></svg>'
    )
    pixmap = QPixmap()
    pixmap.loadFromData(svg.encode(), "SVG")
    return QIcon(pixmap)
