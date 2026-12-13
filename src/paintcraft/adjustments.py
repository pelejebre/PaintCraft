"""Recompute the selected patch from its original pixels, never the last preview."""

from PIL import Image, ImageEnhance, ImageOps
from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QLabel,
    QPushButton,
    QSlider,
    QVBoxLayout,
)

from .dialogs import buttons
from .i18n import tr
from .imaging import from_pil, to_pil

ENHANCERS = {
    "brightness": ImageEnhance.Brightness,
    "contrast": ImageEnhance.Contrast,
    "saturation": ImageEnhance.Color,
    "sharpness": ImageEnhance.Sharpness,
}


def adjust(source: Image.Image, kind: str, amount: int) -> Image.Image:
    rgb = source.convert("RGB")
    if kind in ENHANCERS:
        result = ENHANCERS[kind](rgb).enhance(amount / 100)
    elif kind == "threshold":
        result = (
            ImageOps.grayscale(rgb)
            .point(lambda value: 255 if value >= amount else 0)
            .convert("RGB")
        )
    elif kind in ("invert", "grayscale"):
        changed = (
            ImageOps.invert(rgb) if kind == "invert" else ImageOps.grayscale(rgb).convert("RGB")
        )
        result = Image.blend(rgb, changed, amount / 100)
    else:
        raise ValueError(kind)
    result.putalpha(source.getchannel("A"))
    return result


def show(window):
    doc = window.canvas.doc
    rect = doc.selection if not doc.selection.isEmpty() else doc.image.rect()
    original = to_pil(doc.image.copy(rect))
    sample = original.copy()
    sample.thumbnail((600, 360))
    dialog = QDialog(window)
    dialog.setWindowTitle(tr("Image adjustments", "Ajustes de imagen"))
    layout = QVBoxLayout(dialog)
    menu = QComboBox()
    for kind, en, es in [
        ("brightness", "Brightness", "Brillo"),
        ("contrast", "Contrast", "Contraste"),
        ("saturation", "Saturation", "Saturación"),
        ("sharpness", "Sharpness", "Nitidez"),
        ("invert", "Invert", "Invertir"),
        ("grayscale", "Grayscale", "Escala de grises"),
        ("threshold", "Threshold", "Umbral"),
    ]:
        menu.addItem(tr(en, es), kind)
    preview = QLabel()
    preview.setMinimumSize(420, 220)
    preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
    slider = QSlider(Qt.Orientation.Horizontal)
    label = QLabel()
    compare = QCheckBox(tr("Show original", "Mostrar original"))
    reset = QPushButton(tr("Reset", "Restablecer"))
    for widget in (menu, preview, label, slider, compare, reset):
        layout.addWidget(widget)
    buttons(dialog, layout)

    def update():
        kind = menu.currentData()
        amount = slider.value()
        label.setText(str(amount) + ("" if kind == "threshold" else "%"))
        patch = sample if compare.isChecked() else adjust(sample, kind, amount)
        preview.setPixmap(QPixmap.fromImage(from_pil(patch)))

    def defaults():
        kind = menu.currentData()
        slider.setAccessibleName(menu.currentText())
        slider.setRange(0, 200 if kind in ENHANCERS else 255 if kind == "threshold" else 100)
        slider.setValue(128 if kind == "threshold" else 100)
        compare.setChecked(False)
        update()

    defaults()
    slider.valueChanged.connect(update)
    menu.currentIndexChanged.connect(defaults)
    compare.toggled.connect(update)
    reset.clicked.connect(defaults)
    if dialog.exec():
        result = adjust(original, menu.currentData(), slider.value())
        if result != original:
            doc.apply(rect, from_pil(result), menu.currentData())
