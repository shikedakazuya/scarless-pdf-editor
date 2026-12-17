## 1.0.7
Release artifact metadata, source discovery and signing policy updates.

## 1.0.3

- Four English paper policies: Auto, Aggressive, Single paragraph, Conservative.
- Auto joins short wrapped lines unless structural evidence indicates a break.
- Per-document copy mode preference and mode-aware break review.

# 1.0.2

- Smart Copy: reconstruct same-baseline fragments without changing selection geometry; normalize whitespace; review dictionary-supported missing hyphens; protect patent labels.

# 1.0.1

- Correct GUI smoke test wheel zoom expectation to 2.24 (12% per notch); retain anchor assertion and runtime behavior.
- No changes to signing or notarization.

# 1.0.0

- Release version; preserve 0.4.69 editor behavior.
- Require Windows release signing configuration; auto-detect external windows-sign.json.
- Preserve Apple Developer ID signing, notarization and stapling.
- Unsigned development builds remain available.

# 0.4.69

Stamp opacity (default 80%, remembered), optional white removal, selected stamp opacity preview and undo, middle-click tab close. White removal rasterizes SVG only when explicitly enabled.

# 0.4.68

Compact application menu, independent overlapping document tabs with document list and drag reorder, contextual object controls. Existing zoom and PDF engine unchanged.

# 0.4.67

Cursor/viewport anchored zoom in single and continuous layouts; native pinch support; cached raster preview with 130 ms deferred redraw. Inline text editing retains immediate rendering.

# 0.4.66

Correct GUI smoke test to expect preserved SVG templates rather than PNG; verify original SVG bytes and viewport separately. No application behavior changed.

# 0.4.65

Unified handwriting and license catalog branches; applied verified 0.4.64 native text patch. Retained dev launchers, signed PDF protection, SVG and raster compression, shared source archive and offline license catalog.

## v1.0.4
- Smart Figure Copy: Auto appearance comparison, Native PDF, Editable SVG and Raster engines with icon buttons. Native PDF preserves source artwork as a single object; individual source element deletion remains available in Editable SVG.

## 1.0.5
- Native PDF: select and delete text spans and isolated vector/image objects without SVG conversion or white overlays. Undo restores native edits.
- Native object removal uses type-specific PDF redaction; overlapping complex artwork remains grouped. Native original-object movement, isolated preview, and keep-only for individual native objects are not supported yet. SVG retains its existing editing features.

## 1.0.7
Build Manager layout and signing policy; editor behavior unchanged from 1.0.5.
