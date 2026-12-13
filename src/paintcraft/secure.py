"""Flatten, check and export a separate metadata-free PNG."""

from io import BytesIO
from pathlib import Path

from PIL import Image, ImageChops
from PySide6.QtCore import QRect
from PySide6.QtGui import QColor, QImage

from .document import Document
from .imaging import atomic_write, flatten, from_pil


def _box(rect: QRect) -> tuple[int, int, int, int]:
    return rect.x(), rect.y(), rect.right() + 1, rect.bottom() + 1


def _rgb(value: int) -> tuple[int, int, int]:
    color = QColor.fromRgb(value)
    return color.red(), color.green(), color.blue()


def _verify(image: Image.Image, rect: QRect, color: tuple[int, ...]) -> None:
    extrema = image.crop(_box(rect)).getextrema()
    if extrema != tuple((channel, channel) for channel in color):
        raise ValueError("Redaction verification failed.")


def render(doc: Document, harden: bool) -> QImage:
    """Make an opaque preview; existing solid redactions take priority."""
    raster = flatten(doc.image)
    if harden:
        for area in doc.weak:
            raster.paste((0, 0, 0), _box(area))
            _verify(raster, area, (0, 0, 0))
    for area, rgb in doc.redactions:
        color = _rgb(rgb)
        raster.paste(color, _box(area))
        _verify(raster, area, color)
    return from_pil(raster)


def encode(image: QImage) -> bytes:
    """Encode fresh RGB pixels and verify the decoded PNG against those pixels."""
    raster = flatten(image)
    stream = BytesIO()
    raster.save(stream, format="PNG")
    with Image.open(stream) as decoded:
        if (
            decoded.format != "PNG"
            or decoded.mode != "RGB"
            or decoded.size != raster.size
            or ImageChops.difference(decoded, raster).getbbox()
            or decoded.info
        ):
            raise ValueError("PNG verification failed.")
    return stream.getvalue()


def write(doc: Document, image: QImage, path: Path) -> None:
    """Export a verified preview without changing the document's save point."""
    for source in (doc.path, doc.source):
        if source is None:
            continue
        if path.resolve() == source.resolve() or (
            path.exists() and source.exists() and path.samefile(source)
        ):
            raise ValueError("Secure export cannot overwrite the source image.")
    if image.size() != doc.image.size():
        raise ValueError("Preview dimensions no longer match the document.")
    data = encode(image)
    with Image.open(BytesIO(data)) as decoded:
        for area, rgb in doc.redactions:
            _verify(decoded, area, _rgb(rgb))
    atomic_write(path, data)
