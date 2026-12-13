# What safe export protects

**Solid redaction replaces pixels.** The current editor keeps undo data in memory. Safe export separately composites onto white, optionally replaces known blur and mosaic rectangles with black (default), reapplies opaque redactions and checks coverage. It encodes fresh RGB PNG pixels, decodes and compares them, and checks solid regions before atomic writing. It refuses the current and original source paths, including detected aliases. Safe clipboard copy offers only PNG bytes.

Inspect the final preview. No secret detection is performed. Blur and mosaic can remain readable. The app tracks only regions marked in the current document, not earlier edits in a reopened file, duplicated raster pixels or content copied elsewhere. Subsequent annotations over solid redactions can be covered again on export.

PaintCraft does not implement telemetry, cloud editing, recent-file storage or content logging. Private mode suppresses recovery, including for tabs open during private mode until closed. Optional recovery stores **unencrypted** pixels locally. An earlier crashed session may leave snapshots. Atomic saves temporarily write the new file in the destination directory.

Neither export nor private mode erases originals, backups, swap, filesystem remnants, operating system thumbnails, desktop portal captures or clipboard manager history. This is not forensic erasure or guaranteed anonymization.
