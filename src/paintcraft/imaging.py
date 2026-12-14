"""Owned RGBA rasters at the Qt/Pillow boundary and atomic image I/O."""

import os
from io import BytesIO
from pathlib import Path
from tempfile import NamedTemporaryFile

from PIL import Image, ImageFilter, ImageOps
from PySide6.QtGui import QColor, QImage

RGBA = QImage.Format.Format_RGBA8888
_FORMATS = {
    ".png": "PNG",
    ".jpg": "JPEG",
    ".jpeg": "JPEG",
    ".bmp": "BMP",
    ".webp": "WEBP",
    ".tif": "TIFF",
    ".tiff": "TIFF",
}


def check_size(width: int, height: int) -> None:
    if min(width, height) <= 0 or max(width, height) > 16384 or width * height > 64_000_000:
        raise ValueError("Image dimensions must be positive and at most 64 megapixels.")


def blank(width: int, height: int, color: QColor) -> QImage:
    check_size(width, height)
    image = QImage(width, height, RGBA)
    if image.isNull():
        raise MemoryError("Cannot allocate image.")
    image.fill(color)
    return image


def to_pil(image: QImage) -> Image.Image:
    check_size(image.width(), image.height())
    rgba = image.convertToFormat(RGBA)
    return Image.frombytes(
        "RGBA",
        (rgba.width(), rgba.height()),
        bytes(rgba.constBits()),
        "raw",
        "RGBA",
        rgba.bytesPerLine(),
    )


def from_pil(image: Image.Image) -> QImage:
    check_size(*image.size)
    data = image.tobytes() if image.mode == "RGBA" else image.convert("RGBA").tobytes()
    result = QImage(data, image.width, image.height, image.width * 4, RGBA).copy()
    if result.isNull():
        raise MemoryError("Cannot allocate image.")
    return result


def load(path: Path) -> QImage:
    try:
        with Image.open(path, formats=tuple(set(_FORMATS.values()))) as source:
            check_size(*source.size)
            if getattr(source, "n_frames", 1) != 1:
                raise ValueError("Multi-frame images are not supported.")
            return from_pil(ImageOps.exif_transpose(source))
    except (Image.DecompressionBombError, SyntaxError, IndexError) as exc:
        raise ValueError("Invalid image") from exc


def flatten(image: QImage) -> Image.Image:
    rgba = to_pil(image)
    result = Image.new("RGB", rgba.size, "white")
    result.paste(rgba, mask=rgba.getchannel("A"))
    return result


def atomic_write(path: Path, data: bytes) -> None:
    temporary = None
    try:
        with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        temporary.replace(path)
    except BaseException:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
        raise


def can_save(path: Path) -> bool:
    return path.suffix.lower() in _FORMATS


def format_for_path(path: Path) -> str | None:
    return _FORMATS.get(path.suffix.lower())


def save(image: QImage, path: Path) -> None:
    fmt = format_for_path(path)
    if fmt is None:
        raise ValueError(f"Unsupported image extension: {path.suffix}")
    raster = flatten(image) if fmt in {"JPEG", "BMP"} else to_pil(image)
    buffer = BytesIO()
    raster.save(buffer, format=fmt, quality=95, lossless=True)
    atomic_write(path, buffer.getvalue())


def compressed_within_limit(
    image: QImage, max_bytes: int, fmt: str, *, allow_lossy_png: bool = False
) -> bytes | None:
    """Encode within a byte limit; PNG palette reduction requires explicit consent."""
    if max_bytes <= 0:
        raise ValueError("The size limit must be positive.")
    raster = flatten(image) if fmt in {"JPEG", "BMP"} else to_pil(image)
    attempts: list[dict[str, object]]
    if fmt == "PNG":
        attempts = [{"compress_level": 1}]
    elif fmt == "JPEG":
        attempts = [{"quality": q, "optimize": True} for q in (95, 85, 75, 60, 45, 30, 15, 5, 1)]
    elif fmt == "WEBP":
        attempts = [
            {"quality": q, "method": 6, "alpha_quality": 100}
            for q in (95, 85, 75, 60, 45, 30, 15, 5, 1)
        ]
    elif fmt == "TIFF":
        attempts = [
            {"compression": codec} for codec in ("tiff_adobe_deflate", "tiff_lzw", "packbits", None)
        ]
    elif fmt == "BMP":
        attempts = [{}]
    else:
        raise ValueError(f"Unsupported compression format: {fmt}")

    for options in attempts:
        with BytesIO() as buffer:
            try:
                raster.save(buffer, format=fmt, **options)
            except OSError:
                continue
            if buffer.tell() <= max_bytes:
                return buffer.getvalue()
    if fmt == "PNG" and allow_lossy_png:
        for colors in (256, 128, 64, 32, 16):
            indexed = raster.quantize(colors=colors, method=Image.Quantize.FASTOCTREE)
            with BytesIO() as buffer:
                indexed.save(buffer, format="PNG", compress_level=1)
                if buffer.tell() <= max_bytes:
                    return buffer.getvalue()
    return None


def effect(image: QImage, kind: str, amount: int, color: QColor) -> QImage:
    """Operate only on the supplied crop. Redaction ignores color alpha."""
    if kind == "redact":
        return blank(image.width(), image.height(), QColor.fromRgb(color.rgb()))
    source = to_pil(image)
    if kind == "blur":
        return from_pil(source.filter(ImageFilter.GaussianBlur(max(1, amount))))
    if kind == "pixelate":
        block = max(2, amount)
        # Reduce averages partial edge blocks without stretching the interior grid.
        small = source.reduce(block)
        expanded = small.resize(
            (small.width * block, small.height * block), Image.Resampling.NEAREST
        )
        return from_pil(expanded.crop((0, 0, *source.size)))
    raise ValueError(f"Unknown effect: {kind}")
