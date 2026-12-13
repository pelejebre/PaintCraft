"""Editable raster, privacy geometry and bounded reversible edits."""

from dataclasses import dataclass
from pathlib import Path

from PIL import Image
from PySide6.QtCore import QRect
from PySide6.QtGui import QImage, QPainter

from .imaging import RGBA, check_size, effect, from_pil, to_pil

_TRANSPOSE = {
    "right": Image.Transpose.ROTATE_270,
    "left": Image.Transpose.ROTATE_90,
    "horizontal": Image.Transpose.FLIP_LEFT_RIGHT,
    "vertical": Image.Transpose.FLIP_TOP_BOTTOM,
}


@dataclass(frozen=True)
class _State:
    weak: tuple[QRect, ...] = ()
    redactions: tuple[tuple[QRect, int], ...] = ()


@dataclass
class _Edit:
    rect: QRect | None
    before: QImage
    after: QImage
    previous: _State
    current: _State

    @property
    def cost(self) -> int:
        return self.before.sizeInBytes() + self.after.sizeInBytes()


def _subtract(area: QRect, cover: QRect) -> tuple[QRect, ...]:
    """Partition area around the intersection, without overlapping strips."""
    hit = area.intersected(cover)
    if hit.isEmpty():
        return (area,)
    strips = (
        QRect(area.x(), area.y(), area.width(), hit.y() - area.y()),
        QRect(area.x(), hit.bottom() + 1, area.width(), area.bottom() - hit.bottom()),
        QRect(area.x(), hit.y(), hit.x() - area.x(), hit.height()),
        QRect(hit.right() + 1, hit.y(), area.right() - hit.right(), hit.height()),
    )
    return tuple(r for r in strips if not r.isEmpty())


def _cover(state: _State, rect: QRect, rgb: int) -> _State:
    return _State(
        tuple(piece for r in state.weak for piece in _subtract(r, rect)),
        tuple((piece, c) for r, c in state.redactions for piece in _subtract(r, rect))
        + ((rect, rgb),),
    )


def _raster(image: QImage) -> QImage:
    check_size(image.width(), image.height())
    result = image.convertToFormat(RGBA)
    result.setDevicePixelRatio(1)
    return result


