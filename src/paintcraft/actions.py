from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QActionGroup, QKeySequence
from PySide6.QtWidgets import QGridLayout, QLabel, QToolButton, QWidget

from . import adjustments, files
from .capture import capture
from .i18n import tr
from .icons import PATHS, icon

TOOLS = {
    "select": ("Select", "Seleccionar", "V"),
    "crop": ("Crop", "Recortar", "C"),
    "pencil": ("Pencil", "Lápiz", "P"),
    "brush": ("Brush", "Pincel", "B"),
    "eraser": ("Eraser", "Borrador", "E"),
    "bucket": ("Fill", "Rellenar", "G"),
    "picker": ("Eyedropper", "Cuentagotas", "I"),
    "highlight": ("Highlighter", "Resaltador", ""),
    "line": ("Line", "Línea", "L"),
    "arrow": ("Arrow", "Flecha", "A"),
    "rect": ("Rectangle", "Rectángulo", "R"),
    "ellipse": ("Ellipse", "Elipse", "O"),
    "text": ("Text", "Texto", "T"),
    "marker": ("Number", "Número", ""),
    "pixelate": ("Pixelate", "Pixelar", "M"),
    "blur": ("Blur", "Desenfocar", "U"),
    "redact": ("Redact", "Censurar", "K"),
    "hand": ("Pan", "Desplazar", "H"),
    "zoom": ("Zoom", "Zoom", "Z"),
}


