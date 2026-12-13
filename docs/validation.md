# PaintCraft 0.1.0 — local validation

**Development build, not a stable release.** These checks cover one Ubuntu 26.04.1 LTS x86-64 host (Intel Core i9-14900F). GUI testing used the Qt offscreen plugin, not a GNOME, Plasma or other real desktop session.

## Evidence

| Check | Result |
|---|---|
| Python 3.13.12, PySide6 Essentials 6.12.1, Pillow 13.0.0 | 85 tests passed; 90% statement coverage overall. `document` 100%, `imaging` 93%, `drawing` 92%, `secure` 96%. Local reports: `dist/tests.xml`, `htmlcov/index.html`. |
| Static checks | Ruff formatting and lint passed on `src` and `tests`; mypy passed on 24 source modules. |
| Python 3.12 | Installed the generated wheel into a separate virtual environment. 74 tests passed from a temporary directory outside the source tree. |
| Linux packages | Built DEB and AppImage locally. Extracted both, cleared the development environment, checked the version and observed each offscreen process stay up for four seconds. This does not verify system installation or FUSE mounting. Checksums: `dist/SHA256SUMS`. |
| File privacy | Synthetic input with text metadata, three treatments, separate PNG, unchanged source, raw PNG block lengths/types/CRCs, independent Qt pixel decode, PNG-only MIME and paste verified. Recovery permissions, cross-process locking and privacy geometry tested. |
| Dependencies | `pip-audit --no-deps -r requirements-dev.txt` reported no known vulnerabilities in the pinned Python list. Not an audit of Qt native libraries, the OS, bundler or AppImage runtime. |
| UI | Offscreen screenshot in README uses fictitious data. Tests cover tabs, close cancellation, edit/save/reopen, controls, history, private mode, clipboard and adjustments. Portal and X11 capture tested with doubles, not live permissions. |

### Timing

Run `QT_QPA_PLATFORM=offscreen python scripts/benchmark.py` in the installed environment. A local warm run measured **119.9 ms** from the script's import timer to the first GUI event pass. Median of 15 operations on a synthetic 640 × 360 solid patch, amount 16: blur **3.783 ms**, mosaic **1.412 ms**, solid replacement **0.016 ms**. Not cold launch, display latency, export time or sustained 4K performance.

## Release gaps and next work

1. **P0 validation:** exercise real Wayland and X11 input, HiDPI, native file dialogs and clipboard managers. Verify installation/removal on clean systems. Stress large documents, low-memory errors and sustained interactive performance. Inspect privacy results on representative images before sharing.
2. **Partial functionality:** rectangular selections only; no selection pixel transforms. Inline text uses one style per box and becomes raster pixels on confirmation. Shapes commit on release. Capture depends on portal choices or X11 desktop capture. No timed capture. Toolbox and language coverage are incomplete; Qt standard dialogs may use fallback language. No color-managed workflow, DPI controls or format-specific export dialogs.
3. **Reliability:** synchronous processing and recovery may stall the UI. Region history is bounded per document, not across tabs. Oversized edits can lose undo. No external modification detection. Ordinary saving discards metadata. Weak areas cannot be rediscovered after reopening exported images.
4. **Remaining features:** expanded shapes, selection masks, rulers, configurable grid, print, full metadata viewer, history panel, comprehensive annotations, accessibility review and additional formats. Layers, editable projects, gradients and tablet support remain future work.
5. **Distribution:** no public release, no approved license, no complete third-party license inventory, no verified Flatpak, ARM64 or cross-distribution matrix. CI configuration exists but hosted execution was not verified. No offline network trace or independent penetration audit was performed.
