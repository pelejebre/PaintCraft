# Build PaintCraft locally

| Target | No-install package | Build host |
| --- | --- | --- |
| Linux x86-64 | AppImage | Linux x86-64 |
| Windows 10 (1809 or later) and Windows 11, x64 | ZIP with `PaintCraft.exe` | Windows with x64 Python |

PaintCraft source is licensed under PolyForm Noncommercial 1.0.0. These packages also bundle third-party components with their own license terms; do not redistribute the binaries until their notices and obligations have been reviewed.

## Linux

Run from the project root on **x86-64 Linux** with Python 3.12+, `venv`,
`pip`, `binutils`, `curl`, `desktop-file-utils`, `dpkg`, and `squashfs-tools`.
The source tree must include `src/paintcraft/window.py`, `src/paintcraft/icon.svg`, and `docs/logo.png`. The PNG logo is resized to 256 × 256 for the desktop icon; the SVG remains the application window icon.

```bash
packaging/linux/build.sh
```

The script creates `dist/.build-venv`, installs the pinned build and runtime
packages there, and freezes the same `paintcraft.app:main` entry point as
`python -m paintcraft`. Set `PYTHON` to select the interpreter on first build.
The development `.venv` is not used. No root access is needed.

| Output | Local use |
| --- | --- |
| `dist/linux/paintcraft_0.1.0_amd64.deb` | Debian package with `/usr/bin/paintcraft`, a desktop entry and the PNG logo from `docs/logo.png` |
| `dist/linux/PaintCraft-0.1.0-x86_64.AppImage` | Executable bundle with the same desktop entry and PNG logo |

These are local builds for systems compatible with the build host's glibc
and desktop libraries. Third-party components retain their own licenses; review
the bundled notices before redistributing either package.

To try the DEB on a compatible machine, run `sudo apt install ./dist/linux/paintcraft_0.1.0_amd64.deb`.
Remove it with `sudo apt remove paintcraft`. The AppImage is standalone:
make it executable with `chmod +x dist/linux/PaintCraft-0.1.0-x86_64.AppImage`,
run it directly, then delete the bundle to remove it. Neither uninstall
method removes personal settings or snapshots.

### Verify without installing

The build checks both staged artifacts before replacing the outputs. To
repeat the checks:

```bash
packaging/linux/verify.sh
```

The verifier extracts both packages into a temporary directory, clears the
development environment, checks `--version`, and requires each offscreen Qt
process to stay alive for four seconds. This checks startup, not rendering
or desktop integration. For a visual check, open an image in a desktop session:

```bash
dist/linux/PaintCraft-0.1.0-x86_64.AppImage --appimage-extract-and-run /path/to/image.png
```

The extraction option avoids requiring FUSE. The DEB registers the launcher
and supported image types when installed. The AppImage embeds the launcher;
running it alone does not install a menu entry.

### Runtime download

The first build downloads the [type-2 AppImage runtime](https://github.com/AppImage/type2-runtime/releases/tag/continuous)
to `dist/runtime-x86_64`. Every build verifies its SHA-256 before combining
it with the SquashFS payload. If the upstream continuous release changes,
restore the previously verified file or review the new upstream release and
update the pinned digest in `packaging/linux/build.sh`.

## Windows

From the project root on Windows, with x64 Python 3.12 or newer on your path:

```powershell
python packaging/windows/build.py
```

The script creates an isolated build environment and checks that the bundled
executable accepts `--version`. Extract the entire
`dist/windows/PaintCraft-0.1.0-windows-x64.zip` and open `PaintCraft\PaintCraft.exe`.
Keep the bundled files beside the executable. Running the bundle does not
require installing Python.

- Preferences stay in the Windows user profile, not in the extracted folder.
- Capture Screen grabs the primary display. For region capture, use Windows
  Snipping Tool and paste as a new image.
- Crash recovery is Linux-only. Save your work manually on Windows.

The build check only confirms that the bundled executable accepts `--version`.
The target Windows versions still need a native desktop check: open and edit an
image, save and reopen it, try capture and paste, then verify the app closes normally.