def build(window):
    bar = window.menuBar()
    actions: dict[str, QAction] = {}

    def item(key, en, es, shortcut, callback):
        action = QAction(tr(en, es), window)
        if key in PATHS:
            action.setIcon(icon(key))
        if shortcut:
            action.setShortcut(QKeySequence(shortcut))
            action.setToolTip(f"{action.text()} ({shortcut})")
        action.triggered.connect(lambda: window.run(callback, key))
        menu.addAction(action)
        actions[key] = action
        return action

    def canvas():
        return window.canvas

    def doc():
        return canvas().doc

    menu = bar.addMenu(tr("File", "Archivo"))
    item("new", "New…", "Nuevo…", "Ctrl+N", window.new)
    item("open", "Open…", "Abrir…", "Ctrl+O", window.open)
    item("capture", "Capture screen…", "Capturar pantalla…", "", lambda: capture(window))
    item(
        "new_clip",
        "Paste as new",
        "Pegar como nueva",
        "Ctrl+Shift+V",
        lambda: files.paste(window, doc(), True),
    )
    menu.addSeparator()
    item("save", "Save", "Guardar", "Ctrl+S", lambda: files.save(window, doc()))
    item(
        "save_as",
        "Save as…",
        "Guardar como…",
        "Ctrl+Shift+S",
        lambda: files.save(window, doc(), "save_as"),
    )
    item("export", "Export…", "Exportar…", "Ctrl+E", lambda: files.save(window, doc(), "export"))
    item(
        "compress",
        "Save compressed copy…",
        "Guardar copia comprimida…",
        "",
        lambda: files.compress_copy(window, doc()),
    )
    item(
        "selection",
        "Export selection…",
        "Exportar selección…",
        "",
        lambda: files.save(window, doc(), "selection"),
    )
    item(
        "secure",
        "Export safe copy…",
        "Exportar copia segura…",
        "Ctrl+Shift+E",
        lambda: files.share(window, doc()),
    )
    item(
        "safe_clip",
        "Copy safe image…",
        "Copiar imagen segura…",
        "",
        lambda: files.share(window, doc(), True),
    )
    menu.addSeparator()
    item(
        "close",
        "Close tab",
        "Cerrar pestaña",
        "Ctrl+W",
        lambda: window.close_tab(window.tabs.currentIndex()),
    )
    item("quit", "Quit", "Salir", "Ctrl+Q", window.close)
    menu = bar.addMenu(tr("Edit", "Editar"))
    item("undo", "Undo", "Deshacer", "Ctrl+Z", lambda: doc().undo())
    item("redo", "Redo", "Rehacer", "Ctrl+Y", lambda: doc().redo()).setShortcuts(
        [QKeySequence("Ctrl+Y"), QKeySequence("Ctrl+Shift+Z")]
    )
    menu.addSeparator()
    item("cut", "Cut", "Cortar", "Ctrl+X", lambda: files.copy(doc(), True))
    item("copy", "Copy", "Copiar", "Ctrl+C", lambda: files.copy(doc()))
    item("paste", "Paste", "Pegar", "Ctrl+V", lambda: files.paste(window, doc()))
    item(
        "delete",
        "Delete selection",
        "Eliminar selección",
        "Del",
        lambda: files.clear_selection(doc()),
    )
    item("all", "Select all", "Seleccionar todo", "Ctrl+A", lambda: window.select(True))
    item("none", "Deselect", "Deseleccionar", "Ctrl+D", lambda: window.select(False))
    item("settings", "Preferences…", "Preferencias…", "Ctrl+,", window.preferences)
    menu = bar.addMenu(tr("Image", "Imagen"))
    item("adjust", "Adjustments…", "Ajustes…", "", lambda: adjustments.show(window))
    item(
        "trim", "Crop to selection", "Recortar a selección", "", lambda: window.transform("crop")
    ).setIcon(icon("crop"))
    item("resize", "Resize…", "Redimensionar…", "", window.resize_image)
    for key, en, es in [
        ("right", "Rotate 90° right", "Girar 90° a la derecha"),
        ("left", "Rotate 90° left", "Girar 90° a la izquierda"),
        ("horizontal", "Flip horizontally", "Voltear horizontalmente"),
        ("vertical", "Flip vertically", "Voltear verticalmente"),
    ]:
        item(key, en, es, "", lambda k=key: window.transform(k))
    tools = bar.addMenu(tr("Tools", "Herramientas"))
    group = QActionGroup(window)
    panel = QWidget()
    grid = QGridLayout(panel)
    grid.setSpacing(3)
    grid.setContentsMargins(6, 8, 6, 8)
    for index, (name, (en, es, key)) in enumerate(TOOLS.items()):
        if index == 14:
            menu = tools.addMenu(icon("redact"), tr("Privacy", "Privacidad"))
            label = QLabel(tr("Privacy", "Privacidad"))
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            grid.addWidget(label, 7, 0, 1, 2)
        elif index in (0, 17):
            menu = tools
            if index:
                tools.addSeparator()
        elif index in (2, 8, 12):
            menu.addSeparator()
        action = item(name, en, es, key, lambda n=name: window.activate(n))
        action.setCheckable(True)
        group.addAction(action)
        button = QToolButton()
        button.setDefaultAction(action)
        button.setFixedSize(36, 36)
        button.setAccessibleName(action.text())
        slot = index + (index >= 17)
        grid.addWidget(button, slot // 2 + (index >= 14), slot % 2)
    grid.setRowStretch(11, 1)
    window.rail.setWidget(panel)
    menu = bar.addMenu(tr("View", "Ver"))
    item("plus", "Zoom in", "Acercar", "Ctrl++", lambda: canvas().set_zoom(canvas().zoom * 1.25))
    item("minus", "Zoom out", "Alejar", "Ctrl+-", lambda: canvas().set_zoom(canvas().zoom / 1.25))
    item("actual", "Actual size", "Tamaño real", "Ctrl+1", lambda: canvas().set_zoom(1))
    item("fit", "Fit to window", "Ajustar a ventana", "Ctrl+0", lambda: canvas().fit())
    item(
        "full",
        "Full screen",
        "Pantalla completa",
        "F11",
        lambda: window.showNormal() if window.isFullScreen() else window.showFullScreen(),
    )
    quick = window.addToolBar(tr("Quick access", "Acceso rápido"))
    quick.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
    for key in [
        "new",
        "open",
        "save",
        "save_as",
        "|",
        "undo",
        "redo",
        "|",
        "cut",
        "copy",
        "paste",
        "trim",
        "|",
        "export",
        "secure",
    ]:
        if key == "|":
            quick.addSeparator()
        else:
            quick.addAction(actions[key])
    quick.widgetForAction(actions["secure"]).setToolButtonStyle(
        Qt.ToolButtonStyle.ToolButtonTextBesideIcon
    )
    for widget in (window.rail, window.inspector, window.palette_bar, quick):
        menu.addAction(widget.toggleViewAction())
    menu = bar.addMenu(tr("Help", "Ayuda"))
    item("keys", "Keyboard shortcuts…", "Atajos de teclado…", "", lambda: window.shortcuts.edit())
    item("about", "About PaintCraft", "Acerca de PaintCraft", "", window.about)
    return actions
