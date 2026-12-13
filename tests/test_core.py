from io import BytesIO
from pathlib import Path

import pytest
from PIL import Image
from PySide6.QtCore import QRect
from PySide6.QtGui import QColor, QImage

from paintcraft import secure
from paintcraft.document import Document
from paintcraft.imaging import blank, effect, from_pil, load, save, to_pil

RED = QColor("red")
WHITE = QColor("white")
BLACK = QColor("black")


def paint(doc: Document, area: QRect, label: str, color: QColor = RED) -> None:
    doc.apply(area, blank(area.width(), area.height(), color), label)


def test_conversion_owns_pixels_and_respects_row_stride():
    data = bytes(range(24))
    image = QImage(data, 2, 2, 12, QImage.Format.Format_RGBA8888)
    pil = to_pil(image)
    assert pil.mode == "RGBA"
    assert pil.tobytes() == data[:8] + data[12:20]
    copy = from_pil(pil)
    pil.putpixel((0, 0), (1, 1, 1, 1))
    assert copy.pixelColor(0, 0) == QColor(0, 1, 2, 3)
    assert copy.format() == QImage.Format.Format_RGBA8888


@pytest.mark.parametrize("ext", ["PNG", "jpeg", "jpg", "bmp", "webp", "tiff", "tif"])
def test_round_trip(tmp_path, ext):
    path = tmp_path / f"sample.{ext}"
    image = blank(7, 5, QColor(6, 70, 134, 128))
    save(image, path)
    result = load(path)
    assert result.size() == image.size()
    if ext in {"jpg", "jpeg", "bmp"}:
        color = result.pixelColor(0, 0)
        assert color.alpha() == 255
        assert color.red() == pytest.approx(130, abs=2)
    else:
        assert result == image


def test_orientation(tmp_path):
    source = Image.new("RGB", (4, 2), "white")
    exif = source.getexif()
    exif[274] = 6
    path = tmp_path / "source.jpg"
    source.save(path, exif=exif)
    assert load(path).rect() == QRect(0, 0, 2, 4)


def test_atomic_failure_and_invalid_arguments(tmp_path, monkeypatch):
    path = tmp_path / "out.png"
    path.write_bytes(b"old")
    image = blank(1, 1, RED)

    def fail(*args):
        raise OSError("replace failed")

    monkeypatch.setattr(Path, "replace", fail)
    with pytest.raises(OSError):
        save(image, path)
    with pytest.raises(OSError):
        secure.write(Document(image), image, path)
    assert path.read_bytes() == b"old"
    assert list(tmp_path.iterdir()) == [path]
    with pytest.raises(ValueError):
        save(image, path.with_suffix(".gif"))
    with pytest.raises(ValueError):
        blank(0, 1, WHITE)
    with pytest.raises(ValueError):
        effect(image, "invalid", 1, BLACK)


def test_cropped_effects():
    image = blank(6, 2, WHITE)
    image.setPixelColor(0, 0, BLACK)
    mosaic = effect(image, "pixelate", 2, RED)
    assert mosaic.pixelColor(0, 0) == mosaic.pixelColor(1, 1) != WHITE
    assert mosaic.pixelColor(2, 0) == WHITE
    blurred = effect(image, "blur", 1, BLACK)
    assert 0 < blurred.pixelColor(0, 0).red() < blurred.pixelColor(1, 0).red() < 255
    assert effect(image, "redact", 1, QColor(255, 0, 0, 0)) == blank(6, 2, RED)
    assert image.pixelColor(0, 0) == BLACK


def test_history_branch_and_pasted_document(tmp_path):
    doc = Document(blank(8, 8, RED))
    assert not doc.dirty and not doc.can_undo and not doc.can_redo
    doc.dirty = True
    rect = QRect(3, 5, 1, 2)
    transparent = QColor(7, 8, 9, 0)
    paint(doc, rect, "erase", transparent)
    assert doc.image.pixelColor(3, 5) == transparent
    assert doc.image.pixelColor(2, 5) == RED
    doc.mark_saved(tmp_path / "save.png")
    assert not doc.dirty
    doc.undo()
    assert doc.dirty and doc.image == blank(8, 8, RED)
    doc.redo()
    assert not doc.dirty and doc.image.pixelColor(3, 5) == transparent
    doc.undo()
    paint(doc, rect, "pen", WHITE)
    assert doc.dirty and not doc.can_redo
    doc.undo()
    assert doc.dirty


