"""Build a local, no-install PaintCraft ZIP on Windows x64."""

import os
import shutil
import subprocess
import sys
import sysconfig
import tomllib
import venv
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
DIST = ROOT / "dist" / "windows"


def main() -> None:
    if sysconfig.get_platform() != "win-amd64" or sys.version_info < (3, 12):
        raise SystemExit("Build on Windows with Python 3.12 or newer for x64.")

    version = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"][
        "version"
    ]
    name = f"PaintCraft-{version}-windows-x64"
    env = os.environ.copy()
    env.pop("PYTHONPATH", None)
    env.pop("PYTHONHOME", None)
    DIST.mkdir(parents=True, exist_ok=True)

    with TemporaryDirectory(prefix=".windows-", dir=DIST) as directory:
        work = Path(directory)
        venv.EnvBuilder(with_pip=True).create(work / "venv")
        python = work / "venv" / "Scripts" / "python.exe"
        subprocess.run(
            [
                python,
                "-m",
                "pip",
                "install",
                "PyInstaller==6.22.3",
                "PySide6-Essentials==6.12.1",
                "Pillow==13.0.0",
            ],
            env=env,
            check=True,
        )
        subprocess.run(
            [
                python,
                "-B",
                "-m",
                "PyInstaller",
                "--onedir",
                "--windowed",
                "--name",
                "PaintCraft",
                "--paths",
                str(ROOT / "src"),
                "--add-data",
                f"{ROOT / 'src/paintcraft/icon.svg'}:paintcraft",
                "--exclude-module",
                "PySide6.QtDBus",
                "--specpath",
                work,
                "--workpath",
                work / "build",
                "--distpath",
                work / "bundle",
                ROOT / "packaging" / "launcher.py",
            ],
            cwd=ROOT,
            env=env,
            check=True,
        )
        bundle = work / "bundle" / "PaintCraft"
        subprocess.run(
            [bundle / "PaintCraft.exe", "--version"], cwd=work, env=env, check=True, timeout=30
        )
        zip_path = Path(shutil.make_archive(str(work / name), "zip", bundle.parent, bundle.name))
        output = zip_path.replace(DIST / zip_path.name)
    print(output)


if __name__ == "__main__":
    main()
