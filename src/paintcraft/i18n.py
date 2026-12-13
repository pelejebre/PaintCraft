from PySide6.QtCore import QLocale, QSettings


def settings() -> QSettings:
    current = QSettings(
        QSettings.Format.IniFormat, QSettings.Scope.UserScope, "PaintCraft", "PaintCraft"
    )
    marker = "migration/linpaint-to-paintcraft-v1"
    if not current.value(marker, False, type=bool):
        legacy = QSettings(
            QSettings.Format.IniFormat, QSettings.Scope.UserScope, "LinPaint", "LinPaint"
        )
        for key in legacy.allKeys():
            if not current.contains(key):
                current.setValue(key, legacy.value(key))
        current.setValue(marker, True)
        current.sync()
    return current


language = settings().value("language", "auto")


def interval_minutes(config: QSettings) -> int:
    try:
        return max(1, min(60, int(str(config.value("interval", 5)))))
    except ValueError:
        return 5


def tr(english: str, spanish: str) -> str:
    if language == "es" or (language == "auto" and QLocale.system().name().startswith("es")):
        return spanish
    return english
