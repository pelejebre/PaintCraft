"""Desktop capture through the Wayland portal or a native screen grab."""

import os
import sys
from pathlib import Path
from secrets import token_hex
from typing import Any

from PySide6.QtCore import SLOT, QObject, QTimer, QUrl, Slot
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QMessageBox

from . import imaging
from .document import Document
from .i18n import tr

if sys.platform == "linux":
    from PySide6.QtDBus import (
        QDBusConnection,
        QDBusMessage,
        QDBusObjectPath,
        QDBusPendingCallWatcher,
    )

_SERVICE = "org.freedesktop.portal.Desktop"
_DESKTOP = "/org/freedesktop/portal/desktop"
_REQUEST = "org.freedesktop.portal.Request"
# PySide accepts SLOT's string at runtime, but the QtDBus stubs declare bytes.
_RESPONSE: Any = SLOT("response(uint,QVariantMap)")


def _warning(window, denied=False):
    QMessageBox.warning(
        window,
        tr("Screenshot", "Captura de pantalla"),
        tr("Screenshot permission denied.", "Permiso de captura de pantalla denegado.")
        if denied
        else tr("Could not capture the screen.", "No se pudo capturar la pantalla."),
    )


def _add(window, image):
    doc = Document(image)
    doc.dirty = True
    window.add(doc)


def capture(window):
    platform = QGuiApplication.platformName()
    # Qt can use xcb under XWayland. Never fall back to a grab in that session.
    if (
        sys.platform == "linux"
        and platform != "windows"
        and (
            platform.startswith("wayland")
            or os.getenv("WAYLAND_DISPLAY")
            or os.getenv("XDG_SESSION_TYPE", "").lower() == "wayland"
        )
    ):
        _PortalCapture(window).start()
        return
    if platform in ("xcb", "windows"):
        screen = QGuiApplication.primaryScreen()
        if screen:
            try:
                _add(window, screen.grabWindow(0).toImage())
                return
            except (ValueError, MemoryError, RuntimeError):
                pass
    _warning(window)


class _PortalCapture(QObject):
    def __init__(self, window):
        super().__init__(window)
        self.bus = QDBusConnection.sessionBus()
        self.path = ""
        self.timeout = QTimer(self)
        self.timeout.setSingleShot(True)
        self.timeout.timeout.connect(self._fail)

    def start(self):
        token = "paintcraft_" + token_hex(16)
        sender = self.bus.baseService().lstrip(":").replace(".", "_")
        # Subscribe before calling: a portal can respond before the method returns.
        if not sender or not self._listen(f"{_DESKTOP}/request/{sender}/{token}"):
            self._fail()
            return
        message = QDBusMessage.createMethodCall(
            _SERVICE, _DESKTOP, "org.freedesktop.portal.Screenshot", "Screenshot"
        )
        message.setArguments(["", {"interactive": True, "handle_token": token}])
        self.timeout.start(300_000)
        watcher = QDBusPendingCallWatcher(self.bus.asyncCall(message), self)
        watcher.finished.connect(self._reply)

    def _listen(self, path):
        if not self.bus.connect(_SERVICE, path, _REQUEST, "Response", self, _RESPONSE):
            return False
        self.path = path
        return True

    def _unsubscribe(self):
        if self.path:
            self.bus.disconnect(_SERVICE, self.path, _REQUEST, "Response", self, _RESPONSE)
            self.path = ""

    def _reply(self, watcher):
        if not self.path:
            return
        if watcher.isError():
            self._fail(watcher.error().name().endswith((".AccessDenied", ".NotAllowed")))
            return
        args = watcher.reply().arguments()
        if len(args) != 1 or not isinstance(args[0], QDBusObjectPath):
            self._fail()
            return
        path = args[0].path()
        if path != self.path:
            self._unsubscribe()
            if not path or not self._listen(path):
                self._fail()

    def _finish(self):
        self.timeout.stop()
        self._unsubscribe()
        self.deleteLater()

    def _fail(self, denied=False):
        self._finish()
        _warning(self.parent(), denied)

    @Slot("uint", "QVariantMap")
    def response(self, code, results):
        if not self.path:
            return
        self._finish()
        if code == 1:  # User cancelled.
            return
        uri = results.get("uri")
        if code == 0 and isinstance(uri, str):
            url = QUrl(uri)
            path = Path(url.toLocalFile())
            try:
                if url.isLocalFile() and not url.host() and path.is_absolute() and path.is_file():
                    # The portal owns the file; never remove or overwrite it.
                    _add(self.parent(), imaging.load(path))
                    return
            except (OSError, ValueError, MemoryError, RuntimeError, OverflowError):
                pass
        _warning(self.parent())
