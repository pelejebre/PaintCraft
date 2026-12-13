import errno
from pathlib import Path

from PySide6.QtCore import QMimeData, QPoint, QRect
from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtWidgets import QApplication, QFileDialog, QInputDialog, QMessageBox

from . import dialogs, imaging, secure
from .document import Document
from .i18n import tr


def image_filter():
    return tr("Images", "Imágenes") + " (*.png *.jpg *.jpeg *.bmp *.webp *.tif *.tiff)"


def destination(parent, title, safe=False):
    filters = (
        "PNG (*.png)"
        if safe
        else "PNG (*.png);;JPEG (*.jpg *.jpeg);;WebP (*.webp);;BMP (*.bmp);;TIFF (*.tiff *.tif)"
    )
    name, selected = QFileDialog.getSaveFileName(parent, title, "", filters)
    if not name:
        return None
    path = Path(name)
    if not imaging.can_save(path) or (safe and path.suffix.lower() != ".png"):
        suffix = {"JPEG": ".jpg", "WebP": ".webp", "BMP": ".bmp", "TIFF": ".tiff"}.get(
            selected.partition(" ")[0], ".png"
        )
        path = Path(name + (".png" if safe else suffix))
        if (
            path.exists()
            and QMessageBox.question(
                parent, title, tr("Replace existing file?", "¿Reemplazar el archivo existente?")
            )
            != QMessageBox.StandardButton.Yes
        ):
            return None
    return path


def save_error(exc):
    if isinstance(exc, OSError):
        if exc.errno in (errno.ENOSPC, errno.EDQUOT):
            return tr(
                "Not enough disk space. Free space or save elsewhere.",
                "No hay espacio suficiente. Libere espacio o guarde en otra ubicación.",
            )
        if isinstance(exc, PermissionError) or exc.errno == errno.EROFS:
            return tr(
                "Cannot write here. Save in a writable folder.",
                "No se puede escribir aquí. Guarde en una carpeta con permisos de escritura.",
            )
        if isinstance(exc, FileNotFoundError):
            return tr(
                "The destination folder no longer exists. Choose another folder.",
                "La carpeta de destino ya no existe. Elija otra carpeta.",
            )
    if isinstance(exc, MemoryError):
        return tr(
            "Not enough memory to save the image.",
            "No hay memoria suficiente para guardar la imagen.",
        )
    return tr(
        "Could not save the image. Try Save As with a different name or format.",
        "No se pudo guardar la imagen. Use Guardar como con otro nombre o formato.",
    )


def save(parent, doc, mode="save"):
    path = doc.path if mode == "save" else None
    if not path or not imaging.can_save(path):
        path = destination(
            parent,
            tr("Export copy", "Exportar copia")
            if mode in ("export", "selection")
            else tr("Save as", "Guardar como"),
        )
    if not path:
        return False
    if mode in ("export", "selection") and doc.path and path.resolve() == doc.path.resolve():
        raise ValueError("Choose a separate output")
    image = doc.image.copy(doc.selection) if mode == "selection" else doc.image
    try:
        imaging.save(image, path)
    except (OSError, ValueError, MemoryError, RuntimeError, OverflowError) as exc:
        QMessageBox.warning(parent, tr("Save failed", "Error al guardar"), save_error(exc))
        return False
    if mode not in ("export", "selection"):
        doc.mark_saved(path)
    return True


def share(parent, doc, clipboard=False):
    image = dialogs.preview(parent, doc, clipboard)
    if image is None:
        return
    if clipboard:
        data = QMimeData()
        data.setData("image/png", secure.encode(image))
        QApplication.clipboard().setMimeData(data)
    else:
        path = destination(parent, tr("Export safe copy", "Exportar copia segura"), True)
        if path:
            secure.write(doc, image, path)


def clear_selection(doc):
    rect = doc.selection
    if not rect.isEmpty():
        doc.apply(rect, imaging.blank(rect.width(), rect.height(), QColor("transparent")), "delete")


def copy(doc, cut=False):
    image = doc.image if doc.selection.isEmpty() else doc.image.copy(doc.selection)
    QApplication.clipboard().setImage(image)
    if cut:
        clear_selection(doc)


def paste(parent, doc, new=False):
    clip = QApplication.clipboard()
    image = clip.image()
    if image.isNull() and clip.mimeData() and clip.mimeData().hasFormat("image/png"):
        png = clip.mimeData().data("image/png")
        if png.startsWith(b"\x89PNG\r\n\x1a\n"):
            image = QImage.fromData(png)
    if (
        image.isNull()
        or image.width() * image.height() > 36_000_000
        or max(image.width(), image.height()) > 16384
    ):
        raise ValueError("Invalid clipboard image")
    image = image.convertToFormat(QImage.Format.Format_RGBA8888)
    image.setDevicePixelRatio(1)
    start = QPoint() if doc.selection.isEmpty() else doc.selection.topLeft()
    if not new and not doc.image.rect().contains(QRect(start, image.size())):
        choices = [
            tr("New document", "Nuevo documento"),
            tr("Clip to canvas", "Recortar al lienzo"),
            tr("Fit inside canvas", "Ajustar al lienzo"),
        ]
        choice, ok = QInputDialog.getItem(
            parent,
            "PaintCraft",
            tr("Image exceeds canvas", "La imagen supera el lienzo"),
            choices,
            0,
            False,
        )
        if not ok:
            return
        new = choice == choices[0]
        if choice == choices[2]:
            from PySide6.QtCore import Qt

            start = QPoint()
            image = image.scaled(
                doc.image.size(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
    if new:
        pasted = Document(image)
        pasted.dirty = True
        parent.add(pasted)
        return
    rect = QRect(start, image.size()).intersected(doc.image.rect())
    patch = doc.image.copy(rect)
    with QPainter(patch) as painter:
        painter.drawImage(0, 0, image)
    doc.apply(rect, patch, "paste")
    doc.selection = rect
