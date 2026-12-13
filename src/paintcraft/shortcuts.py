from PySide6.QtCore import QEvent, QObject
from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import (
    QAbstractSpinBox,
    QApplication,
    QComboBox,
    QDialog,
    QKeySequenceEdit,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
)

from .dialogs import buttons
from .i18n import settings, tr


class Shortcuts(QObject):
    """Keep printable tool keys out of editing controls and reserve canvas gestures."""

    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.defaults = {k: a.shortcuts() for k, a in window.commands.items()}
        config = settings()
        custom = {
            k: QKeySequence.listFromString(str(config.value("keys/" + k)))
            if config.contains("keys/" + k)
            else seq
            for k, seq in self.defaults.items()
        }
        self.apply(self.defaults if self.conflict(custom) else custom)
        app = QApplication.instance()
        if app:
            app.installEventFilter(self)

    def eventFilter(self, obj, event):
        if (
            event.type() == QEvent.Type.ShortcutOverride
            and isinstance(obj, (QLineEdit, QAbstractSpinBox, QKeySequenceEdit))
            and not event.modifiers()
            and event.text().isprintable()
            and event.text()
        ):
            event.accept()
            return True
        return False

    @staticmethod
    def conflict(keys):
        seen = {"Space", "Return", "Enter", "Esc", "Tab"}
        for sequences in keys.values():
            for seq in sequences:
                name = seq.toString()
                if name in seen or seq.count() != 1:
                    return True
                seen.add(name)
        return False

    def apply(self, keys):
        for key, seq in keys.items():
            action = self.window.commands[key]
            action.setShortcuts(seq)
            action.setToolTip(action.text() + (" (" + seq[0].toString() + ")" if seq else ""))

    def edit(self):
        dialog = QDialog(self.window)
        dialog.setWindowTitle(tr("Keyboard shortcuts", "Atajos de teclado"))
        layout = QVBoxLayout(dialog)
        menu = QComboBox()
        current = {}
        for key, action in self.window.commands.items():
            menu.addItem(action.text(), key)
            current[key] = action.shortcuts()
        field = QKeySequenceEdit()
        field.setMaximumSequenceLength(1)
        field.setClearButtonEnabled(True)
        reset = QPushButton(tr("Restore all defaults", "Restaurar todos los valores"))
        label = QLabel()
        for widget in (menu, field, label, reset):
            layout.addWidget(widget)
        buttons(dialog, layout)

        def display():
            seq = current[menu.currentData()]
            field.blockSignals(True)
            field.setKeySequence(seq[0] if seq else QKeySequence())
            field.blockSignals(False)
            label.clear()

        def update(sequence):
            key = menu.currentData()
            old = current[key]
            current[key] = ([sequence] if not sequence.isEmpty() else []) + old[1:]
            if self.conflict(current):
                current[key] = old
                display()
                label.setText(
                    tr("Shortcut reserved or already in use.", "Atajo reservado o en uso.")
                )
            else:
                label.clear()

        def restore():
            current.update(self.defaults)
            display()

        menu.currentIndexChanged.connect(display)
        field.keySequenceChanged.connect(update)
        reset.clicked.connect(restore)
        display()
        if dialog.exec():
            self.apply(current)
            config = settings()
            for key, seq in current.items():
                if seq != self.defaults[key]:
                    config.setValue("keys/" + key, QKeySequence.listToString(seq))
                else:
                    config.remove("keys/" + key)
