import sys
from pathlib import Path

from PySide6.QtCore import QRect, Qt, QTimer
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QApplication,
    QDockWidget,
    QFileDialog,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSlider,
    QTabWidget,
    QToolBar,
)

from . import __version__, actions, dialogs, files, imaging
from .canvas import Canvas
from .document import Document
from .i18n import settings, tr
from .icons import PATHS, icon
from .properties import PRIVACY, Inspector
from .session import Session
from .shortcuts import Shortcuts

ERRORS = (OSError, ValueError, MemoryError, RuntimeError, OverflowError)


class Window(QMainWindow):
    def __init__(self, paths=()):
        super().__init__()
        self.resize(1200, 780)
        self.setAcceptDrops(True)
        self.tabs = QTabWidget()
        self.tabs.setMovable(True)
        self.tabs.setTabsClosable(True)
        self.setCentralWidget(self.tabs)
        self.rail = QDockWidget(tr("Tools", "Herramientas"))
        self.rail.setTitleBarWidget(QLabel("  PaintCraft"))
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, self.rail)
        self.properties = Inspector()
        self.inspector = QDockWidget(tr("Properties", "Propiedades"))
        self.inspector.setWidget(self.properties)
        self.inspector.setMinimumWidth(225)
        self.inspector.setMaximumWidth(285)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.inspector)
        self.palette_bar = QToolBar(tr("Colors", "Colores"))
        self.addToolBar(Qt.ToolBarArea.BottomToolBarArea, self.palette_bar)
        self.colors()
        self.theme()
        self.commands = actions.build(self)
        self.shortcuts = Shortcuts(self)
        self.tool = "brush"
        self.info = QLabel()
        self.coords = QLabel()
        self.scale = QLabel()
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(5, 3200)
        self.slider.setFixedWidth(150)
        self.slider.setAccessibleName("Zoom")
        self.slider.valueChanged.connect(lambda value: self.canvas.set_zoom(value / 100))
        self.statusBar().addWidget(self.info, 1)
        self.apply_button = QPushButton(tr("Apply", "Aplicar"))
        self.cancel_button = QPushButton(tr("Cancel", "Cancelar"))
        self.apply_button.clicked.connect(lambda: self.canvas.confirm())
        self.cancel_button.clicked.connect(lambda: self.canvas.cancel())
        for button in (self.apply_button, self.cancel_button):
            self.statusBar().addPermanentWidget(button)
        for control in (self.coords, self.scale, self.slider):
            self.statusBar().addPermanentWidget(control)
        self.properties.changed.connect(lambda: self.canvas.refresh())
        self.properties.typing_requested.connect(lambda: self.canvas.focus_editor())
        self.properties.apply_region.connect(
            lambda: self.run(self.canvas.preview_selection, "region")
        )
        self.tabs.currentChanged.connect(self.switched)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self.session = Session(self)
        self.session.offer()
        self.load_paths(paths)
        if not self.tabs.count():
            self.add_blank()

    @property
    def canvas(self) -> Canvas:
        widget = self.tabs.currentWidget()
        assert isinstance(widget, Canvas)
        return widget

    def theme(self):
        scheme = Qt.ColorScheme
        preference = str(settings().value("theme", "auto"))
        QApplication.styleHints().setColorScheme(
            {"light": scheme.Light, "dark": scheme.Dark}.get(preference, scheme.Unknown)
        )
        self.setStyleSheet("""
            QToolButton {padding: 5px; border: 1px solid transparent; border-radius: 5px;}
            QToolButton:hover {background: palette(midlight);}
            QToolButton:checked {background: #41d6bf; border: 2px solid #197468;}
            QToolButton:focus {border: 2px solid palette(highlight);}
            QToolBar {spacing: 3px; padding: 3px;}
            QDockWidget::title {padding: 6px;}
            QTabBar::tab {padding: 6px 12px;}
        """)

    def preferences(self):
        if dialogs.preferences(self):
            self.theme()
            self.session.configure()
            QTimer.singleShot(0, self.retint)

    def retint(self):
        for key in PATHS:
            self.commands[key].setIcon(icon(key))
        self.commands["trim"].setIcon(icon("crop"))

    def colors(self):
        self.palette_bar.addWidget(QLabel("  " + tr("Palette", "Paleta") + "   "))
        for code in [
            "000000",
            "192b44",
            "526579",
            "94a3b8",
            "dce4eb",
            "ffffff",
            "b82542",
            "f54b52",
            "ff8841",
            "ffb356",
            "ffdb32",
            "8bcc54",
            "148a70",
            "41d6bf",
            "21a7dc",
            "2363cf",
            "453388",
            "855ae0",
            "d650b9",
            "ff99b6",
        ]:
            color = QColor("#" + code)
            chip = QPushButton()
            chip.setFixedSize(24, 24)
            chip.setStyleSheet(
                f"QPushButton {{background:#{code}; border:1px solid #82909c; border-radius:5px}} QPushButton:focus,QPushButton:hover {{border:2px solid palette(highlight)}}"
            )
            chip.setToolTip(color.name())
            chip.setAccessibleName(color.name())
            chip.clicked.connect(lambda _, c=color: self.properties.set_color(c))
            chip.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
            chip.customContextMenuRequested.connect(
                lambda _, c=color: self.properties.set_color(c, True)
            )
            self.palette_bar.addWidget(chip)
        self.palette_bar.addWidget(
            QLabel("   " + tr("Right-click for fill", "Clic derecho para relleno"))
        )

    def run(self, callback, key):
        if self.canvas.pending and key not in (
            "plus",
            "minus",
            "fit",
            "actual",
            "full",
            "close",
            "quit",
        ):
            self.commands[self.tool].setChecked(True)
            self.statusBar().showMessage(
                tr(
                    "Apply or cancel the preview first.",
                    "Primero aplique o cancele la vista previa.",
                ),
                3500,
            )
            self.canvas.focus_editor()
            return
        try:
            result = callback()
            if key == "quit" and result:
                return
        except ERRORS as exc:
            if key == "quit":
                print(f"PaintCraft quit failed: {type(exc).__name__}", file=sys.stderr)
                QMessageBox.warning(
                    self,
                    tr("Could not exit cleanly", "No se pudo salir correctamente"),
                    tr(
                        f"PaintCraft could not finish closing ({type(exc).__name__}). The window remains open; retry after checking recovery permissions.",
                        f"PaintCraft no pudo terminar de cerrar ({type(exc).__name__}). La ventana sigue abierta; revise los permisos de recuperación y vuelva a intentarlo.",
                    ),
                )
            else:
                self.error()
            return
        if self.tabs.count():
            self.canvas.refresh()
            self.update_state()
            self.canvas.focus_editor()

    def error(self):
        QMessageBox.warning(
            self,
            "PaintCraft",
            tr(
                "Operation failed. Check image format, dimensions, free space and permissions. Use a separate file for copies.",
                "La operación falló. Revise el formato, las dimensiones, el espacio y los permisos. Use un archivo distinto para las copias.",
            ),
        )

    def about(self):
        QMessageBox.about(
            self,
            "PaintCraft",
            f"<h2>PaintCraft {__version__}</h2>Simple tools. Powerful pixels.<p>"
            + tr(
                "Offline raster editor · Development build",
                "Editor raster sin conexión · Versión en desarrollo",
            ),
        )

    def add_blank(self, w=1280, h=720, transparent=False):
        self.add(Document(imaging.blank(w, h, QColor("transparent" if transparent else "white"))))

    def new(self):
        size = dialogs.dimensions(self)
        if size:
            self.add_blank(*size)

    def open(self):
        names, _ = QFileDialog.getOpenFileNames(
            self,
            tr("Open", "Abrir"),
            "",
            files.image_filter() + ";;" + tr("All files", "Todos los archivos") + " (*)",
        )
        self.load_paths(map(Path, names))

    def load_paths(self, paths):
        for path in paths:
            try:
                self.add(Document(imaging.load(path), path))
            except ERRORS:
                self.error()

    def dragEnterEvent(self, event):
        if any(url.isLocalFile() for url in event.mimeData().urls()):
            event.acceptProposedAction()

    def dropEvent(self, event):
        self.load_paths(
            Path(url.toLocalFile()) for url in event.mimeData().urls() if url.isLocalFile()
        )
        event.acceptProposedAction()

    def add(self, doc):
        self.session.register(doc)
        canvas = Canvas(doc)
        canvas.changed.connect(self.update_state)
        canvas.position.connect(lambda x, y: self.coords.setText(f"X {x}   Y {y}   "))
        canvas.picked.connect(self.properties.set_color)
        canvas.failed.connect(self.error)
        self.tabs.addTab(canvas, "")
        self.tabs.setCurrentWidget(canvas)
        QTimer.singleShot(0, canvas.fit)

    def switched(self, index):
        if index >= 0:
            self.activate(self.canvas.tool if self.canvas.pending else self.tool)

    def activate(self, tool):
        self.tool = tool
        action = self.commands[tool]
        action.setChecked(True)
        opt = self.properties.activate(tool, action.text())
        if not self.canvas.pending:
            self.canvas.set_tool(tool, opt)
        self.canvas.focus_editor()
        self.update_state()

    def update_state(self):
        if not self.tabs.count():
            return
        canvas = self.canvas
        doc = canvas.doc
        if not doc.dirty:
            self.session.forget(doc)
        title = doc.path.name if doc.path else tr("Untitled", "Sin título")
        if doc.dirty or canvas.pending:
            title += " *"
        self.tabs.setTabText(self.tabs.currentIndex(), title)
        self.setWindowTitle(title + " — PaintCraft")
        selected = not doc.selection.isEmpty()
        for key in ("cut", "delete", "none", "trim", "selection"):
            self.commands[key].setEnabled(selected)
        self.commands["undo"].setEnabled(doc.can_undo)
        self.commands["redo"].setEnabled(doc.can_redo)
        if self.tool in PRIVACY:
            self.properties.use.setEnabled(selected and not canvas.pending)
        text = f"{doc.image.width()} × {doc.image.height()} px"
        if selected:
            r = doc.selection
            text += f"   ·   ({r.x()}, {r.y()})  {r.width()} × {r.height()}"
        if canvas.pending and canvas.tool == "text":
            text += tr(
                "   ·   Ctrl+Enter: apply   Esc: cancel",
                "   ·   Ctrl+Enter: aplicar   Esc: cancelar",
            )
        elif canvas.pending:
            text += tr("   ·   Enter: apply   Esc: cancel", "   ·   Enter: aplicar   Esc: cancelar")
        self.info.setText(text)
        self.apply_button.setVisible(canvas.pending)
        self.cancel_button.setVisible(canvas.pending)
        percent = round(canvas.zoom * 100)
        self.scale.setText(f"{percent}%")
        self.slider.blockSignals(True)
        self.slider.setValue(percent)
        self.slider.blockSignals(False)

    def select(self, all_pixels):
        doc = self.canvas.doc
        doc.selection = doc.image.rect() if all_pixels else QRect()

    def transform(self, kind, w=0, h=0):
        self.canvas.doc.transform(kind, w, h)
        self.canvas.fit()

    def resize_image(self):
        size = dialogs.dimensions(self, self.canvas.doc.image)
        if size:
            self.transform("resize", size[0], size[1])

    def allow_close(self, index):
        self.tabs.setCurrentIndex(index)
        doc = self.canvas.doc
        if self.canvas.pending:
            self.canvas.focus_editor()
            QMessageBox.information(
                self,
                "PaintCraft",
                tr(
                    "Apply or cancel the preview first.",
                    "Primero aplique o cancele la vista previa.",
                ),
            )
            return False
        if not doc.dirty:
            return True
        button = QMessageBox.StandardButton
        result = QMessageBox.question(
            self,
            "PaintCraft",
            tr("Save changes?", "¿Guardar los cambios?"),
            button.Save | button.Discard | button.Cancel,
            button.Save,
        )
        if result == button.Save:
            try:
                saved = files.save(self, doc)
                self.update_state()
                return saved
            except ERRORS as exc:
                QMessageBox.warning(
                    self, tr("Save failed", "Error al guardar"), files.save_error(exc)
                )
                return False
        return result == button.Discard

    def close_tab(self, index):
        if self.allow_close(index):
            self.session.forget(self.canvas.doc)
            widget = self.tabs.widget(index)
            self.tabs.removeTab(index)
            if widget is not None:
                widget.deleteLater()
            if not self.tabs.count():
                self.add_blank()

    def closeEvent(self, event):
        if not all(self.allow_close(i) for i in range(self.tabs.count())):
            event.ignore()
        else:
            self.session.timer.stop()
            for doc in self.session.documents():
                try:
                    self.session.forget(doc)
                except ERRORS:
                    QMessageBox.warning(
                        self,
                        tr("Recovery cleanup", "Limpieza de recuperación"),
                        tr(
                            "Could not remove a local recovery copy. It may still contain private data.",
                            "No se pudo eliminar una copia de recuperación local. Puede conservar datos privados.",
                        ),
                    )
            event.accept()
