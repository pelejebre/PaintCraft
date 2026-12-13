"""Zoomable raster editor. Preview patches never mutate document pixels."""

from math import ceil, floor

from PySide6.QtCore import QPoint, QPointF, QRect, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QImage, QPainter, QPen, QPixmap, QRegion
from PySide6.QtWidgets import QWidget

from .document import Document
from .drawing import Options, bucket, constrained, pixel_box, render, stroke
from .imaging import effect
from .text_box import TextBox

PRIVACY = {"pixelate", "blur", "redact"}
REGIONS = PRIVACY | {"select", "crop"}
STROKES = {"pencil", "brush", "eraser"}
BUTTON = Qt.MouseButton
KEY = Qt.Key
MOD = Qt.KeyboardModifier
CURSOR = Qt.CursorShape


class Canvas(QWidget):
    changed = Signal()
    position = Signal(int, int)
    picked = Signal(QColor)
    failed = Signal()

    def __init__(self, doc: Document):
        super().__init__()
        self.doc = doc
        self.zoom = 1.0
        self.tool = "select"
        self.options = Options()
        self.pending = False
        self._pan = QPointF()
        self._panning: QPointF | None = None
        self._space = False
        self._drag = ""
        self._start = QPoint()
        self._last = QPoint()
        self._initial = QRect()
        self._previous = QRect()
        self._patch = QImage()
        self._area = QRect()
        self._source = doc.image.cacheKey()
        self._number = 1
        self._text = ""
        self.editor = TextBox(self)
        self.editor.accepted.connect(self.confirm)
        self.editor.rejected.connect(self.cancel)
        self.editor.item.document().contentsChanged.connect(self._grow_text)
        self._checker = QPixmap(16, 16)
        self._checker.fill(QColor("#ffffff"))
        with QPainter(self._checker) as p:
            for n in (0, 8):
                p.fillRect(n, n, 8, 8, QColor("#dedede"))
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._cursor()

    def _origin(self) -> QPointF:
        image = self.doc.image
        return self._pan + QPointF(
            (self.width() - image.width() * self.zoom) / 2,
            (self.height() - image.height() * self.zoom) / 2,
        )

    def _pixel(self, pos: QPointF) -> QPoint:
        pt = (pos - self._origin()) / self.zoom
        return QPoint(floor(pt.x()), floor(pt.y()))

    def _notify(self):
        self._sync_text()
        self.update()
        self.changed.emit()

    def _sync_text(self):
        if self.tool == "text" and self.pending:
            self.editor.sync(self._area, self._origin(), self.zoom, self.options)
            self._grow_text()

    def focus_editor(self):
        if self.pending and self.tool == "text":
            self.editor.begin()
        else:
            self.setFocus()

    def _grow_text(self):
        if self.tool != "text" or not self.pending or not self.editor.item.toPlainText():
            return
        height = min(
            ceil(self.editor.item.boundingRect().height()), self.doc.image.height() - self._area.y()
        )
        if height > self._area.height():
            self._area.setHeight(height)
            self._sync_text()
            self.update()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._sync_text()

    def set_tool(self, tool: str, options: Options):
        if self.tool != tool:
            if self.pending or self._drag:
                self.cancel()
            self.tool = tool
        self.options = options
        self._cursor()
        self.refresh()

    def refresh(self):
        if self._source != self.doc.image.cacheKey():
            self._reset()
        elif self.pending and self.tool != "text":
            self._preview()
        self._notify()

    def fit(self):
        self._pan = QPointF()
        self.set_zoom(
            min(
                (self.width() - 24) / self.doc.image.width(),
                (self.height() - 24) / self.doc.image.height(),
            )
        )

    def set_zoom(self, zoom: float):
        self._zoom_at(zoom, QPointF(self.width() / 2, self.height() / 2))

    def _zoom_at(self, zoom: float, anchor: QPointF):
        before = (anchor - self._origin()) / self.zoom
        self.zoom = max(0.01, min(64.0, zoom))
        self._pan += anchor - self._origin() - before * self.zoom
        self._notify()

    def wheelEvent(self, event):
        delta = event.angleDelta()
        if event.modifiers() & MOD.ControlModifier:
            self._zoom_at(self.zoom * 1.2 ** (delta.y() / 120), event.position())
        else:
            motion = event.pixelDelta()
            if motion.isNull():
                motion = delta / 2
            if event.modifiers() & MOD.ShiftModifier:
                motion = QPoint(motion.y(), motion.x())
            self._pan += QPointF(motion)
            self._sync_text()
            self.update()
        event.accept()

    def _screen_box(self) -> QRectF:
        if self.tool == "text" and self.pending:
            return QRectF(self.editor.geometry()).adjusted(-5, -5, 5, 5)
        sel = self.doc.selection
        corner = self._origin() + QPointF(sel.topLeft()) * self.zoom
        return QRectF(corner.x(), corner.y(), sel.width() * self.zoom, sel.height() * self.zoom)

    @staticmethod
    def _handles(box: QRectF):
        x, y = box.center().toTuple()
        return {
            "lt": box.topLeft(),
            "rt": box.topRight(),
            "lb": box.bottomLeft(),
            "rb": box.bottomRight(),
            "l": QPointF(box.left(), y),
            "r": QPointF(box.right(), y),
            "t": QPointF(x, box.top()),
            "b": QPointF(x, box.bottom()),
        }

    def _hit(self, pos: QPointF) -> str:
        if not (self.tool == "text" and self.pending) and (
            self.tool not in REGIONS or self.doc.selection.isEmpty()
        ):
            return ""
        box = self._screen_box()
        radius = min(5.0, box.width() / 3, box.height() / 3)
        for side, center in self._handles(box).items():
            d = center - pos
            if max(abs(d.x()), abs(d.y())) <= radius:
                return side
        return "move" if box.contains(pos) else ""

    def _cursor(self, hit=""):
        if self._panning is not None:
            shape = CURSOR.ClosedHandCursor
        elif self._space or self.tool == "hand":
            shape = CURSOR.OpenHandCursor
        elif self.tool == "text" and not hit:
            shape = CURSOR.IBeamCursor
        else:
            shape = {
                "move": CURSOR.SizeAllCursor,
                "l": CURSOR.SizeHorCursor,
                "r": CURSOR.SizeHorCursor,
                "t": CURSOR.SizeVerCursor,
                "b": CURSOR.SizeVerCursor,
                "lt": CURSOR.SizeFDiagCursor,
                "rb": CURSOR.SizeFDiagCursor,
                "rt": CURSOR.SizeBDiagCursor,
                "lb": CURSOR.SizeBDiagCursor,
            }.get(hit, CURSOR.CrossCursor)
        self.setCursor(shape)

    def paintEvent(self, event):
        with QPainter(self) as p:
            p.fillRect(self.rect(), self.palette().dark())
            origin = self._origin()
            image = self.doc.image
            target = QRectF(
                origin.x(), origin.y(), image.width() * self.zoom, image.height() * self.zoom
            )
            p.save()
            p.setClipRect(target)
            p.drawTiledPixmap(self.rect(), self._checker)
            p.translate(origin)
            p.scale(self.zoom, self.zoom)
            # Exclude original pixels under the patch, including erased pixels.
            if not self._patch.isNull():
                p.save()
                p.setClipRegion(QRegion(image.rect()) - QRegion(self._area))
                p.drawImage(0, 0, image)
                p.restore()
                p.drawImage(self._area.topLeft(), self._patch)
            else:
                p.drawImage(0, 0, image)
            p.restore()
            editing = self.tool == "text" and self.pending
            if self.doc.selection.isEmpty() and not editing:
                return
            box = self._screen_box()
            if self.tool == "crop":
                p.save()
                p.setClipRegion(QRegion(target.toRect()) - QRegion(box.toRect()))
                p.fillRect(target, QColor(0, 0, 0, 120))
                p.restore()
            p.setPen(QColor("white"))
            p.drawRect(box)
            p.setPen(QPen(QColor("#172538"), 1, Qt.PenStyle.DashLine))
            p.drawRect(box)
            if self.tool in REGIONS or editing:
                p.setPen(QColor("#174f99"))
                p.setBrush(QColor("white"))
                for center in self._handles(box).values():
                    p.drawRect(QRectF(center.x() - 3, center.y() - 3, 6, 6))

    def _reset(self):
        if self.tool == "text" and self.pending:
            self.editor.hide()
            self.editor.item.setPlainText("")
            self.setFocus()
        self.pending = False
        self._drag = ""
        self._patch = QImage()
        self._area = QRect()
        self._source = self.doc.image.cacheKey()

    def cancel(self):
        if (self.pending or self._drag) and self.tool in REGIONS:
            self.doc.selection = QRect(self._previous)
        elif not self.pending and not self._drag:
            self.doc.selection = QRect()
        self._reset()
        self._notify()

    def _error(self):
        self.cancel()
        self.failed.emit()

    def preview_selection(self):
        if self.tool not in PRIVACY | {"crop"} or self.doc.selection.isEmpty():
            return
        if not self.pending:
            self._previous = QRect(self.doc.selection)
        self.pending = True
        self._preview()
        self._notify()

    def _preview(self):
        try:
            image = self.doc.image
            if self.tool in PRIVACY:
                self._area = self.doc.selection & image.rect()
                if self._area.isEmpty():
                    self._reset()
                    return
                if self.tool == "redact":
                    m = max(0, self.options.amount)
                    self._area = self._area.adjusted(-m, -m, m, m) & image.rect()
                self._patch = effect(
                    image.copy(self._area), self.tool, self.options.amount, self.options.color
                )
            elif self.tool not in REGIONS:
                self._area, self._patch = render(
                    image, self.tool, self.options, self._start, self._last, self._text
                )
        except (MemoryError, ValueError, RuntimeError, OverflowError):
            self._error()

    def confirm(self):
        if self._source != self.doc.image.cacheKey():
            self.refresh()
            return
        try:
            if self.tool == "text" and self.pending:
                if self.editor.item.toPlainText().strip():
                    patch = self.editor.raster(self.doc.image, self._area)
                    self.doc.apply(self._area, patch, "text")
            elif self.tool == "crop" and not self.doc.selection.isEmpty():
                self.doc.transform("crop")
                self._pan = QPointF()
            elif not self._patch.isNull():
                self.doc.apply(self._area, self._patch, self.tool)
                if self.tool == "marker":
                    self._number += 1
            else:
                return
        except (MemoryError, ValueError, RuntimeError, OverflowError):
            self._error()
            return
        self._reset()
        self._notify()

    def _region(self, point: QPoint, shift: bool):
        bounds = self.doc.image.rect()
        r = QRect(self._initial)
        if self._drag == "move":
            r.translate(point - self._start)
            r.moveLeft(max(0, min(r.left(), bounds.width() - r.width())))
            r.moveTop(max(0, min(r.top(), bounds.height() - r.height())))
        elif self._drag == "new":
            if shift:
                point = constrained(self._start, point, False)
            r = pixel_box(self._start, point)
        else:
            corner = QPoint(
                r.left() if "l" in self._drag else r.right(),
                r.top() if "t" in self._drag else r.bottom(),
            )
            point = corner + (point - self._start)
            if shift and len(self._drag) == 2:
                anchor = QPoint(
                    r.right() if "l" in self._drag else r.left(),
                    r.bottom() if "t" in self._drag else r.top(),
                )
                point = constrained(anchor, point, False)
            if "l" in self._drag:
                r.setLeft(min(point.x(), r.right()))
            if "r" in self._drag:
                r.setRight(max(point.x(), r.left()))
            if "t" in self._drag:
                r.setTop(min(point.y(), r.bottom()))
            if "b" in self._drag:
                r.setBottom(max(point.y(), r.top()))
        if self.tool == "text":
            area = r & bounds
            if not area.isEmpty():
                self._area = area
                self._notify()
            return
        if self.doc.selection == r and (self.pending or self.tool == "select"):
            return
        self.doc.selection = r & bounds
        self.pending = self.tool != "select"
        self._preview()
        self._notify()

    def _extend(self, point: QPoint):
        # Grow in chunks so long strokes don't copy the image on every move.
        pad = self.options.width + 2
        segment = pixel_box(self._last, point).adjusted(-pad, -pad, pad, pad)
        bounds = self.doc.image.rect()
        segment &= bounds
        if segment.isEmpty():
            return
        if not self._area.contains(segment):
            area = (self._area | segment.adjusted(-64, -64, 64, 64)) & bounds
            patch = self.doc.image.copy(area)
            if patch.isNull():
                raise MemoryError
            if not self._patch.isNull():
                with QPainter(patch) as p:
                    p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
                    p.drawImage(self._area.topLeft() - area.topLeft(), self._patch)
            self._area, self._patch = area, patch
        with QPainter(self._patch) as p:
            p.translate(-self._area.topLeft())
            stroke(p, self.tool, self.options, self._last, point)

    def _draw(self, point: QPoint, shift: bool):
        if self.tool in REGIONS or self.tool == "text":
            if self.tool == "text" and self._drag == "new" and point == self._start:
                return
            self._region(point, shift)
            return
        if self.tool in STROKES:
            try:
                self._extend(point)
            except (MemoryError, ValueError, RuntimeError, OverflowError):
                self._error()
                return
        else:
            if shift:
                point = constrained(self._start, point, self.tool in {"line", "arrow", "highlight"})
            self._last = point
            self._preview()
        self._last = point
        self.update()

    def mousePressEvent(self, event):
        self.setFocus()
        pos = event.position()
        if event.button() == BUTTON.MiddleButton or (
            event.button() == BUTTON.LeftButton and (self._space or self.tool == "hand")
        ):
            self._panning = pos
            self._cursor()
            return
        if self.tool == "zoom":
            out = event.button() == BUTTON.RightButton or event.modifiers() & MOD.ShiftModifier
            self._zoom_at(self.zoom * (0.8 if out else 1.25), pos)
            return
        if event.button() != BUTTON.LeftButton:
            return
        point = self._pixel(pos)
        hit = self._hit(pos)
        if self.tool == "text" and self.pending and not hit:
            self.confirm()
            return
        if not hit and not self.doc.image.rect().contains(point):
            return
        if self.tool == "picker":
            self.picked.emit(self.doc.image.pixelColor(point))
            return
        if self.tool == "bucket":
            try:
                selection = self.doc.selection
                if selection.isEmpty():
                    self._area, self._patch = bucket(self.doc.image, point, self.options.color)
                elif selection.contains(point):
                    self._area, self._patch = bucket(
                        self.doc.image.copy(selection),
                        point - selection.topLeft(),
                        self.options.color,
                    )
                    self._area.translate(selection.topLeft())
                else:
                    return
            except (MemoryError, ValueError, RuntimeError, OverflowError):
                self.failed.emit()
                return
            self.confirm()
            return
        if self.tool == "text":
            self._start = self._last = point
            if not self.pending:
                self._area = QRect(point.x(), point.y(), 360, 120) & self.doc.image.rect()
            self._initial = QRect(self._area)
            self._drag = hit or "new"
            self.pending = True
            self._notify()
            self.editor.begin()
            return
        self._start = self._last = point
        if self.tool == "marker":
            self._text = str(self._number)
            self._preview()
            self.confirm()
            return
        self._initial = QRect(self.doc.selection)
        if not self.pending:
            self._previous = QRect(self._initial)
        self._drag = hit or "new"
        if not hit:
            self._draw(point, bool(event.modifiers() & MOD.ShiftModifier))

    def mouseMoveEvent(self, event):
        pos = event.position()
        if self._panning is not None:
            self._pan += pos - self._panning
            self._panning = pos
            self._sync_text()
            self.update()
        point = self._pixel(pos)
        self.position.emit(point.x(), point.y())
        if self._drag and self._panning is None:
            self._draw(point, bool(event.modifiers() & MOD.ShiftModifier))
        else:
            self._cursor(self._hit(pos))

    def mouseReleaseEvent(self, event):
        if self._panning is not None:
            self._pan += event.position() - self._panning
            self._sync_text()
            self._panning = None
            self._cursor()
            self.update()
        elif self._drag and event.button() == BUTTON.LeftButton:
            point = self._pixel(event.position())
            if point != self._last or self.tool in REGIONS:
                self._draw(point, bool(event.modifiers() & MOD.ShiftModifier))
            self._drag = ""
            if self.tool == "text":
                self.editor.begin()
            elif self.tool not in REGIONS:
                self.confirm()

    def keyPressEvent(self, event):
        if event.key() == KEY.Key_Space:
            self._space = True
            self._cursor()
        elif event.key() == KEY.Key_Escape:
            self.cancel()
        elif event.key() in (KEY.Key_Return, KEY.Key_Enter):
            self.confirm()
        else:
            super().keyPressEvent(event)

    def keyReleaseEvent(self, event):
        if event.key() == KEY.Key_Space and not event.isAutoRepeat():
            self._space = False
            self._cursor()
        else:
            super().keyReleaseEvent(event)

    def focusOutEvent(self, event):
        self._space = False
        self._panning = None
        self._cursor()
        super().focusOutEvent(event)
