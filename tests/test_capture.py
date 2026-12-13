from unittest.mock import Mock

import pytest
from PySide6.QtCore import QObject, QUrl
from PySide6.QtDBus import QDBusObjectPath
from PySide6.QtGui import QColor, QImage

from paintcraft import capture, imaging


class Window(QObject):
    def __init__(self):
        super().__init__()
        self.add = Mock()
        self.gui = Mock()
        self.dialog = Mock()
        self.connection = Mock()
        self.watcher = Mock()


@pytest.fixture
def desktop(qapp, monkeypatch):
    monkeypatch.delenv("WAYLAND_DISPLAY", raising=False)
    monkeypatch.setenv("XDG_SESSION_TYPE", "x11")
    window = Window()
    window.gui.platformName.return_value = "xcb"
    monkeypatch.setattr(capture, "QGuiApplication", window.gui)
    monkeypatch.setattr(capture, "QMessageBox", window.dialog)
    monkeypatch.setattr(capture, "QDBusConnection", window.connection)
    monkeypatch.setattr(capture, "QDBusPendingCallWatcher", window.watcher)
    return window


@pytest.fixture
def portal(desktop, monkeypatch):
    # XWayland must also go through the portal.
    monkeypatch.setenv("XDG_SESSION_TYPE", "wayland")
    bus = desktop.connection.sessionBus.return_value
    bus.baseService.return_value = ":1.23"
    capture.capture(desktop)
    message = bus.asyncCall.call_args.args[0]
    assert message.interface() == "org.freedesktop.portal.Screenshot"
    assert message.member() == "Screenshot"
    parent, options = message.arguments()
    assert parent == "" and options["interactive"] is True
    path = "/org/freedesktop/portal/desktop/request/1_23/" + options["handle_token"]
    assert bus.connect.call_args.args[1] == path
    assert bus.method_calls[1][0] == "connect"
    desktop.add.assert_not_called()
    desktop.gui.primaryScreen.assert_not_called()
    return bus.connect.call_args.args[4]


def test_x11_desktop(desktop):
    grab = desktop.gui.primaryScreen.return_value.grabWindow
    grab.return_value.toImage.return_value = imaging.blank(8, 6, QColor("red"))
    capture.capture(desktop)
    grab.assert_called_once_with(0)
    doc = desktop.add.call_args.args[0]
    assert doc.dirty and doc.path is None and doc.image.width() == 8
    desktop.connection.sessionBus.assert_not_called()


def test_null_grab(desktop):
    grab = desktop.gui.primaryScreen.return_value.grabWindow
    grab.return_value.toImage.return_value = QImage()
    capture.capture(desktop)
    desktop.add.assert_not_called()
    desktop.dialog.warning.assert_called_once()


def test_wayland_unavailable(desktop):
    desktop.gui.platformName.return_value = "wayland"
    desktop.connection.sessionBus.return_value.baseService.return_value = ""
    capture.capture(desktop)
    desktop.dialog.warning.assert_called_once()
    desktop.gui.primaryScreen.assert_not_called()
    desktop.add.assert_not_called()


def test_portal_image_is_untitled_and_file_preserved(desktop, portal, tmp_path):
    path = tmp_path / "my screenshot.png"
    image = imaging.blank(3, 5, QColor("blue"))
    assert image.save(str(path))
    data = path.read_bytes()
    portal.response(0, {"uri": QUrl.fromLocalFile(str(path)).toString()})
    doc = desktop.add.call_args.args[0]
    assert doc.dirty and doc.path is None and doc.source is None
    assert doc.image == image
    assert path.read_bytes() == data
    portal.bus.disconnect.assert_called_once()
    desktop.dialog.warning.assert_not_called()


def test_portal_alternate_handle_and_cancel(desktop, portal):
    watcher = desktop.watcher.return_value
    watcher.isError.return_value = False
    watcher.reply.return_value.arguments.return_value = [QDBusObjectPath("/alternate")]
    watcher.finished.connect.call_args.args[0](watcher)
    assert portal.bus.connect.call_args.args[1] == "/alternate"
    portal.response(1, {})
    assert portal.bus.disconnect.call_args.args[1] == "/alternate"
    desktop.add.assert_not_called()
    desktop.dialog.warning.assert_not_called()


def test_permission_denied(desktop, portal):
    watcher = desktop.watcher.return_value
    watcher.isError.return_value = True
    watcher.error.return_value.name.return_value = "org.freedesktop.portal.Error.NotAllowed"
    watcher.finished.connect.call_args.args[0](watcher)
    desktop.dialog.warning.assert_called_once()
    desktop.gui.primaryScreen.assert_not_called()
    desktop.add.assert_not_called()


@pytest.mark.parametrize("code, uri", [(2, ""), (0, "https://example.org/a"), (0, "file:bad")])
def test_portal_failure(desktop, portal, code, uri):
    portal.response(code, {"uri": uri})
    desktop.dialog.warning.assert_called_once()
    desktop.add.assert_not_called()
