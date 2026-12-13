"""Local, synthetic warm-cache timing; run with QT_QPA_PLATFORM=offscreen."""

from statistics import median
from time import perf_counter

start = perf_counter()


def measure():
    from PySide6.QtGui import QColor
    from PySide6.QtWidgets import QApplication

    from paintcraft.imaging import blank, effect
    from paintcraft.window import Window

    app = QApplication([])
    window = Window()
    window.show()
    app.processEvents()
    print(f"Imports to first event pass: {(perf_counter() - start) * 1000:.1f} ms")
    sample = blank(640, 360, QColor("orange"))
    for kind in ("blur", "pixelate", "redact"):
        durations = []
        for _ in range(15):
            before = perf_counter()
            effect(sample, kind, 16, QColor("black"))
            durations.append((perf_counter() - before) * 1000)
        print(f"{kind}: {median(durations):.3f} ms")
    window.close()


if __name__ == "__main__":
    measure()
