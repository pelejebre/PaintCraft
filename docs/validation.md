# PaintCraft 0.1.0 — verified scope

This user-facing repository contains the application, packaging instructions, and usage guides. Developer-only test suites, CI workflows, and benchmarks are kept locally and are not included. The results below record development checks on one Ubuntu 26.04.1 LTS x86-64 host (Intel Core i9-14900F); GUI tests used Qt offscreen, not a real GNOME, Plasma, or other desktop session.

## Evidence

| Check | Result |
|---|---|
| Python 3.13.12, PySide6 Essentials 6.12.1, Pillow 13.0.0 | 96 tests passed in the local Linux offscreen run. The test sources are not included in this user-facing repository snapshot. |
| Static checks | Ruff formatting and lint passed on `src` and `tests`; mypy passed on 24 source modules during local development. |
| Python 3.12 | Installed the generated wheel into a separate virtual environment; 74 local tests passed from outside the source tree. |
| Linux packages | Built DEB and AppImage locally in `dist/linux/`. Extracted both, cleared the development environment, checked the version and observed each offscreen process stay up for four seconds. This does not verify system installation or FUSE mounting. No current package checksums have been published; the old `dist/SHA256SUMS` refers to previous builds. |
| File privacy | Synthetic input with text metadata, three treatments, separate PNG, unchanged source, raw PNG block lengths/types/CRCs, independent Qt pixel decode, PNG-only MIME and paste verified. Recovery permissions, cross-process locking and privacy geometry tested. |
| Dependencies | A local audit of the pinned Python development dependencies found no known vulnerabilities. This did not audit Qt native libraries, the OS, bundler or AppImage runtime. |
| UI | Offscreen screenshot in README uses fictitious data. Tests cover tabs, close cancellation, edit/save/reopen, controls, history, private mode, clipboard and adjustments. Portal and X11 capture tested with doubles, not live permissions. |

## Release gaps and next work

1. **P0 validation:** exercise real Wayland and X11 input, HiDPI, native file dialogs and clipboard managers. Verify installation/removal on clean systems. Stress large documents, low-memory errors and sustained interactive performance. Inspect privacy results on representative images before sharing.
2. **Partial functionality:** rectangular selections only; no selection pixel transforms. Inline text uses one style per box and becomes raster pixels on confirmation. Shapes commit on release. Linux capture depends on portal choices or X11 desktop capture; Windows attempts a primary-screen grab but has not been validated natively. No timed capture. Toolbox and language coverage are incomplete; Qt standard dialogs may use fallback language. No color-managed workflow, DPI controls or format-specific export dialogs.
3. **Reliability:** synchronous processing and recovery may stall the UI. Region history is bounded per document, not across tabs. Oversized edits can lose undo. No external modification detection. Ordinary saving discards metadata. Weak areas cannot be rediscovered after reopening exported images.
4. **Remaining features:** expanded shapes, selection masks, rulers, configurable grid, print, full metadata viewer, history panel, comprehensive annotations, accessibility review and additional formats. Layers, editable projects, gradients and tablet support remain future work.
5. **Distribution:** PaintCraft source uses PolyForm Noncommercial 1.0.0. The third-party license inventory is incomplete, so bundled packages need a separate license review before redistribution. No public release, no verified Flatpak, ARM64 or cross-distribution matrix. The Windows ZIP builder targets Windows 10 (1809+) and Windows 11 x64, but its build, startup, native capture and usability have not been verified on Windows. No CI workflow or test suite is included in this user-facing repository snapshot. No offline network trace or independent penetration audit was performed.
