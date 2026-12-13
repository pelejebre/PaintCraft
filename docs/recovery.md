# Recover an unsaved document

Recovery is opt-in. Keep one `Recovery()` instance alive for the editing session.
Construction and discovery create no files. In private mode, skip snapshots.

1. Call `snapshot(doc)` for a changed document. It returns a `Path` and skips
   rewriting the same revision. Call `forget(doc)` after saving, reverting to
   a clean state, or intentionally closing the document.
2. On startup, `available()` lists snapshots left by previous sessions. Linux
   file locks keep active documents out of the list, even during replacement.
3. `restore(path)` opens a dirty, untitled document without undo history.
   Save it to a new location. `discard(path)` removes the old snapshot;
   restoring alone leaves it available. Handle `OSError` and `ValueError`
   for unavailable, damaged, or invalid files.

## What goes on disk

The `recovery` directory under Qt's `AppLocalDataLocation` is owner-only
(`0700`). Each document has one randomly named file (`0600`), replaced
atomically. `Recovery(root)` uses that private directory directly.

Snapshots contain compressed RGBA pixels and up to 8,192 weak or solid
privacy rectangles, including solid colors. They omit the source path, image
metadata, and editable text. **Pixels can still contain sensitive information.**
Recovery files are not encrypted or safe to share. Use secure export for sharing.

The versioned binary format bounds dimensions, rectangle counts and decoded
size. A SHA-256 checksum detects accidental damage, not deliberate changes.
