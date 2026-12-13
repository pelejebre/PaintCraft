import errno
import struct
import zlib

import pytest
from PIL import Image, PngImagePlugin
from PySide6.QtCore import QPoint, QRect, Qt, QTimer
from PySide6.QtGui import QColor, QImage
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QFileDialog,
    QFontComboBox,
    QMessageBox,
    QSpinBox,
)

from paintcraft import files, imaging
from paintcraft.actions import TOOLS
from paintcraft.window import Window


@pytest.fixture
def editor(qtbot, monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    window = Window()
    window.show()
    qtbot.waitExposed(window)
    yield window
    QApplication.clipboard().clear()
    for i in range(window.tabs.count()):
        page = window.tabs.widget(i)
        page.cancel()
        page.doc.dirty = False
    if window.isVisible():
        window.close()
    window.deleteLater()


def test_tool_activation(editor):
    for tool in TOOLS:
        action = editor.commands[tool]
        action.trigger()
        assert action.isChecked() and not action.icon().isNull()
        assert editor.canvas.tool == tool


def test_quit_after_saving_skips_post_close_work(editor, tmp_path, monkeypatch):
    path = tmp_path / "saved.png"
    editor.canvas.doc.path = path
    editor.canvas.doc.dirty = True
    warnings = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *args: warnings.append(args[-1]))
    editor.commands["save"].trigger()
    assert path.is_file() and not editor.canvas.doc.dirty

    updates = []
    monkeypatch.setattr(editor, "update_state", lambda: updates.append(True))
    editor.commands["quit"].trigger()
    assert not editor.isVisible()
    assert warnings == [] and updates == []
    monkeypatch.undo()


def test_quit_exception_is_reported_as_exit_failure(editor, monkeypatch, capsys):
    warnings = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *args: warnings.append(args))

    def fail():
        raise RuntimeError("no private data in diagnostic")

    editor.run(fail, "quit")
    assert warnings[0][1] == "No se pudo salir correctamente"
    assert "RuntimeError" in warnings[0][2]
    assert "private data" not in warnings[0][2]
    assert "PaintCraft quit failed: RuntimeError" in capsys.readouterr().err


def test_quit_recovery_cleanup_failure_is_specific(editor, monkeypatch):
    editor.canvas.doc.dirty = True
    monkeypatch.setattr(QMessageBox, "question", lambda *_: QMessageBox.StandardButton.Discard)
    warnings = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *args: warnings.append((args[1], args[2])))

    def fail(_):
        raise RuntimeError("recovery cleanup failed")

    monkeypatch.setattr(editor.session, "forget", fail)
    editor.commands["quit"].trigger()
    assert not editor.isVisible()
    assert len(warnings) == 1
    assert warnings[0][0] == "Limpieza de recuperación"
    assert "copia de recuperación" in warnings[0][1]


def test_close_extensionless_uses_save_as(editor, tmp_path, monkeypatch):
    source = tmp_path / "capture"
    Image.new("RGB", (5, 5), "white").save(source, format="PNG")
    original = source.read_bytes()
    editor.load_paths([source])
    doc = editor.canvas.doc
    doc.apply(doc.image.rect(), imaging.blank(5, 5, QColor("blue")), "brush")
    monkeypatch.setattr(QMessageBox, "question", lambda *_: QMessageBox.StandardButton.Save)
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_: ("", ""))
    assert not editor.close() and doc.dirty
    target = tmp_path / "edited"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_: (str(target), ""))
    assert editor.close()
    assert imaging.load(target.with_suffix(".png")) == doc.image
    assert not doc.dirty and source.read_bytes() == original


