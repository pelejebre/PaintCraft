import os

import pytest
from PIL import Image
from PySide6.QtCore import QTimer
from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import QApplication, QComboBox, QKeySequenceEdit, QSpinBox

from paintcraft.adjustments import adjust
from paintcraft.shortcuts import Shortcuts
from paintcraft.window import Window


@pytest.mark.parametrize(
    "kind",
    ["brightness", "contrast", "saturation", "sharpness", "threshold", "invert", "grayscale"],
)
def test_alpha(kind):
    source = Image.new("RGBA", (2, 1), (24, 75, 231, 127))
    source.putpixel((1, 0), (255, 255, 255, 0))
    result = adjust(source, kind, 65)
    assert result.getchannel("A").tobytes() == b"\x7f\x00"
    assert source.getpixel((0, 0)) == (24, 75, 231, 127)


def test_settings_migrate_once_from_linpaint(monkeypatch, tmp_path):
    from PySide6.QtCore import QSettings

    from paintcraft.i18n import settings

    original_config = os.environ["XDG_CONFIG_HOME"]
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, str(tmp_path))
    legacy = QSettings(
        QSettings.Format.IniFormat, QSettings.Scope.UserScope, "LinPaint", "LinPaint"
    )
    current = QSettings(
        QSettings.Format.IniFormat, QSettings.Scope.UserScope, "PaintCraft", "PaintCraft"
    )
    current.clear()
    current.sync()
    legacy.clear()
    legacy.setValue("language", "es")
    legacy.setValue("theme", "dark")
    legacy.sync()
    current = settings()
    assert current.value("language") == "es"
    assert current.value("theme") == "dark"
    current.setValue("language", "en")
    assert settings().value("language") == "en"
    QSettings.setPath(
        QSettings.Format.IniFormat,
        QSettings.Scope.UserScope,
        original_config,
    )


def test_legacy_package_entrypoint():
    from linpaint.app import main as old_main
    from paintcraft.app import main as new_main

    assert old_main is new_main


def test_shortcuts_conflicts():
    assert Shortcuts.conflict({"one": [QKeySequence("A")], "two": [QKeySequence("A")]})
    assert Shortcuts.conflict({"tool": [QKeySequence("Esc")]})
    assert not Shortcuts.conflict({"tool": [QKeySequence("P")]})


def test_dialogs(qtbot, tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    window = Window()
    qtbot.addWidget(window)
    window.show()

    def run(command, edit):
        def finish():
            dialog = QApplication.activeModalWidget()
            try:
                edit(dialog)
            finally:
                dialog.accept()

        QTimer.singleShot(0, finish)
        window.commands[command].trigger()

    run("new", lambda d: d.findChild(QComboBox).setCurrentIndex(0))
    assert window.canvas.doc.image.width() == 640
    run("resize", lambda d: d.findChild(QSpinBox).setValue(320))
    assert window.canvas.doc.image.height() == 240
    run("adjust", lambda d: d.findChild(QComboBox).setCurrentIndex(4))
    assert window.canvas.doc.image.pixelColor(10, 10).name() == "#000000"
    window.canvas.doc.dirty = False
    run("keys", lambda d: d.findChild(QKeySequenceEdit).setKeySequence(QKeySequence("Ctrl+Alt+N")))
    assert window.commands["new"].shortcut() == QKeySequence("Ctrl+Alt+N")
    run("settings", lambda d: d.findChild(QComboBox).setCurrentIndex(2))
