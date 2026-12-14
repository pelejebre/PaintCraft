# <img src="src/paintcraft/icon.svg" width="36" alt=""> PaintCraft

[🇪🇸 Español](README.md) · [🇬🇧 English](README.en.md)

[![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://python.org)
[![PySide6](https://img.shields.io/badge/PySide6-6.8%2B-41CD52?style=flat-square&logo=qt&logoColor=white)](https://pypi.org/project/PySide6-Essentials/)
[![Pillow](https://img.shields.io/badge/Pillow-12.2%2B-9B59B6?style=flat-square)](https://pypi.org/project/Pillow/)
[![Status](https://img.shields.io/badge/Status-Development%200.1.0-orange?style=flat-square)](docs/validation.md)

PaintCraft is a desktop image editor for preparing screenshots, adding annotations, and hiding information before sharing. It works with local files and does not send images to a server.

**License:** [PolyForm Noncommercial 1.0.0](LICENSE). It permits using, modifying, and redistributing PaintCraft only for non-commercial purposes; commercial use is not allowed.

[User guide](docs/manual-en.md) · [PolyForm Noncommercial license](LICENSE) · [Build requirements](docs/packaging.md) · [Validation and limitations](docs/validation.md)

![PaintCraft showing a synthetic screenshot with information covered by opaque redaction](docs/paintcraft.png)

## What can it do?

- Open images or paste screenshots in separate tabs.
- Crop, draw, and add arrows, shapes, numbers, and text.
- Save a compressed copy in its original format without changing its dimensions or overwriting the original.
- Redact areas with an opaque color; pixelation and blur are also available for visual effects.
- Review the image before exporting a **safe PNG copy** without overwriting the original.

Supported formats are PNG, JPEG, BMP, WebP, and single-frame TIFF. Each tab keeps its own edit history.

## Using PaintCraft

1. Open an image with **Ctrl+O** or drag it into the window. To paste a screenshot as a new image, press **Ctrl+Shift+V**. You can also use **File → Capture Screen**, depending on system capabilities.
2. Select a tool in the left panel: **C** crops, **A** creates arrows, **T** adds text, and **V** selects an area. Drag on the canvas and press **Enter** to apply when a preview appears; **Esc** cancels it.
3. To hide information, use **Redact** (**K**) and cover the entire sensitive area. **M** pixelates and **U** blurs, but neither guarantees confidentiality.
4. Choose **File → Export Safe Copy** (**Ctrl+Shift+E**). Review the preview and save the PNG with a **different name**. You can also copy the safe version to the clipboard from the File menu.

> [!WARNING]
> The application does not detect secrets automatically. An original screenshot, an earlier copy, or clipboard history may still contain sensitive data. Inspect the result before sharing it and read the [privacy section](#privacy).

The [full user guide](docs/manual-en.md) explains the tools, shortcuts, and export options.

To reduce an image's file size, choose **File → Save Compressed Copy**. The copy keeps its original format: JPEG and WebP may reduce quality; TIFF uses lossless compression; BMP cannot be compressed. PNG first tries lossless compression and, if it cannot meet the limit, asks before reducing the color palette. For example, enter `1000 kB` to try for a file up to 1 MB. Not every format or image can meet every limit without resizing. JPEG and BMP replace transparency with white; to share screenshots with hidden information, use **Export Safe Copy**.

## Get a version for your system

This repository contains the source code and scripts for creating local packages; **it does not include downloadable executables**. Each package must be built on its target system from the project root:

| Target system | Packaging files | Build command | Output |
| --- | --- | --- | --- |
| Linux x86-64 | [`packaging/linux/`](packaging/linux/) | `packaging/linux/build.sh` | AppImage and `.deb` package in `dist/linux/` |
| Windows 10 (version 1809 or later) and Windows 11, x64 | [`packaging/windows/`](packaging/windows/) | `python packaging/windows/build.py` | ZIP with `PaintCraft.exe` in `dist/windows/` |

- **Linux:** make the AppImage executable and open it. The `.deb` is an alternative for installing the application on a compatible Debian system.
- **Windows:** extract the entire ZIP and open `PaintCraft.exe` in the `PaintCraft` folder. Keep the executable beside the other extracted files. You do not need to install Python to run the package.

Preferences are stored in the user profile, **not** beside the executable. Crash recovery is available on Linux only. See the [build and verification requirements](docs/packaging.md).

## Open PaintCraft from an icon

- **Linux:** if you install the `.deb`, PaintCraft appears in the applications menu. To use the AppImage without installing it, save it in a fixed location and create `~/.local/share/applications/paintcraft-local.desktop` with this content. Replace both paths with **absolute** paths on your computer:

  ```ini
  [Desktop Entry]
  Type=Application
  Name=PaintCraft
  Exec=/home/user/Applications/PaintCraft-0.1.0-x86_64.AppImage %F
  Icon=/home/user/PainCraft/src/paintcraft/icon.svg
  Terminal=false
  Categories=Graphics;RasterGraphics;
  ```

  Make the AppImage executable. If you move the AppImage or icon, update the paths in the menu launcher.

- **Windows:** for the ZIP, extract all files to a fixed location and create a **shortcut to `PaintCraft.exe`** on the desktop or in the Start menu. You do not need a `.bat` file: the executable already starts the interface without a console. If you move the extracted folder, create the shortcut again.

If you run the **source code** on Windows and want to open it with a double-click, create `Launch PaintCraft.bat` in the project root with this content after setting up `.venv` as described below:

```bat
@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\pythonw.exe" (
    echo Missing .venv\Scripts\pythonw.exe. Set up the environment first.
    pause
    exit /b 1
)
start "" ".venv\Scripts\pythonw.exe" -m paintcraft
```

You can create a shortcut to the `.bat` file, but a console will appear briefly. To diagnose errors, use `python.exe` from PowerShell as described below: `pythonw.exe` does not show terminal output. **The recommended option for users is the shortcut to the ZIP's `.exe`.**

## Get the source code

In a terminal, clone this repository using its GitHub URL:

```bash
git clone https://github.com/pelejebre/PaintCraft.git
cd PaintCraft
```

To fetch later changes, run `git pull` from inside the cloned folder. If Git is not installed, choose **Code → Download ZIP** on GitHub and extract the archive.

## Run from source on Linux

Python 3.12 or later and a Qt-compatible desktop environment are required. On Debian or Ubuntu, install the Qt runtime libraries first. From the repository root, set up the environment once:

```bash
sudo apt install libegl1 libgl1 libxkbcommon0
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --no-build-isolation -e .
```

On other distributions, install the equivalent Qt runtime packages. To open PaintCraft, run just this command. You do not need to reinstall dependencies each time:

```bash
.venv/bin/python -m paintcraft
```

## Run from source on Windows

Windows 10 (version 1809 or later) or Windows 11 and x64 Python 3.12 or later are required. In PowerShell, from the repository root, set up the environment once:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
```

To open PaintCraft, run this separately:

```powershell
.\.venv\Scripts\python.exe -m paintcraft
```

If you prefer a package that does not require Python on the computer where you will use it, build the ZIP **on Windows** with `python packaging/windows/build.py`, extract `dist/windows/PaintCraft-0.1.0-windows-x64.zip`, and open `PaintCraft.exe` inside the `PaintCraft` folder. This build path and operation on Windows still require native testing.

## Privacy, security, and changes

### Privacy

Opaque redaction replaces pixels, although the editor keeps undo data in memory. Safe export composites the image onto white, reapplies opaque redactions, and checks their coverage. By default, it also covers tracked blur and mosaic regions with black. It creates a fresh RGB PNG, decodes and verifies it, and writes it atomically; it refuses to overwrite the current image, the original, or detected aliases. Safe clipboard copy provides PNG bytes only. Always inspect the preview.

PaintCraft does not detect secrets: blur and mosaic may remain readable. It tracks only regions marked in the current document, not earlier edits, duplicated pixels, or content copied elsewhere. It has no telemetry, cloud editing, recent-file list, or content logging. Private mode suppresses recovery, including for tabs opened while private mode is active, until they are closed. Optional recovery stores pixels locally without encryption, and a crashed session may leave snapshots. Atomic saves temporarily create the new file in the destination folder.

Export and private mode do not erase originals, backups, swap data, filesystem remnants, thumbnails, desktop portal captures, or clipboard manager history. They are not forensic erasure and do not guarantee anonymization.

### What's new in 0.1.0

- Tabbed raster editing with rectangular selection, drawing, labels, adjustments, transforms, and per-region history.
- Opaque redaction, blur and pixelation, verified PNG export, and clipboard output.
- Movable, resizable canvas text with live typography controls.
- Compressed copies that retain format and dimensions; PNG palette reduction requires confirmation.
- Local Linux and Windows packaging; the Windows bundle has not yet been validated on a native desktop.
- Optional Linux recovery, private mode, and bilingual controls.
