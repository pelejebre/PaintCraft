from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QCheckBox,
    QColorDialog,
    QFontComboBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from .drawing import Options
from .i18n import tr

PRIVACY = ("pixelate", "blur", "redact")
SHAPES = ("rect", "ellipse", "arrow")


class Inspector(QWidget):
    changed = Signal()
    typing_requested = Signal()
    apply_region = Signal()

    def __init__(self):
        super().__init__()
        self.options: dict[str, Options] = {}
        self.primary = QColor("#192b44")
        self.secondary = QColor("#ffb356")
        self.tool = ""
        self.layout_box = QVBoxLayout(self)
        self.layout_box.setContentsMargins(14, 14, 14, 14)
        self.body = QWidget()
        self.layout_box.addWidget(self.body)
        self.layout_box.addStretch()

    def activate(self, tool: str, title: str) -> Options:
        self.tool = tool
        if tool not in self.options:
            opt = Options()
            opt.width = {"pencil": 1, "brush": 12, "eraser": 24, "highlight": 22}.get(tool, 4)
            opt.amount = {"blur": 8, "pixelate": 16, "redact": 2}.get(tool, 0)
            opt.color = QColor(
                {"highlight": "#ffdb32", "redact": "#000000"}.get(tool, self.primary.name())
            )
            opt.fill = QColor(self.secondary)
            opt.outline = True
            opt.filled = False
            opt.font.setPointSize(20)
            self.options[tool] = opt
        opt = self.options[tool]
        if tool not in ("redact", "highlight"):
            opt.color = self.primary
        opt.fill = self.secondary
        self.body.hide()
        self.body.deleteLater()
        self.body = QWidget()
        self.layout_box.insertWidget(0, self.body)
        box = QVBoxLayout(self.body)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(12)
        heading = QLabel(title)
        heading.setStyleSheet("font-weight: 700; font-size: 15pt")
        box.addWidget(heading)
        if tool in ("pencil", "brush", "eraser", "line", "highlight", *SHAPES):
            self.number(box, tr("Width", "Grosor"), "width", 1, 256)
        if tool in PRIVACY:
            label = {
                "pixelate": tr("Block", "Bloque"),
                "blur": tr("Radius", "Radio"),
                "redact": tr("Safety margin", "Margen de seguridad"),
            }[tool]
            self.number(box, label, "amount", {"pixelate": 2, "blur": 1, "redact": 0}[tool], 128)
        if tool in SHAPES:
            outline = QCheckBox(tr("Outline", "Contorno"))
            fill = QCheckBox(tr("Fill", "Relleno"))
            outline.setChecked(opt.outline)
            fill.setChecked(opt.filled)

            def toggle(changed):
                if not outline.isChecked() and not fill.isChecked():
                    (fill if changed is outline else outline).setChecked(True)
                opt.filled, opt.outline = fill.isChecked(), outline.isChecked()
                self.changed.emit()

            for check in (outline, fill):
                check.toggled.connect(lambda _, control=check: toggle(control))
                box.addWidget(check)
        if tool == "text":
            family = QFontComboBox()
            family.setCurrentFont(opt.font)
            family.setMinimumWidth(80)
            family.setSizeAdjustPolicy(
                QFontComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
            )
            family.setAccessibleName(tr("Font", "Tipografía"))
            box.addWidget(QLabel(family.accessibleName()))
            box.addWidget(family)
            size = QSpinBox()
            size.setRange(1, 512)
            size.setValue(opt.font.pointSize())
            size.setSuffix(" pt")
            size.setAccessibleName(tr("Font size", "Tamaño de letra"))
            form = QFormLayout()
            form.addRow(tr("Size", "Tamaño"), size)
            box.addLayout(form)
            styles = QHBoxLayout()
            bold = QPushButton(tr("B", "N"))
            italic = QPushButton(tr("I", "C"))
            underline = QPushButton(tr("U", "S"))

            def format_text():
                opt.font.setFamily(family.currentFont().family())
                opt.font.setPointSize(size.value())
                opt.font.setBold(bold.isChecked())
                opt.font.setItalic(italic.isChecked())
                opt.font.setUnderline(underline.isChecked())
                self.changed.emit()

            for button, label, checked, style in (
                (bold, tr("Bold", "Negrita"), opt.font.bold(), "font-weight:bold"),
                (italic, tr("Italic", "Cursiva"), opt.font.italic(), "font-style:italic"),
                (
                    underline,
                    tr("Underline", "Subrayado"),
                    opt.font.underline(),
                    "text-decoration:underline",
                ),
            ):
                button.setCheckable(True)
                button.setChecked(checked)
                button.setToolTip(label)
                button.setAccessibleName(label)
                button.setStyleSheet(style)
                button.toggled.connect(format_text)
                button.clicked.connect(self.typing_requested.emit)
                styles.addWidget(button)
            family.currentFontChanged.connect(format_text)
            family.activated.connect(lambda _: self.typing_requested.emit())
            size.lineEdit().returnPressed.connect(self.typing_requested.emit)
            size.valueChanged.connect(format_text)
            box.addLayout(styles)
        if tool not in ("select", "hand", "zoom", "crop", "pixelate", "blur", "eraser"):
            form = QFormLayout()
            self.ink = QPushButton()
            self.paint = QPushButton()
            self.ink.clicked.connect(lambda: self.choose(False))
            self.paint.clicked.connect(lambda: self.choose(True))
            form.addRow(tr("Color", "Color"), self.ink)
            if tool in SHAPES:
                form.addRow(tr("Fill", "Relleno"), self.paint)
            box.addLayout(form)
            self.swatches()
        if tool in PRIVACY:
            self.use = QPushButton(tr("Use selection", "Usar selección"))
            self.use.clicked.connect(self.apply_region.emit)
            box.addWidget(self.use)
        notes = {
            "text": tr(
                "Click or drag to create a box. Drag its border to move it. Enter adds a line; Ctrl+Enter applies.",
                "Pulse o arrastre para crear una caja. Arrastre el borde para moverla. Enter añade una línea; Ctrl+Enter aplica.",
            ),
            "select": tr(
                "Drag to select. Use Ctrl+C to copy or the Image menu to crop.",
                "Arrastre para seleccionar. Use Ctrl+C para copiar o el menú Imagen para recortar.",
            ),
            "hand": tr("Drag to pan.", "Arrastre para desplazar."),
            "zoom": tr("Ctrl + wheel to zoom.", "Ctrl + rueda para cambiar el zoom."),
            "redact": tr(
                "Opaque replacement. Check coverage before sharing.",
                "Sustitución opaca. Revise la cobertura antes de compartir.",
            ),
            "picker": tr("Click to sample a color.", "Pulse para tomar un color."),
        }
        if tool in ("pixelate", "blur"):
            notes[tool] = tr(
                "Not secure for secrets. Use solid redaction instead.",
                "No protege datos secretos. Utilice la censura sólida.",
            )
        if tool in notes:
            note = QLabel(notes[tool])
            note.setWordWrap(True)
            box.addWidget(note)
        return opt

    def number(self, box, title, field, low, high):
        opt = self.options[self.tool]
        box.addWidget(QLabel(title))
        row = QHBoxLayout()
        slider = QSlider(Qt.Orientation.Horizontal)
        spin = QSpinBox()
        spin.setSuffix(" px")
        for control in (slider, spin):
            control.setAccessibleName(title)
            control.setRange(low, high)
            control.setValue(getattr(opt, field))
            row.addWidget(control)

        def update(value):
            setattr(opt, field, value)
            slider.setValue(value)
            self.changed.emit()

        slider.valueChanged.connect(spin.setValue)
        spin.valueChanged.connect(update)
        box.addLayout(row)

    def swatches(self):
        opt = self.options[self.tool]
        for button, color in ((self.ink, opt.color), (self.paint, opt.fill)):
            button.setText(color.name(QColor.NameFormat.HexArgb))
            fg = "#111" if color.lightness() > 135 else "white"
            button.setStyleSheet(
                f"background:{color.name()};color:{fg};padding:6px;border-radius:4px"
            )

    def choose(self, secondary):
        opt = self.options[self.tool]
        flags = (
            QColorDialog.ColorDialogOption.ShowAlphaChannel
            if self.tool != "redact"
            else QColorDialog.ColorDialogOption(0)
        )
        color = QColorDialog.getColor(opt.fill if secondary else opt.color, self, "", flags)
        if color.isValid():
            self.set_color(color, secondary)

    def set_color(self, color, secondary=False):
        opt = self.options[self.tool]
        if secondary:
            self.secondary = opt.fill = color
        else:
            opt.color = color
            if self.tool not in ("highlight", "redact"):
                self.primary = color
        if self.tool not in ("select", "hand", "zoom", "crop", "pixelate", "blur", "eraser"):
            self.swatches()
        self.changed.emit()
        if self.tool == "text":
            self.typing_requested.emit()