@pytest.mark.parametrize(
    "error", [PermissionError(), FileNotFoundError(), OSError(errno.ENOSPC, "full")]
)
def test_close_failed_save_preserves_edits(editor, tmp_path, monkeypatch, error):
    doc = editor.canvas.doc
    doc.path = tmp_path / "example.png"
    doc.dirty = True
    warnings = []

    def fail(*_):
        raise error

    monkeypatch.setattr(imaging, "save", fail)
    monkeypatch.setattr(QMessageBox, "question", lambda *_: QMessageBox.StandardButton.Save)
    monkeypatch.setattr(QMessageBox, "warning", lambda _, title, message: warnings.append(message))
    assert not editor.close()
    assert editor.isVisible() and doc.dirty
    assert warnings == [files.save_error(error)]
    assert warnings[0] != files.save_error(ValueError())
    monkeypatch.setattr(QMessageBox, "question", lambda *_: QMessageBox.StandardButton.Discard)
    assert editor.close() and len(warnings) == 1


def test_two_tabs_and_close_confirmation(editor, qtbot, monkeypatch):
    page = editor.canvas
    qtbot.mouseClick(page, Qt.MouseButton.LeftButton, pos=page.rect().center())
    assert page.doc.dirty
    editor.add_blank(100, 50, True)
    assert not editor.commands["undo"].isEnabled()
    editor.tabs.setCurrentIndex(0)
    editor.commands["undo"].trigger()
    assert not page.doc.dirty
    editor.commands["redo"].trigger()
    assert page.doc.dirty
    monkeypatch.setattr(QMessageBox, "question", lambda *_: QMessageBox.StandardButton.Cancel)
    editor.close_tab(0)
    assert editor.tabs.count() == 2
    monkeypatch.setattr(QMessageBox, "question", lambda *_: QMessageBox.StandardButton.Discard)
    editor.close_tab(0)
    assert editor.tabs.count() == 1
    assert not editor.canvas.doc.can_undo


def test_crop_shape_text_and_save(editor, qtbot, monkeypatch, tmp_path):
    page = editor.canvas
    page.doc.selection = QRect(50, 40, 400, 300)
    page.refresh()
    editor.commands["trim"].trigger()
    assert page.doc.image.rect() == QRect(0, 0, 400, 300)
    editor.commands["rect"].trigger()
    center = page.rect().center()
    qtbot.mousePress(page, Qt.MouseButton.LeftButton, pos=center - QPoint(40, 40))
    qtbot.mouseRelease(page, Qt.MouseButton.LeftButton, pos=center + QPoint(40, 40))
    shape = page.doc.image.copy()
    assert shape != imaging.blank(400, 300, QColor("white"))
    editor.commands["text"].trigger()
    qtbot.mouseClick(page, Qt.MouseButton.LeftButton, pos=center)
    page.editor.item.setPlainText("Prueba ñ\nTest")
    assert page.pending
    editor.apply_button.click()
    assert shape != page.doc.image
    path = tmp_path / "captura ñ.png"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_: (str(path), "PNG (*.png)"))
    editor.commands["save_as"].trigger()
    assert not page.doc.dirty
    assert imaging.load(path) == page.doc.image


def test_inline_typography_and_shortcuts(editor, qtbot):
    editor.activate("text")
    page = editor.canvas
    page.set_zoom(1)
    original = page.doc.image.copy()
    qtbot.mouseClick(page, Qt.MouseButton.LeftButton, pos=page.rect().center())
    box = page.editor
    qtbot.keyClicks(box, "Paper")
    assert page.tool == "text" and box.item.toPlainText() == "Paper"
    inspector = editor.properties.body
    family = inspector.findChild(QFontComboBox)
    family.setCurrentIndex(0 if family.currentIndex() != 0 else 1)
    inspector.findChild(QSpinBox).setValue(36)
    editor.properties.set_color(QColor("red"))
    assert box.item.font().family() == family.currentFont().family()
    assert box.item.font().pixelSize() == 48
    assert box.item.defaultTextColor() == QColor("red")
    assert page.doc.image == original and not page.doc.can_undo
    qtbot.keyClick(box, Qt.Key.Key_Return, Qt.KeyboardModifier.ControlModifier)
    assert not page.pending and not box.isVisible()
    assert page.doc.image != original
    page.doc.undo()
    assert page.doc.image == original and not page.doc.can_undo


