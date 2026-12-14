from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
)

from . import secure
from .i18n import interval_minutes, settings, tr
from .session import RECOVERY_SUPPORTED


def buttons(dialog, layout):
    choices = QDialogButtonBox.StandardButton
    row = QDialogButtonBox(choices.Ok | choices.Cancel)
    row.accepted.connect(dialog.accept)
    row.rejected.connect(dialog.reject)
    layout.addWidget(row)


def dimensions(parent, image=None):
    dialog = QDialog(parent)
    dialog.setWindowTitle(
        tr("New image", "Nueva imagen")
        if image is None
        else tr("Resize image", "Redimensionar imagen")
    )
    form = QFormLayout(dialog)
    width, height = QSpinBox(), QSpinBox()
    for label, field in ((tr("Width", "Ancho"), width), (tr("Height", "Alto"), height)):
        field.setRange(1, 16384)
        field.setSuffix(" px")
        form.addRow(label, field)
    transparent = QCheckBox(tr("Transparent", "Transparente"))
    if image is None:
        presets = QComboBox()
        for w, h in [
            (640, 480),
            (800, 600),
            (1280, 720),
            (1920, 1080),
            (2560, 1440),
            (3840, 2160),
            (1080, 1080),
            (1080, 1920),
        ]:
            presets.addItem(f"{w} × {h}", (w, h))
        presets.addItem(tr("Custom", "Personalizado"))

        def preset(index):
            size = presets.itemData(index)
            if size:
                width.setValue(size[0])
                height.setValue(size[1])

        presets.currentIndexChanged.connect(preset)
        presets.setCurrentIndex(2)
        form.insertRow(0, tr("Preset", "Tamaño"), presets)
        form.addRow(transparent)

        def custom():
            if presets.currentData() != (width.value(), height.value()):
                presets.setCurrentIndex(presets.count() - 1)

        width.editingFinished.connect(custom)
        height.editingFinished.connect(custom)
    else:
        width.setValue(image.width())
        height.setValue(image.height())
        lock = QCheckBox(tr("Keep proportions", "Mantener proporciones"))
        lock.setChecked(True)
        form.addRow(lock)
        ratio = image.width() / image.height()

        def sync(field, value):
            if lock.isChecked():
                field.blockSignals(True)
                field.setValue(round(value))
                field.blockSignals(False)

        width.valueChanged.connect(lambda value: sync(height, value / ratio))
        height.valueChanged.connect(lambda value: sync(width, value * ratio))
    buttons(dialog, form)
    if dialog.exec():
        return width.value(), height.value(), transparent.isChecked()
    return None


def preferences(parent):
    config = settings()
    dialog = QDialog(parent)
    dialog.setWindowTitle(tr("Preferences", "Preferencias"))
    form = QFormLayout(dialog)
    language, theme = QComboBox(), QComboBox()
    system = tr("System", "Sistema")
    for combo, key, items in (
        (language, "language", [(system, "auto"), ("Español", "es"), ("English", "en")]),
        (
            theme,
            "theme",
            [(system, "auto"), (tr("Light", "Claro"), "light"), (tr("Dark", "Oscuro"), "dark")],
        ),
    ):
        for label, value in items:
            combo.addItem(label, value)
        combo.setCurrentIndex(max(0, combo.findData(config.value(key, "auto"))))
    form.addRow(tr("Language (restart)", "Idioma (reiniciar)"), language)
    form.addRow(tr("Theme", "Tema"), theme)
    private = QCheckBox(tr("Private mode", "Modo privado"))
    private.setChecked(bool(config.value("private", False, type=bool)))
    recovery = QCheckBox(tr("Save local recovery copies", "Guardar copias de recuperación locales"))
    recovery.setChecked(RECOVERY_SUPPORTED and bool(config.value("recovery", False, type=bool)))
    interval = QSpinBox()
    interval.setRange(1, 60)
    interval.setValue(interval_minutes(config))
    interval.setSuffix(" min")

    def update():
        recovery.setEnabled(RECOVERY_SUPPORTED and not private.isChecked())
        interval.setEnabled(recovery.isEnabled() and recovery.isChecked())

    private.toggled.connect(update)
    recovery.toggled.connect(update)
    update()
    form.addRow(private)
    form.addRow(recovery)
    form.addRow(tr("Interval", "Intervalo"), interval)
    form.addRow(
        QLabel(
            tr(
                "Recovery stores unencrypted images on disk.",
                "La recuperación guarda imágenes sin cifrar en el disco.",
            )
            if RECOVERY_SUPPORTED
            else tr(
                "Local recovery is not available on this platform.",
                "La recuperación local no está disponible en esta plataforma.",
            )
        )
    )
    buttons(dialog, form)
    if dialog.exec():
        config.setValue("language", language.currentData())
        config.setValue("theme", theme.currentData())
        config.setValue("private", private.isChecked())
        if RECOVERY_SUPPORTED:
            config.setValue("recovery", recovery.isChecked())
            config.setValue("interval", interval.value())
        return True
    return False


def preview(parent, doc, clipboard):
    dialog = QDialog(parent)
    dialog.setWindowTitle(tr("Review safe copy", "Revisar copia segura"))
    box = QVBoxLayout(dialog)
    harden = QCheckBox(
        tr(
            "Replace pixelated and blurred areas with solid black",
            "Sustituir zonas pixeladas y desenfocadas por negro sólido",
        )
    )
    if doc.weak:
        box.addWidget(
            QLabel(
                tr(
                    "Blur and pixelation may reveal sensitive data.",
                    "El desenfoque y el pixelado pueden revelar datos sensibles.",
                )
            )
        )
        harden.setChecked(True)
        box.addWidget(harden)
    view = QScrollArea()
    view.setAlignment(Qt.AlignmentFlag.AlignCenter)
    raster = QLabel()
    view.setWidget(raster)
    box.addWidget(view)
    actual = QCheckBox(tr("Actual size", "Tamaño real"))
    box.addWidget(actual)
    note = (
        tr(
            "Clipboard managers may keep copies.",
            "Los gestores del portapapeles pueden conservar copias.",
        )
        if clipboard
        else tr(
            "The original and backups are not deleted.",
            "El original y las copias de seguridad no se eliminan.",
        )
    )
    warning = QLabel(
        tr(
            "Check all sensitive areas. Transparency becomes white. ",
            "Revise las áreas sensibles. La transparencia se convierte en blanco. ",
        )
        + note
    )
    warning.setWordWrap(True)
    box.addWidget(warning)
    buttons(dialog, box)
    dialog.resize(740, 560)
    image = secure.render(doc, harden.isChecked())

    def display():
        pix = QPixmap.fromImage(image)
        if not actual.isChecked():
            pix = pix.scaled(
                650,
                320,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        raster.setPixmap(pix)
        raster.adjustSize()

    def refresh():
        nonlocal image
        try:
            image = secure.render(doc, harden.isChecked())
            display()
        except (MemoryError, ValueError, OSError, RuntimeError):
            dialog.reject()
            parent.error()

    harden.toggled.connect(refresh)
    actual.toggled.connect(display)
    display()
    return image if dialog.exec() else None
