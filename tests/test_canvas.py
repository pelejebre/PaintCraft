import pytest
from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtGui import QColor

from paintcraft.canvas import Canvas
from paintcraft.document import Document
from paintcraft.drawing import Options
from paintcraft.imaging import blank, effect

LEFT = Qt.MouseButton.LeftButton
WHITE = QColor("white")
RED = QColor("red")


@pytest.fixture
def canvas(qtbot):
    widget = Canvas(Document(blank(120, 100, WHITE)))
    qtbot.addWidget(widget)
    widget.resize(120, 100)
    widget.show()
    return widget


def drag(qtbot, canvas, start, end, mod=Qt.KeyboardModifier.NoModifier):
    qtbot.mousePress(canvas, LEFT, mod, QPoint(*start))
    qtbot.mouseMove(canvas, QPoint(*end))
    qtbot.mouseRelease(canvas, LEFT, mod, QPoint(*end))


def test_redaction_move_resize_margin_and_confirm(qtbot, canvas):
    canvas.set_tool("redact", Options(color=RED, amount=3))
    drag(qtbot, canvas, (5, 5), (34, 34))
    drag(qtbot, canvas, (15, 15), (30, 30))
    drag(qtbot, canvas, (49, 49), (60, 55))
    doc = canvas.doc
    assert doc.selection == QRect(20, 20, 41, 36)
    assert canvas.pending and not doc.dirty
    preview = canvas.grab().toImage()
    assert preview.pixelColor(32, 32) == RED
    assert preview.pixelColor(10, 10) == WHITE
    qtbot.keyClick(canvas, Qt.Key.Key_Return)
    assert not canvas.pending
    assert doc.redactions == ((QRect(17, 17, 47, 42), RED.rgb()),)
    doc.undo()
    assert doc.image.pixelColor(32, 32) == WHITE


@pytest.mark.parametrize("kind", ["blur", "pixelate"])
def test_effect_regenerated_from_original(qtbot, canvas, kind):
    canvas.set_tool("rect", Options(filled=True, fill=RED))
    drag(qtbot, canvas, (5, 5), (44, 44))
    doc = canvas.doc
    original = doc.image.copy()
    doc.selection = area = QRect(20, 10, 60, 60)
    canvas.set_tool(kind, Options(amount=12))
    canvas.preview_selection()
    qtbot.keyClick(canvas, Qt.Key.Key_Escape)
    assert not canvas.pending and doc.image == original and doc.selection == area
    canvas.preview_selection()
    canvas.options.amount = 5
    canvas.refresh()
    canvas.confirm()
    assert doc.image.copy(area) == effect(original.copy(area), kind, 5, RED)
    assert doc.weak == (area,)


def test_crop_cancel_and_confirm(qtbot, canvas):
    canvas.set_tool("crop", Options())
    drag(qtbot, canvas, (50, 50), (10, 10))
    assert canvas.pending
    assert canvas.doc.selection == QRect(10, 10, 41, 41)
    canvas.cancel()
    assert canvas.doc.selection.isEmpty()
    drag(qtbot, canvas, (10, 10), (40, 50))
    canvas.confirm()
    assert canvas.doc.image.rect() == QRect(0, 0, 31, 41)


@pytest.mark.parametrize(
    "tool", ["line", "rect", "ellipse", "arrow", "highlight", "pencil", "brush", "eraser"]
)
def test_drag_is_one_undoable_edit(qtbot, canvas, tool):
    before = canvas.doc.image.copy()
    canvas.set_tool(tool, Options(color=RED, width=5))
    drag(qtbot, canvas, (10, 20), (75, 58))
    assert canvas.doc.image != before
    if tool == "eraser":
        assert canvas.doc.image.pixelColor(40, 38).alpha() == 0
    canvas.doc.undo()
    assert canvas.doc.image == before and not canvas.doc.can_undo


def test_bucket_respects_boundary_and_picker(qtbot, canvas):
    canvas.set_tool("pencil", Options(width=1))
    drag(qtbot, canvas, (60, 0), (60, 99))
    canvas.set_tool("bucket", Options(color=RED))
    qtbot.mouseClick(canvas, LEFT, pos=QPoint(5, 5))
    assert canvas.doc.image.pixelColor(59, 99) == RED
    assert canvas.doc.image.pixelColor(61, 99) == WHITE
    canvas.set_tool("picker", Options())
    with qtbot.waitSignal(canvas.picked) as result:
        qtbot.mouseClick(canvas, LEFT, pos=QPoint(30, 30))
    assert result.args == [RED]


def test_text_and_marker_numbers(qtbot, canvas):
    canvas.set_tool("text", Options())
    qtbot.mouseClick(canvas, LEFT, pos=QPoint(2, 2))
    qtbot.keyClicks(canvas.editor, "Test")
    qtbot.keyClick(canvas.editor, Qt.Key.Key_Return)
    qtbot.keyClicks(canvas.editor, "Test")
    assert canvas.editor.item.toPlainText() == "Test\nTest"
    assert canvas.pending and not canvas.doc.dirty
    canvas.confirm()
    assert canvas.doc.image.copy(0, 32, 60, 30) != blank(60, 30, WHITE)
    canvas.set_tool("marker", Options())
    for x in (20, 70):
        qtbot.mouseClick(canvas, LEFT, pos=QPoint(x, 80))
    assert canvas.doc.image.copy(8, 68, 25, 25) != canvas.doc.image.copy(58, 68, 25, 25)


def test_inline_box_geometry_and_cancel(qtbot, canvas):
    canvas.set_tool("text", Options())
    drag(qtbot, canvas, (12, 12), (90, 72))
    assert canvas.editor.geometry() == QRect(12, 12, 79, 61)
    drag(qtbot, canvas, (30, 7), (40, 12))
    assert canvas.editor.geometry() == QRect(22, 17, 79, 61)
    drag(qtbot, canvas, (106, 83), (111, 88))
    assert canvas.editor.geometry() == QRect(22, 17, 84, 66)
    qtbot.keyClicks(canvas.editor, "Hi")
    canvas.set_zoom(2)
    assert canvas.editor.width() == 168
    qtbot.keyClick(canvas.editor, Qt.Key.Key_Escape)
    assert not canvas.pending and not canvas.doc.can_undo
    assert canvas.doc.selection.isEmpty()


def test_zoom_pan_shift_selection(qtbot, canvas):
    canvas.set_zoom(2)
    qtbot.keyPress(canvas, Qt.Key.Key_Space)
    drag(qtbot, canvas, (20, 20), (40, 30))
    qtbot.keyRelease(canvas, Qt.Key.Key_Space)
    drag(qtbot, canvas, (20, 20), (60, 40), Qt.KeyboardModifier.ShiftModifier)
    assert canvas.doc.selection == QRect(30, 30, 21, 21)