class Document:
    """Treat image as read-only; commit exact replacement pixels via apply().

    Selection uses image pixels, empty for none. Geometry changes and history
    navigation clear it. A new document starts clean; dirty compares revision
    identity, even after undo followed by a branch. Marking saved updates the
    working path without forgetting the original source for secure export.

    Privacy labels are case-insensitive. Blur/pixelate mark weak areas; redact
    commits a solid opaque fill using the patch's first color. Ordinary edits
    never cancel protection. Only undo, clipping or stronger coverage removes
    a weak area. Use transform() for moving content, not arbitrary replacement.
    """

    MAX_EDITS = 100
    MAX_BYTES = 256 * 1024 * 1024

    def __init__(self, image: QImage, path: Path | None = None):
        self.image = _raster(image)
        self.path = path
        self.source = path.resolve() if path else None
        self.selection = QRect()
        self._state = _State()
        self._saved: _State | None = self._state
        self._past: list[_Edit] = []
        self._future: list[_Edit] = []

    @property
    def dirty(self) -> bool:
        return self._state is not self._saved

    @dirty.setter
    def dirty(self, value: bool) -> None:
        """True discards the save point (e.g. pasted image); False sets it here."""
        self._saved = None if value else self._state

    @property
    def can_undo(self) -> bool:
        return bool(self._past)

    @property
    def can_redo(self) -> bool:
        return bool(self._future)

    @property
    def weak(self) -> tuple[QRect, ...]:
        return tuple(QRect(r) for r in self._state.weak)

    @property
    def redactions(self) -> tuple[tuple[QRect, int], ...]:
        return tuple((QRect(r), c) for r, c in self._state.redactions)

    def mark_saved(self, path: Path) -> None:
        self.path = path
        self._saved = self._state

    def _install(self, rect: QRect | None, pixels: QImage, state: _State) -> None:
        if rect is None:
            self.image = QImage(pixels)
            self.selection = QRect()
        else:
            with QPainter(self.image) as painter:
                painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
                painter.drawImage(rect.topLeft(), pixels)
        self._state = state

    def _commit(self, rect: QRect | None, pixels: QImage, state: _State) -> None:
        before = self.image.copy(rect) if rect is not None else QImage(self.image)
        previous = self._state
        self._install(rect, pixels, state)
        self._future.clear()
        self._past.append(_Edit(rect, before, pixels, previous, state))
        cost = sum(edit.cost for edit in self._past)
        while len(self._past) > self.MAX_EDITS or cost > self.MAX_BYTES:
            cost -= self._past.pop(0).cost

    def apply(self, rect: QRect, patch: QImage, label: str) -> None:
        """Replace an in-bounds region; history stores only its before/after pixels."""
        rect = QRect(rect)
        if rect.isEmpty() or not self.image.rect().contains(rect) or rect.size() != patch.size():
            raise ValueError("Patch must exactly match a nonempty region inside the image.")
        pixels = _raster(patch)
        state = _State(self._state.weak, self._state.redactions)
        kind = label.casefold()
        if kind == "redact":
            color = pixels.pixelColor(0, 0)
            pixels = effect(pixels, kind, 0, color)
            state = _cover(state, rect, color.rgb())
        elif kind in {"blur", "pixelate"}:
            state = _State(state.weak + (rect,), state.redactions)
        self._commit(rect, pixels, state)

    def undo(self) -> None:
        if self._past:
            edit = self._past.pop()
            self._install(edit.rect, edit.before, edit.previous)
            self._future.append(edit)
            self.selection = QRect()

    def redo(self) -> None:
        if self._future:
            edit = self._future.pop()
            self._install(edit.rect, edit.after, edit.current)
            self._past.append(edit)
            self.selection = QRect()

    def replace(self, image: QImage, label: str) -> None:
        """Replace the full raster, assuming proportional mapping if size changes."""
        pixels = _raster(image)
        self._replace(pixels, "resize")

    def transform(self, kind: str, width: int = 0, height: int = 0) -> None:
        """Crop to selection, resize, turn right/left or flip horizontal/vertical."""
        if kind == "crop":
            crop = self.selection.intersected(self.image.rect())
            if crop.isEmpty():
                raise ValueError("Select an area before cropping.")
            pixels = self.image.copy(crop)
        elif kind == "resize":
            check_size(width, height)
            # Interpolation can spread protected pixels outside their mapped edges.
            protected = self._state.weak or self._state.redactions
            mode = Image.Resampling.NEAREST if protected else Image.Resampling.LANCZOS
            pixels = from_pil(to_pil(self.image).resize((width, height), mode))
        elif kind in _TRANSPOSE:
            pixels = from_pil(to_pil(self.image).transpose(_TRANSPOSE[kind]))
        else:
            raise ValueError(f"Unknown transform: {kind}")
        self._replace(pixels, kind)

    def _replace(self, pixels: QImage, kind: str) -> None:
        w, h = self.image.width(), self.image.height()
        nw, nh = pixels.width(), pixels.height()
        crop = self.selection.intersected(self.image.rect())

        def mapped(r: QRect) -> QRect:
            x, y, a, b = r.x(), r.y(), r.width(), r.height()
            if kind == "crop":
                return r.intersected(crop).translated(-crop.x(), -crop.y())
            if kind == "right":
                return QRect(h - y - b, x, b, a)
            if kind == "left":
                return QRect(y, w - x - a, b, a)
            if kind == "horizontal":
                return QRect(w - x - a, y, a, b)
            if kind == "vertical":
                return QRect(x, h - y - b, a, b)
            # Round both half-open edges outwards, including single-pixel marks.
            left, top = x * nw // w, y * nh // h
            right = ((x + a) * nw + w - 1) // w
            bottom = ((y + b) * nh + h - 1) // h
            return QRect(left, top, right - left, bottom - top)

        state = _State(tuple(m for r in self._state.weak if not (m := mapped(r)).isEmpty()))
        for r, color in self._state.redactions:
            target = mapped(r)
            if not target.isEmpty():
                state = _cover(state, target, color)
        self._commit(None, pixels, state)
