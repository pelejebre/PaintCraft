"""Editable overlay whose document layout stays in image pixels at every zoom."""

from PySide6.QtCore import QEvent, QPointF, QRect, QRectF, Qt, Signal
from PySide6.QtGui import QFont, QImage, QKeySequence, QPainter, QTextCursor, QTransform
from PySide6.QtWidgets import QApplication, QFrame, QGraphicsScene, QGraphicsTextItem, QGraphicsView

from .drawing import Options
from .i18n import tr


class TextBox(QGraphicsView):
    accepted = Signal()
    rejected = Signal()

    def __init__(self, parent):
        super().__init__(parent)
        self.setScene(QGraphicsScene(self))
        self.item = QGraphicsTextItem()
        self.item.setTabChangesFocus(True)
        self.setAcceptDrops(False)
        self.item.setTextInteractionFlags(Qt.TextInteractionFlag.TextEditorInteraction)
        self.scene().addItem(self.item)
        self.setAccessibleName(tr("Text box", "Cuadro de texto"))
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setStyleSheet("background: transparent; border: 0")
        self.viewport().setAutoFillBackground(False)
        self.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.hide()

    def sync(self, rect: QRect, origin: QPointF, zoom: float, options: Options):
        font = QFont(options.font)
        if font.pointSizeF() > 0:
            font.setPixelSize(max(1, round(font.pointSizeF() * 96 / 72)))
        self.item.setFont(font)
        self.item.setDefaultTextColor(options.color)
        self.item.setTextWidth(rect.width())
        self.setSceneRect(0, 0, rect.width(), rect.height())
        self.setTransform(QTransform.fromScale(zoom, zoom))
        corner = origin + QPointF(rect.topLeft()) * zoom
        self.setGeometry(
            QRectF(corner.x(), corner.y(), rect.width() * zoom, rect.height() * zoom).toRect()
        )

    def begin(self):
        self.show()
        self.setFocus()
        self.item.setFocus()

    def mousePressEvent(self, event):
        if self.itemAt(event.position().toPoint()) is None:
            self.begin()
            cursor = self.item.textCursor()
            cursor.movePosition(QTextCursor.MoveOperation.End)
            self.item.setTextCursor(cursor)
            return
        super().mousePressEvent(event)

    def raster(self, image: QImage, rect: QRect) -> QImage:
        # A fresh item avoids painting the editing cursor, selection or focus frame.
        clean = QGraphicsTextItem()
        clean.setFont(self.item.font())
        clean.setDefaultTextColor(self.item.defaultTextColor())
        clean.setTextWidth(rect.width())
        clean.setPlainText(self.item.toPlainText())
        scene = QGraphicsScene()
        scene.addItem(clean)
        patch = image.copy(rect)
        if patch.isNull():
            raise MemoryError
        bounds = QRectF(patch.rect())
        with QPainter(patch) as painter:
            scene.render(painter, bounds, bounds)
        return patch

    def event(self, event):
        if event.type() == QEvent.Type.ShortcutOverride:
            event.accept()
            return True
        return super().event(event)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.rejected.emit()
        elif event.matches(QKeySequence.StandardKey.Paste):
            cursor = self.item.textCursor()
            cursor.insertText(QApplication.clipboard().text())
            self.item.setTextCursor(cursor)
        elif (
            event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter)
            and event.modifiers() & Qt.KeyboardModifier.ControlModifier
        ):
            self.accepted.emit()
        else:
            super().keyPressEvent(event)
