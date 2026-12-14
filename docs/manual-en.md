# PaintCraft 0.1.0 · Quick guide

**Export a copy to share.** Ctrl+S may replace the open file.

1. Open with Ctrl+O, drop local files, or paste a screenshot with Ctrl+Shift+V. Ctrl+N creates a white or transparent image.
2. Drag with **C** to crop. Move the frame or resize its handles. Enter applies and Esc cancels. **V** selects a rectangle for copy, cut, deletion, adjustments or export. Ctrl+D clears it.
3. Use **A** for arrows, **R** for rectangles and **O** for ellipses. Hold Shift to constrain proportions. Toggle outline and fill independently. Left-click a swatch for ink; right-click for fill. Use Number to place consecutive markers.
4. Choose **T** and click to write on the image, or drag to size the box. Drag its border to move it and its handles to resize it. Change font, size, color, bold, italic or underline for the whole box in **Properties**. Enter adds a line. Choose **Apply**, press Ctrl+Enter or click elsewhere on the canvas to rasterize. Esc cancels. Once applied, text becomes pixels; Ctrl+Z undoes the entire insertion.
5. **K** replaces pixels with opaque color. Include a safety margin. **M** pixelates; **U** blurs. Neither protects secrets. Change intensity before confirming. Choose *Use selection* to start from an existing rectangle.
6. Choose **File → Export safe copy** (Ctrl+Shift+E). Keep black replacement of weak regions enabled. Review at actual size, then choose a separate PNG. Transparency becomes white. Safe clipboard copy follows the same process.

## Editing and navigation

**File → Capture screen** requests interactive capture through the portal on Linux Wayland. On Linux X11 and Windows, it attempts to capture the primary screen. The result opens in an unsaved tab; Windows desktop capture has not yet been validated on a real machine. The system may keep the original capture.

P: pencil; B: brush; E: erase to transparency; G: contiguous fill; I: sample color; L: line. Strokes and shapes commit on release. Ctrl+Z undoes and Ctrl+Y redoes. Use **Image** to resize, rotate, flip or adjust colors. Compare adjustments with the original before accepting.

Ctrl+wheel zooms; hold Space and drag to pan. Ctrl+0 fits, Ctrl+1 shows actual size. Hide panels under **View**. Ctrl+V pastes into the current image. Ctrl+E exports without changing the working path.

**Edit → Preferences** controls theme, language (restart) and private mode. Optional local recovery is available on Linux only; it is disabled on Windows. Edit shortcuts under **Help**. Recovery omits history and unconfirmed previews.

Originals, older copies and clipboard history can survive export. Reopening an ordinary raster loses knowledge of weak areas. Never share recovery files. If desktop capture is unavailable, use your system screenshot tool and paste.

## Reduce a file's size

Choose **File → Save compressed copy** and set a maximum in kB (`1000 kB` is 1 MB). The copy keeps the original format and dimensions; the open file is not overwritten. JPEG and WebP reduce quality as needed. TIFF uses lossless compression. PNG tries lossless compression first, then asks before reducing its color palette, which may alter colors and transparency. BMP does not support compression. If the limit cannot be met, no file is saved; raise it or use **Image → Resize**.

JPEG and BMP replace transparency with white. This option does not verify redaction; use **Export safe copy** to share an image with sensitive information hidden.
