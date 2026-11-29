# AURELIA menu wordmark candidate
Original geometric lettering and hexagonal emblem, transparent 1024×256 canvas. CC0-1.0. No external fonts or images.

Preview: open wordmark.svg in a browser on navy #142334. This is asset artwork, not a game screenshot.

B handoff: optional for F2-MENU-001; do not delay the text-only menu. Rasterize using an available free SVG renderer, e.g. `cairosvg wordmark.svg -o AureliaWordmark.png`; run `python3 validate.py AureliaWordmark.png` (Pillow for PNG check). Copy PNG to android/Images/OtherIcons/AureliaWordmark.png in pinned upstream checkout via reproducible overlay. AndroidImagePacker packs PNG/JPG into game atlas with 2048 max dimensions, 8px duplicate padding. Ensure pack task actually runs and verify region OtherIcons/AureliaWordmark. Use ImageGetter.getImage with 4:1 aspect ratio, centered above columns; scale to available width, preserve callbacks and text fallback. No new texture page intentionally requested; measure actual packing. Rollback by omitting candidate and retaining text label. C alone verifies runtime and approves merge.

Source structural checks executed in JS; rasterization and Python test not executed here. No claim of Android compatibility or runtime acceptance.