def chunks(data):
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    offset = 8
    while offset < len(data):
        length, kind = struct.unpack_from(">I4s", data, offset)
        end = offset + 8 + length
        assert zlib.crc32(data[offset + 4 : end]) == struct.unpack_from(">I", data, end)[0]
        yield kind
        offset = end + 4
    assert offset == len(data)


def test_privacy_workflow(editor, tmp_path, monkeypatch):
    original = tmp_path / "original.png"
    out = tmp_path / "safe.png"
    metadata = PngImagePlugin.PngInfo()
    metadata.add_text("Comment", "fake example")
    Image.new("RGB", (150, 100), "orange").save(original, pnginfo=metadata)
    source = original.read_bytes()
    editor.load_paths([original])
    page = editor.canvas
    for x, kind in enumerate(("pixelate", "blur", "redact")):
        editor.commands[kind].trigger()
        page.doc.selection = QRect(x * 40, 0, 25, 25)
        page.refresh()
        editor.properties.use.click()
        assert page.pending
        editor.apply_button.click()
    monkeypatch.setattr(files, "destination", lambda *_: out)

    def accept():
        dialog = QApplication.activeModalWidget()
        assert isinstance(dialog, QDialog)
        dialog.accept()

    for cmd in ("secure", "safe_clip"):
        QTimer.singleShot(0, accept)
        editor.commands[cmd].trigger()
    data = out.read_bytes()
    assert set(chunks(data)) == {b"IHDR", b"IDAT", b"IEND"}
    assert original.read_bytes() == source
    decoded = QImage.fromData(data)
    for x in (0, 40, 80):
        assert decoded.copy(x, 0, 25, 25).convertToFormat(imaging.RGBA) == imaging.blank(
            25, 25, QColor("black")
        )
    assert decoded.pixelColor(130, 20) == QColor("orange")
    mime = QApplication.clipboard().mimeData()
    assert mime.formats() == ["image/png"]
    assert bytes(mime.data("image/png")) == data
    files.paste(editor, page.doc, True)
    assert editor.canvas.doc.dirty and editor.canvas.doc.path is None


def test_mosaic_partial_edges():
    image = imaging.blank(5, 3, QColor("white"))
    image.setPixelColor(4, 2, QColor("red"))
    mosaic = imaging.effect(image, "pixelate", 2, QColor())
    assert mosaic.pixelColor(4, 2) == QColor("red")
    assert mosaic.pixelColor(3, 2) == QColor("white")


def test_private_mode_stops_snapshots(editor, tmp_path, monkeypatch):
    from PySide6.QtCore import QSettings

    from paintcraft import session
    from paintcraft.recovery import Recovery

    root = tmp_path / "recovery"
    config = QSettings(str(tmp_path / "prefs.ini"), QSettings.Format.IniFormat)
    monkeypatch.setattr(session, "settings", lambda: config)
    config.setValue("recovery", True)
    current = editor.session
    current.store = Recovery(root)
    current.configure()
    editor.canvas.doc.dirty = True
    current.tick()
    assert len(list(root.iterdir())) == 1
    config.setValue("private", True)
    current.configure()
    editor.add_blank(10, 10)
    editor.canvas.doc.dirty = True
    current.tick()
    assert not list(root.iterdir())
    config.setValue("private", False)
    current.configure()
    current.tick()
    assert not list(root.iterdir())


def test_selected_fill_and_clipboard(editor, qtbot):
    page = editor.canvas
    doc = page.doc
    doc.selection = QRect(620, 340, 40, 40)
    editor.commands["bucket"].trigger()
    qtbot.mouseClick(page, Qt.MouseButton.LeftButton, pos=page.rect().center())
    assert doc.image.pixelColor(640, 360) == editor.properties.primary
    assert doc.image.pixelColor(619, 360) == QColor("white")
    editor.commands["cut"].trigger()
    assert doc.image.pixelColor(640, 360).alpha() == 0
    editor.commands["paste"].trigger()
    assert doc.image.pixelColor(640, 360) == editor.properties.primary
