# Build PaintCraft locally on Linux

Run from the project root on **x86-64 Linux** with Python 3.12+, `venv`,
`pip`, `binutils`, `curl`, `desktop-file-utils`, `dpkg`, and `squashfs-tools`.
The source tree must include `src/paintcraft/window.py` and `icon.svg`.

```bash
scripts/build-linux.sh
```

The script creates `dist/.build-venv`, installs the pinned build and runtime
packages there, and freezes the same `paintcraft.app:main` entry point as
`python -m paintcraft`. Set `PYTHON` to select the interpreter on first build.
The development `.venv` is not used. No root access is needed.

| Output | Local use |
| --- | --- |
| `dist/paintcraft_0.1.0_amd64.deb` | Debian package with `/usr/bin/paintcraft`, a desktop entry and a scalable icon |
| `dist/PaintCraft-0.1.0-x86_64.AppImage` | Executable bundle with the same desktop entry and icon |

These are local builds for systems compatible with the build host's glibc
and desktop libraries. **Do not publish:** GPL approval is pending.

To try the DEB on a compatible machine, run `sudo apt install ./dist/paintcraft_0.1.0_amd64.deb`.
Remove it with `sudo apt remove paintcraft`. The AppImage is standalone:
make it executable with `chmod +x dist/PaintCraft-0.1.0-x86_64.AppImage`,
run it directly, then delete the bundle to remove it. Neither uninstall
method removes personal settings or snapshots.

## Verify without installing

The build checks both staged artifacts before replacing the outputs. To
repeat the checks:

```bash
scripts/verify-linux.sh
```

The verifier extracts both packages into a temporary directory, clears the
development environment, checks `--version`, and requires each offscreen Qt
process to stay alive for four seconds. This checks startup, not rendering
or desktop integration. For a visual check, open an image in a desktop session:

```bash
dist/PaintCraft-0.1.0-x86_64.AppImage --appimage-extract-and-run /path/to/image.png
```

The extraction option avoids requiring FUSE. The DEB registers the launcher
and supported image types when installed. The AppImage embeds the launcher;
running it alone does not install a menu entry.

## Runtime download

The first build downloads the [type-2 AppImage runtime](https://github.com/AppImage/type2-runtime/releases/tag/continuous)
to `dist/runtime-x86_64`. Every build verifies its SHA-256 before combining
it with the SquashFS payload. If the upstream continuous release changes,
restore the previously verified file or review the new upstream release and
update the pinned digest in `scripts/build-linux.sh`.
