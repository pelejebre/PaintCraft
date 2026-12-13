"""Image-space drawing operations. Each edit produces a replacement patch."""

from dataclasses import dataclass, field
from math import atan2, cos, hypot, pi, sin

from PySide6.QtCore import QPoint, QPointF, QRect, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QImage, QPainter, QPen, QPolygonF


@dataclass
class Options:
    color: QColor = field(default_factory=lambda: QColor("black"))
    fill: QColor = field(default_factory=lambda: QColor("white"))
    filled: bool = False
    outline: bool = True
    width: int = 3
    amount: int = 12
    font: QFont = field(default_factory=lambda: QFont("Sans Serif", 18))


def pixel_box(a: QPoint, b: QPoint) -> QRect:
    """Include both endpoints even for reverse drags (QRect.normalized drops them)."""
    return QRect(
        min(a.x(), b.x()), min(a.y(), b.y()), abs(a.x() - b.x()) + 1, abs(a.y() - b.y()) + 1
    )


def constrained(start: QPoint, end: QPoint, line: bool) -> QPoint:
    dx, dy = end.toTuple()
    dx -= start.x()
    dy -= start.y()
    if line:
        angle = round(atan2(dy, dx) / (pi / 4)) * pi / 4
        length = hypot(dx, dy)
        return start + QPoint(round(length * cos(angle)), round(length * sin(angle)))
    size = max(abs(dx), abs(dy))
    return start + QPoint(-size if dx < 0 else size, -size if dy < 0 else size)


def bucket(image: QImage, point: QPoint, color: QColor) -> tuple[QRect, QImage]:
    """Four-connected scanline fill, using the replacement pixels as visited flags."""
    patch = image.copy()
    if patch.isNull():
        raise MemoryError
    pixels = memoryview(patch.bits()).cast("I")
    stride = patch.bytesPerLine() // 4
    width, height = image.width(), image.height()
    x, y = point.toTuple()
    index = y * stride + x
    old = pixels[index]
    patch.setPixelColor(point, color)
    new = pixels[index]
    if old == new:
        return QRect(), QImage()
    pixels[index] = old
    stack = [(x, y)]
    bounds = QRect(point, point)
    while stack:
        x, y = stack.pop()
        row = y * stride
        if pixels[row + x] != old:
            continue
        left = right = x
        while left and pixels[row + left - 1] == old:
            left -= 1
        while right + 1 < width and pixels[row + right + 1] == old:
            right += 1
        bounds |= QRect(left, y, right - left + 1, 1)
        above = below = False
        for col in range(left, right + 1):
            i = row + col
            pixels[i] = new
            up = y > 0 and pixels[i - stride] == old
            down = y + 1 < height and pixels[i + stride] == old
            if up and not above:
                stack.append((col, y - 1))
            if down and not below:
                stack.append((col, y + 1))
            above, below = up, down
    return bounds, patch if bounds == image.rect() else patch.copy(bounds)


def stroke(painter: QPainter, tool: str, opt: Options, a: QPoint, b: QPoint):
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, tool != "pencil")
    if tool == "eraser":
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Clear)
    pen = QPen(opt.color, max(1, opt.width))
    pen.setCapStyle(Qt.PenCapStyle.SquareCap if tool == "pencil" else Qt.PenCapStyle.RoundCap)
    painter.setPen(pen)
    if a == b:
        painter.drawPoint(a)
    else:
        painter.drawLine(a, b)


def render(
    image: QImage, tool: str, opt: Options, a: QPoint, b: QPoint, text: str = ""
) -> tuple[QRect, QImage]:
    width = max(1, opt.width)
    box = pixel_box(a, b)
    margin = width + 2
    if tool == "arrow":
        margin = max(12, width * 5)
    elif tool == "marker":
        radius = max(12, width * 3, 5 + len(text) * 5)
        box = QRect(a, a).adjusted(-radius, -radius, radius, radius)
    rect = box.adjusted(-margin, -margin, margin, margin) & image.rect()
    if rect.isEmpty():
        return QRect(), QImage()
    patch = image.copy(rect)
    if patch.isNull():
        raise MemoryError
    with QPainter(patch) as painter:
        painter.translate(-rect.topLeft())
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        pen = QPen(
            opt.color,
            width,
            Qt.PenStyle.SolidLine,
            Qt.PenCapStyle.RoundCap,
            Qt.PenJoinStyle.RoundJoin,
        )
        painter.setPen(pen)
        if tool in ("line", "highlight"):
            if tool == "highlight":
                tint = QColor(opt.color)
                tint.setAlpha(round(tint.alpha() * 0.35))
                pen.setColor(tint)
                pen.setCapStyle(Qt.PenCapStyle.SquareCap)
                painter.setPen(pen)
            painter.drawLine(a, b)
        elif tool in ("rect", "ellipse", "arrow"):
            if opt.filled:
                painter.setBrush(opt.fill)
            if not opt.outline:
                painter.setPen(Qt.PenStyle.NoPen)
            if tool == "rect":
                painter.drawRect(QRectF(box))
            elif tool == "ellipse":
                painter.drawEllipse(QRectF(box))
            else:
                dx, dy = b.x() - a.x(), b.y() - a.y()
                length = hypot(dx, dy)
                head = min(max(10, width * 4), length * 0.6)
                neck = length - head
                painter.translate(a)
                painter.rotate(atan2(dy, dx) * 180 / pi)
                points = [
                    (0, -width),
                    (neck, -width),
                    (neck, -head * 0.6),
                    (length, 0),
                    (neck, head * 0.6),
                    (neck, width),
                    (0, width),
                ]
                painter.drawPolygon(QPolygonF([QPointF(x, y) for x, y in points]))
        elif tool == "marker":
            painter.setBrush(opt.color)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(box)
            font = QFont(opt.font)
            font.setBold(True)
            font.setPixelSize(round(radius * min(1.2, 2 / len(text))))
            painter.setFont(font)
            painter.setPen(QColor("white" if opt.color.lightness() < 140 else "black"))
            painter.drawText(box, Qt.AlignmentFlag.AlignCenter, text)
        else:
            raise ValueError(tool)
    return rect, patch
