# <img src="src/paintcraft/icon.svg" width="36" alt=""> PaintCraft

Edit a screenshot locally, point out a detail, and export a redacted PNG. This is a **0.1.0 development build**, not a stable release.

[Manual en español](docs/manual-es.md) · [English guide](docs/manual-en.md) · [Validation and limitations](docs/validation.md)

![PaintCraft displaying a synthetic API screenshot with an opaque redaction, arrow and number](docs/paintcraft.png)

## Run on Linux

With Python 3.12+ and a working Qt desktop environment:

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m pip install --no-build-isolation -e .
paintcraft
paintcraft "my image.png" photo.jpg
```

The former `linpaint` command remains as a compatibility alias. Existing preferences and inactive crash-recovery snapshots are migrated from LinPaint on first launch; the old settings file is retained.

Dependencies must be available at installation. Editing requires no network. For local x86-64 bundles, see [build and installation](docs/packaging.md). GPL-3.0 has **not** been approved; do not redistribute these builds.

## Try it

Paste with Ctrl+Shift+V. Drag **K** over a secret, inspect the edges and press Enter. Use Ctrl+Shift+E to review and export a separate PNG. Pixelation and blur alone can expose sensitive information. [Privacy limits](PRIVACY.md)

Use the selection and crop tools, paint or erase, add geometric shapes, arrows, numbers and text, or adjust color and contrast. Each tab has independent zoom and history. Single-frame PNG, JPEG, BMP, WebP and TIFF are supported.

## Verify changes

```bash
ruff format --check src tests
ruff check src tests
mypy src
QT_QPA_PLATFORM=offscreen pytest --cov=paintcraft --cov-report=term --cov-report=html
QT_QPA_PLATFORM=offscreen python scripts/benchmark.py
scripts/build-linux.sh
```

Read [architecture](docs/architecture.md), [security](SECURITY.md) and [changes](CHANGELOG.md) before extending file handling or redaction.
