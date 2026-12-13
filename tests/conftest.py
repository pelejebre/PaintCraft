"""Isolate Qt settings before any PaintCraft import, including during collection."""

import os
from tempfile import TemporaryDirectory

from PySide6.QtCore import QSettings

_sandbox = TemporaryDirectory(prefix="paintcraft-tests-")
os.environ["XDG_CONFIG_HOME"] = _sandbox.name
os.environ["XDG_DATA_HOME"] = _sandbox.name
QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, _sandbox.name)
