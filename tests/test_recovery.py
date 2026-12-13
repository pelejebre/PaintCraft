import os
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

import pytest
from PySide6.QtCore import QRect, QStandardPaths
from PySide6.QtGui import QColor

from paintcraft import secure
from paintcraft.document import Document
from paintcraft.imaging import blank
from paintcraft.recovery import Recovery


def sample():
    image = blank(8, 6, QColor(1, 2, 3, 80))
    image.setText("Comment", "confidential caption")
    doc = Document(image, Path("private-source.png"))
    doc.apply(QRect(1, 1, 4, 3), blank(4, 3, QColor("white")), "blur")
    doc.apply(QRect(3, 2, 2, 2), blank(2, 2, QColor("red")), "redact")
    doc.apply(QRect(3, 2, 1, 1), blank(1, 1, QColor("blue")), "paint")
    return doc


def test_opt_in_and_revision_lifecycle(tmp_path):
    root = tmp_path / "recovery"
    service = Recovery(root)
    doc = sample()
    service.forget(doc)
    assert service.available() == [] and not root.exists()
    path = service.snapshot(doc)
    assert root.stat().st_mode & 0o777 == 0o700
    assert path.stat().st_mode & 0o777 == 0o600
    inode = path.stat().st_ino
    assert service.snapshot(doc) == path and path.stat().st_ino == inode
    doc.undo()
    assert service.snapshot(doc) == path and path.stat().st_ino != inode
    other = sample()
    second = service.snapshot(other)
    assert second != path and not Recovery(root).available()
    service.forget(doc)
    assert not path.exists() and second.exists()
    service.forget(other)
    assert not list(root.iterdir())


def test_recovery_migrates_linpaint_snapshots(tmp_path, monkeypatch):
    data = tmp_path / "share"
    legacy = data / "LinPaint" / "LinPaint" / "recovery"
    legacy.mkdir(parents=True, mode=0o700)
    legacy.chmod(0o700)
    prior = Recovery(legacy)
    doc = sample()
    snapshot = prior.snapshot(doc)
    prior._active.pop(doc)[2].close()
    new_base = data / "PaintCraft" / "PaintCraft"
    monkeypatch.setattr(
        QStandardPaths,
        "writableLocation",
        lambda location: str(
            new_base if location == QStandardPaths.StandardLocation.AppLocalDataLocation else data
        ),
    )

    current = Recovery()
    assert current.root == new_base / "recovery"
    assert not snapshot.exists()
    recovered = current.available()
    assert len(recovered) == 1
    restored = current.restore(recovered[0])
    assert restored.image == doc.image
    assert restored.weak == doc.weak
    current.discard(recovered[0])


def test_active_legacy_recovery_is_not_moved(tmp_path, monkeypatch):
    data = tmp_path / "share"
    legacy = data / "LinPaint" / "LinPaint" / "recovery"
    legacy.mkdir(parents=True, mode=0o700)
    legacy.chmod(0o700)
    prior = Recovery(legacy)
    doc = sample()
    prior.snapshot(doc)
    new_base = data / "PaintCraft" / "PaintCraft"
    monkeypatch.setattr(
        QStandardPaths,
        "writableLocation",
        lambda location: str(
            new_base if location == QStandardPaths.StandardLocation.AppLocalDataLocation else data
        ),
    )
    current = Recovery()
    assert current.root == legacy
    prior.forget(doc)


def test_live_process_then_crash(tmp_path):
    service = Recovery(tmp_path)
    script = """
import os, sys
from pathlib import Path
from paintcraft.recovery import Recovery
from test_recovery import sample
service = Recovery(Path(sys.argv[1]))
print(service.snapshot(sample()), flush=True)
sys.stdin.readline()
os._exit(1)
"""
    with subprocess.Popen(
        [sys.executable, "-c", script, str(tmp_path)],
        env={**os.environ, "PYTHONPATH": os.pathsep.join(sys.path)},
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    ) as process:
        assert process.stdout
        path = Path(process.stdout.readline().strip())
        assert path.is_file() and not service.available()
        for operation in (service.restore, service.discard):
            with pytest.raises(BlockingIOError):
                operation(path)
        process.communicate("\n", timeout=10)
    assert service.available() == [path]
    restored = service.restore(path)
    original = sample()
    assert restored.dirty and restored.path is None and restored.source is None
    assert not restored.can_undo and not restored.image.textKeys()
    assert b"private-source" not in path.read_bytes()
    assert restored.image == original.image
    assert restored.weak == original.weak and restored.redactions == original.redactions
    for harden in (False, True):
        assert secure.render(restored, harden) == secure.render(original, harden)
    service.discard(path)
    assert not path.exists()


def test_failed_replace_preserves_previous_snapshot(tmp_path, monkeypatch):
    service = Recovery(tmp_path)
    doc = sample()
    path = service.snapshot(doc)
    previous = path.read_bytes()
    doc.undo()

    def fail(*args):
        raise OSError("Disk error")

    monkeypatch.setattr(os, "replace", fail)
    with pytest.raises(OSError):
        service.snapshot(doc)
    assert list(tmp_path.iterdir()) == [path] and path.read_bytes() == previous
    service.forget(doc)


def test_reject_invalid_geometry_corruption_and_links(tmp_path):
    service = Recovery(tmp_path)
    doc = sample()
    path = service.snapshot(doc)
    data = path.read_bytes()
    service.forget(doc)
    invalid = data[:12] + b"\xff\xff" + data[14:-32]
    path.touch(mode=0o600)
    for bad in (b"", data[:-1], invalid + sha256(invalid).digest()):
        path.write_bytes(bad)
        with pytest.raises(ValueError):
            service.restore(path)
    service.discard(path)
    target = tmp_path / "other"
    target.write_bytes(data)
    path.symlink_to(target)
    assert not service.available()
    for operation in (service.restore, service.discard):
        for entry in (target, path, tmp_path.parent / path.name):
            with pytest.raises((ValueError, OSError)):
                operation(entry)
    assert target.exists() and path.is_symlink()
