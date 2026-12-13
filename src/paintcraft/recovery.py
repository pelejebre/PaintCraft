"""Opt-in Linux crash snapshots. Only snapshot() creates files."""

import fcntl
import os
import re
import stat
import zlib
from collections.abc import Iterator
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
from struct import Struct
from tempfile import mkstemp
from typing import BinaryIO
from uuid import uuid4

from PySide6.QtCore import QRect, QStandardPaths
from PySide6.QtGui import QImage

from .document import Document, _State
from .imaging import RGBA, check_size

# Magic, width, height, weak count, solid count. Rectangles precede RGBA data.
_HEADER = Struct(">4sHHHH")
_RECT = Struct(">HHHH")
_SOLID = Struct(">HHHHI")
_LIMIT = 8192
_NAME = re.compile(r"[0-9a-f]{32}\.lpr")


def _encode(doc: Document) -> bytes:
    image = doc.image
    w, h = image.width(), image.height()
    check_size(w, h)
    weak, solid = doc._state.weak, doc._state.redactions
    if len(weak) + len(solid) > _LIMIT:
        raise ValueError("Too many privacy regions for recovery.")
    data = bytearray(_HEADER.pack(b"LPR1", w, h, len(weak), len(solid)))
    for rect in weak:
        data.extend(_RECT.pack(rect.x(), rect.y(), rect.width(), rect.height()))
    for rect, color in solid:
        data.extend(_SOLID.pack(rect.x(), rect.y(), rect.width(), rect.height(), color))
    if image.bytesPerLine() != w * 4:
        image = image.copy()
    data.extend(zlib.compress(image.constBits(), 1))
    data.extend(sha256(data).digest())
    return bytes(data)


def _decode(file: BinaryIO) -> Document:
    header = file.read(_HEADER.size)
    if len(header) != _HEADER.size:
        raise ValueError("Incomplete recovery header.")
    magic, w, h, weak, solid = _HEADER.unpack(header)
    check_size(w, h)
    if magic != b"LPR1" or weak + solid > _LIMIT:
        raise ValueError("Invalid recovery header.")
    size = w * h * 4
    offset = weak * _RECT.size + solid * _SOLID.size
    length = os.fstat(file.fileno()).st_size - len(header) - 32
    if not offset < length <= offset + size + size // 100 + 64:
        raise ValueError("Invalid recovery length.")
    body = file.read(length)
    digest = sha256(header)
    digest.update(body)
    if len(body) != length or digest.digest() != file.read(32) or file.read(1):
        raise ValueError("Damaged recovery file.")

    def region(x: int, y: int, a: int, b: int) -> QRect:
        if not a or not b or x + a > w or y + b > h:
            raise ValueError("Invalid recovery region.")
        return QRect(x, y, a, b)

    split = weak * _RECT.size
    areas = tuple(region(*values) for values in _RECT.iter_unpack(body[:split]))
    covers = []
    for x, y, a, b, color in _SOLID.iter_unpack(body[split:offset]):
        if color < 0xFF000000:
            raise ValueError("Invalid recovery color.")
        covers.append((region(x, y, a, b), color))
    decoder = zlib.decompressobj()
    try:
        pixels = decoder.decompress(memoryview(body)[offset:], size + 1)
    except zlib.error as exc:
        raise ValueError("Invalid recovery raster.") from exc
    if len(pixels) != size or not decoder.eof or decoder.unused_data:
        raise ValueError("Invalid recovery raster size.")
    doc = Document(QImage(pixels, w, h, w * 4, RGBA).copy())
    doc._state = _State(areas, tuple(covers))
    doc.dirty = True
    return doc


class Recovery:
    """Keep one instance alive and forget each document on clean close."""

    def __init__(self, root: Path | None = None):
        if root is None:
            base = QStandardPaths.writableLocation(
                QStandardPaths.StandardLocation.AppLocalDataLocation
            )
            generic = QStandardPaths.writableLocation(
                QStandardPaths.StandardLocation.GenericDataLocation
            )
            if not base or not generic:
                raise OSError("No local application data directory.")
            root = Path(base) / "recovery"
            legacy = Path(generic) / "LinPaint" / "LinPaint" / "recovery"
            if not root.exists() and legacy.exists():
                try:
                    info = legacy.lstat()
                    if (
                        not stat.S_ISDIR(info.st_mode)
                        or info.st_uid != os.getuid()
                        or info.st_mode & 0o077
                    ):
                        raise PermissionError("Legacy recovery directory is not private.")
                    # Do not move snapshots still locked by a running LinPaint process.
                    old_store = Recovery(legacy)
                    snapshots = list(legacy.glob("*.lpr"))
                    if len(old_store.available()) != len(snapshots):
                        raise BlockingIOError(
                            "Legacy recovery is in use or contains invalid files."
                        )
                    Path(base).mkdir(mode=0o700, parents=True, exist_ok=True)
                    os.replace(legacy, root)
                except OSError:
                    # Preserve access if atomic migration is blocked; never delete old snapshots.
                    root = legacy
        self.root = root.absolute()
        self._active: dict[Document, tuple[Path, _State, BinaryIO]] = {}

    def _directory(self) -> bool:
        try:
            info = self.root.lstat()
        except FileNotFoundError:
            return False
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise PermissionError("Recovery requires a private directory.")
        return True

    def snapshot(self, doc: Document) -> Path:
        old = self._active.get(doc)
        if old and old[1] is doc._state:
            return old[0]
        data = _encode(doc)
        if not self._directory():
            self.root.mkdir(mode=0o700, parents=True, exist_ok=True)
            self._directory()
        path = old[0] if old else self.root / f"{uuid4().hex}.lpr"
        # Lock before publishing; the open descriptor follows the inode across rename.
        fd, temporary = mkstemp(dir=self.root)
        file = os.fdopen(fd, "wb")
        try:
            fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
            file.write(data)
            file.flush()
            os.fsync(file.fileno())
            os.replace(temporary, path)
        except BaseException:
            file.close()
            Path(temporary).unlink(missing_ok=True)
            raise
        self._active[doc] = path, doc._state, file
        if old:
            old[2].close()
        return path

    def forget(self, doc: Document) -> None:
        old = self._active.get(doc)
        if old:
            if self._directory():
                old[0].unlink(missing_ok=True)
            old[2].close()
            del self._active[doc]

    @contextmanager
    def _inactive(self, path: Path) -> Iterator[BinaryIO]:
        if path.parent != self.root or not _NAME.fullmatch(path.name) or not self._directory():
            raise ValueError("Invalid recovery path.")
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, "rb") as file:
            info = os.fstat(fd)
            if (
                not stat.S_ISREG(info.st_mode)
                or info.st_uid != os.getuid()
                or info.st_mode & 0o077
                or info.st_nlink != 1
            ):
                raise ValueError("Invalid recovery file.")
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            if not os.path.samestat(info, path.lstat()):
                raise ValueError("Recovery file changed.")
            yield file

    def available(self) -> list[Path]:
        result = []
        if self._directory():
            for path in self.root.glob("*.lpr"):
                try:
                    with self._inactive(path):
                        result.append(path)
                except (OSError, ValueError):
                    continue
        return sorted(result)

    def restore(self, path: Path) -> Document:
        with self._inactive(path) as file:
            return _decode(file)

    def discard(self, path: Path) -> None:
        with self._inactive(path):
            path.unlink()