def test_history_budget_is_regional(monkeypatch):
    monkeypatch.setattr(Document, "MAX_BYTES", 16)
    doc = Document(blank(100, 100, WHITE))
    for x in range(3):
        paint(doc, QRect(x, 0, 1, 1), "pen")
    doc.undo()
    doc.undo()
    assert not doc.can_undo and doc.dirty
    assert doc.image.pixelColor(0, 0) == RED
    assert doc.image.pixelColor(1, 0) == WHITE
    doc.replace(blank(10, 10, BLACK), "new canvas")
    assert not doc.can_redo and not doc.can_undo


def test_invalid_edits_are_transactional():
    doc = Document(blank(3, 3, WHITE))
    with pytest.raises(ValueError):
        doc.apply(QRect(0, 0, 2, 2), doc.image, "pen")
    with pytest.raises(ValueError):
        paint(doc, QRect(-1, 0, 2, 2), "redact")
    for kind in ("crop", "resize", "other"):
        with pytest.raises(ValueError):
            doc.transform(kind)
    assert not doc.dirty and not doc.can_undo


@pytest.mark.parametrize(
    ("kind", "expected"),
    [
        ("left", QRect(1, 3, 1, 2)),
        ("right", QRect(2, 1, 1, 2)),
        ("horizontal", QRect(3, 1, 2, 1)),
        ("vertical", QRect(1, 2, 2, 1)),
        ("resize", QRect(0, 1, 3, 3)),
        ("crop", QRect(0, 0, 1, 1)),
    ],
)
@pytest.mark.parametrize("label", ["blur", "redact"])
def test_geometry_and_history(kind, expected, label):
    doc = Document(blank(6, 4, WHITE))
    area = QRect(1, 1, 2, 1)
    paint(doc, area, label)
    original = QImage(doc.image)
    doc.selection = QRect(2, 1, 3, 3)
    doc.transform(kind, 5, 7)
    assert doc.selection.isEmpty()
    transformed = QImage(doc.image)
    doc.undo()
    assert doc.image == original
    doc.redo()
    assert doc.image == transformed
    if kind != "resize":
        assert doc.image.pixelColor(expected.topLeft()) == RED
    doc.replace(blank(doc.image.width(), doc.image.height(), WHITE), "clear")
    target = Document(QImage(doc.image))
    paint(target, expected, "pen", BLACK if label == "blur" else RED)
    assert secure.render(doc, True) == target.image


def test_overlap_coverage_undo_and_crop():
    doc = Document(blank(6, 6, WHITE))
    paint(doc, QRect(0, 0, 5, 5), "pixelate")
    paint(doc, QRect(1, 1, 3, 3), "redact")
    paint(doc, QRect(2, 2, 3, 3), "redact", WHITE)
    paint(doc, doc.image.rect(), "pen", QColor("blue"))
    output = secure.render(doc, True)
    assert output.pixelColor(0, 0) == BLACK
    assert output.pixelColor(1, 1) == RED
    assert output.pixelColor(2, 2) == WHITE
    assert secure.render(doc, False).pixelColor(0, 0) == QColor("blue")
    assert doc.image.pixelColor(1, 1) == QColor("blue")
    paint(doc, doc.image.rect(), "redact")
    assert not doc.weak
    doc.undo()
    assert doc.weak
    doc.selection = QRect(5, 5, 1, 1)
    doc.transform("crop")
    assert not doc.weak and not doc.redactions


def test_secure_png_and_source_aliases(tmp_path):
    path = tmp_path / "original.png"
    path.write_bytes(b"original")
    image = blank(4, 3, QColor(23, 45, 67, 0))
    image.setText("Comment", "private")
    doc = Document(image, path)
    doc.mark_saved(tmp_path / "edited.png")
    paint(doc, QRect(2, 1, 1, 1), "redact")
    preview = secure.render(doc, False)
    assert preview.pixelColor(0, 0) == WHITE
    link = tmp_path / "link.png"
    link.symlink_to(path)
    hard = tmp_path / "hard.png"
    hard.hardlink_to(path)
    for alias in (path, link, hard, tmp_path / "edited.png"):
        with pytest.raises(ValueError):
            secure.write(doc, preview, alias)
    assert path.read_bytes() == b"original"
    target = tmp_path / "out.png"
    secure.write(doc, preview, target)
    assert doc.dirty
    data = target.read_bytes()
    assert b"private" not in data
    with Image.open(BytesIO(data)) as decoded:
        assert decoded.format == "PNG" and decoded.mode == "RGB"
        assert decoded.getpixel((2, 1)) == (255, 0, 0)
        assert not decoded.info
    preview.fill(BLACK)
    with pytest.raises(ValueError):
        secure.write(doc, preview, target)
    assert target.read_bytes() == data
