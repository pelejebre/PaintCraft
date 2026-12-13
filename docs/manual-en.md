# PaintCraft 0.1.0 · Quick guide

**Export a copy to share.** Ctrl+S may replace the open file.

1. Open with Ctrl+O, drop local files, or paste a screenshot with Ctrl+Shift+V. Ctrl+N creates a white or transparent image.
2. Drag with **C** to crop. Move the frame or resize its handles. Enter applies and Esc cancels. **V** selects a rectangle for copy, cut, deletion, adjustments or export. Ctrl+D clears it.
3. Use **A** for arrows, **R** for rectangles and **O** for ellipses. Hold Shift to constrain proportions. Toggle outline and fill independently. Left-click a swatch for ink; right-click for fill. Use Number to place consecutive markers.
4. Choose **T** and click to write on the image, or drag to size the box. Drag its border to move it and its handles to resize it. Change font, size, color, bold, italic or underline for the whole box in **Properties**. Enter adds a line. Choose **Apply**, press Ctrl+Enter or click elsewhere on the canvas to rasterize. Esc cancels. Once applied, text becomes pixels; Ctrl+Z undoes the entire insertion.
5. **K** replaces pixels with opaque color. Include a safety margin. **M** pixelates; **U** blurs. Neither protects secrets. Change intensity before confirming. Choose *Use selection* to start from an existing rectangle.
6. Choose **File → Export safe copy** (Ctrl+Shift+E). Keep black replacement of weak regions enabled. Review at actual size, then choose a separate PNG. Transparency becomes white. Safe clipboard copy follows the same process.

## Editing and navigation

**File → Capture screen** requests interactive capture through the Wayland portal or a desktop capture under X11. The result opens in an unsaved tab. The system may keep the original capture.

P: pencil; B: brush; E: erase to transparency; G: contiguous fill; I: sample color; L: line. Strokes and shapes commit on release. Ctrl+Z undoes and Ctrl+Y redoes. Use **Image** to resize, rotate, flip or adjust colors. Compare adjustments with the original before accepting.

Ctrl+wheel zooms; hold Space and drag to pan. Ctrl+0 fits, Ctrl+1 shows actual size. Hide panels under **View**. Ctrl+V pastes into the current image. Ctrl+E exports without changing the working path.

**Edit → Preferences** controls theme, language (restart), private mode and optional local recovery. Edit shortcuts under **Help**. Recovery omits history and unconfirmed previews.

Originals, older copies and clipboard history can survive export. Reopening an ordinary raster loses knowledge of weak areas. Never share recovery files. If desktop capture is unavailable, use your system screenshot tool and paste.
