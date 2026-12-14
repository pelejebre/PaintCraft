"""Opt-in recovery policy; private documents stay excluded until closed."""

import sys
from weakref import WeakSet

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QMessageBox

from .document import Document
from .i18n import interval_minutes, settings, tr

RECOVERY_SUPPORTED = sys.platform == "linux"


class Session:
    def __init__(self, window):
        self.window = window
        self.store = None
        if RECOVERY_SUPPORTED:
            from .recovery import Recovery

            self.store = Recovery()
        self.private_docs: WeakSet[Document] = WeakSet()
        self.timer = QTimer(window)
        self.timer.timeout.connect(self.tick)
        self.configure()

    def documents(self):
        tabs = self.window.tabs
        return [tabs.widget(i).doc for i in range(tabs.count())]

    def configure(self):
        config = settings()
        self.private = config.value("private", False, type=bool)
        self.timer.stop()
        if self.store is None:
            return
        if self.private or not config.value("recovery", False, type=bool):
            for doc in self.documents():
                self.forget(doc)
                self.register(doc)
        else:
            minutes = interval_minutes(config)
            self.timer.start(minutes * 60_000)

    def register(self, doc):
        if self.private:
            self.private_docs.add(doc)

    def forget(self, doc):
        if self.store is None:
            return
        try:
            self.store.forget(doc)
        except OSError:
            QMessageBox.warning(
                self.window,
                tr("Recovery", "Recuperación"),
                tr(
                    "Could not remove the local recovery copy. It may still contain private data.",
                    "No se pudo eliminar la copia de recuperación local. Puede conservar datos privados.",
                ),
            )

    def tick(self):
        if self.store is None or not self.timer.isActive() or self.private:
            return
        try:
            for doc in self.documents():
                if doc in self.private_docs:
                    continue
                if doc.dirty:
                    self.store.snapshot(doc)
                else:
                    self.store.forget(doc)
        except (OSError, ValueError, MemoryError, RuntimeError):
            self.timer.stop()
            QMessageBox.warning(
                self.window,
                "PaintCraft",
                tr(
                    "Recovery failed and has stopped. Save manually.",
                    "La recuperación falló y se detuvo. Guarde manualmente.",
                ),
            )

    def offer(self):
        if self.store is None or not self.timer.isActive() or self.private:
            return
        button = QMessageBox.StandardButton
        try:
            for path in self.store.available():
                answer = QMessageBox.question(
                    self.window,
                    "PaintCraft",
                    tr(
                        "Restore a document from a previous session?",
                        "¿Recuperar un documento de una sesión anterior?",
                    ),
                    button.Yes | button.Discard | button.Cancel,
                    button.Yes,
                )
                if answer == button.Cancel:
                    break
                if answer == button.Yes:
                    doc = self.store.restore(path)
                    self.window.add(doc)
                    self.store.snapshot(doc)
                self.store.discard(path)
        except (OSError, ValueError, MemoryError, RuntimeError):
            self.window.error()
