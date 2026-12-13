# Raster-first design

The editor uses Python 3.12+, Qt Widgets via PySide6 Essentials and Pillow. No web runtime, server, NumPy dependency or editable object model is needed for the current rectangular workflow.

| Boundary | Responsibility |
|---|---|
| `app`, `window`, `actions`, `properties`, `dialogs` | CLI, tabs, active tool, prompts and context-sensitive controls. UI text uses paired English/Spanish strings in `i18n`. |
| `canvas`, `drawing` | Convert logical widget coordinates to image pixels, preview patches, paint checkerboard and handles separately. Continuous strokes grow a patch in chunks. |
| `document` | Own RGBA8888 pixels, rectangular selection, revision identity and privacy geometry. Commit one regional replacement per edit; undo restores both pixels and privacy state. |
| `imaging`, `adjustments` | Copy owned buffers at the Pillow boundary. Normalize orientation, transform, filter and write files atomically. |
| `files`, `secure` | Separate ordinary saving, exporting and clipboard actions from verified flattened PNG generation. |
| `session`, `recovery` | Opt-in timer, private exclusions and [restricted crash snapshots](recovery.md). |

History keeps before/after patches, or full frames for geometry changes. Its per-tab limit is 100 edits or 256 MiB of raster estimates, not an overall memory limit. A single oversized edit can evict itself. Branching discards redo. Selection is cleared by history navigation. Geometry maps privacy rectangles conservatively; resizing uses nearest neighbor when privacy regions exist, Lanczos otherwise.

Expensive processing still runs on the GUI thread. Before adding layers, introduce cancellable background jobs with revision checks, benchmark peak memory, and define an explicit flattening contract. No `.paintcraft` reader exists; recovery files are not projects.
