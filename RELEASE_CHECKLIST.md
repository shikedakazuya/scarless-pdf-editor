## v0.4.38 additional checks

- Confirm personal copyright and logo permission under the sponsorship agreement.
- Run all native update acceptance tests in UPDATE_GUIDE.md. Configure a persistent signing key before public build.
- Ensure Store package identity disables custom updates. MSIX packaging is a separate task.

## v0.4.37 additional checks
- [ ] Extract source ZIP with macOS Archive Utility and double-click Build_Mac.command without chmod.
- [ ] Run background tests with native macOS fonts; verify both opaque and translucent background and text.

## v0.4.36 additional checks
- [ ] Continuous/spread: insert image, save as signature, place saved signature, cancel chooser; retain zoom/scroll and page canvas.
- [ ] Verify reusable transparent PNG after source deletion and PDF reopen; templates remain after upgrade.

## v0.4.35 additional checks
- Insert a transparent signature, render thumbnails and zoom, move to a fractional position, save and reopen. Verify exact appearance and text; verify original destination remains unchanged if a real discrepancy is detected.
- Repeat on Windows/macOS; GUI and native build must be verified.

## v0.4.34 additional checks
- Check Figure tool icons, edge-label click and box selection, drawing returns to Select, and Undo.
- Check PDF URI/plain URL click vs drag and right-click in all layouts, plus citation Open source.
- Verify vector PowerPoint paste and native GUI/build.

## v0.4.33 additional checks
- Windows/macOS: verify direct click, rectangle overlap/containment, Shift/Ctrl multi-selection, Delete/Undo, crop, trim, annotation, citation style persistence and footer alignment.
- Verify PowerPoint vector paste for both unmodified and citation-footer figures; check mixed raster/vector content and rotated plots. Verify DOI, PMID and title lookup on a live network.
- GUI smoke and native build are required; do not interpret non-GUI tests as native validation.

## v0.4.32 additional checks

- Repeat inline edit after adding another text object, verify contiguous extraction, original prefix geometry, movable note, save/reopen and Undo.
- Run original Windows/macOS GUI smoke assertions without relaxing the text condition.

## v0.4.31 additional checks

- Confirm inline Return/Escape and viewport identity, page, zoom and scroll after a deferred GUI update in continuous and spread layouts.
- Confirm ordinary repeated edits of standard PDF fonts stay searchable across OSes.

## v0.4.30 additional checks

- [ ] Continuous/spread: draw, move, resize and delete shape/image/stamp on page 2 without replacing the view or changing zoom/scroll.
- [ ] Figure Copy: select region, remove/isolate/undo, add labels, export SVG/PDF/PNG; compare complex scientific figures, masks, clipping and raster panels.
- [ ] Verify actual Windows and Mac PowerPoint clipboard format, and SVG insertion.
- [ ] Verify DOI network lookup, no data sent before explicit lookup, and review citation accuracy.
- [ ] Complete GUI smoke test and native build; Figure Copy remains an experimental feature.

## v0.4.29 additional checks

Verify Ctrl-click on page 2 in continuous/spread layouts, cancel/apply, Add Text, explicit Direct Edit, unchanged scroll/zoom/tool, and live zoom during draft. Native GUI test must pass before packaging.

## v0.4.28 additional checks

- [ ] Confirm View / Edit switching preserves continuous, spread and single layout, zoom and scrolling on Windows and Mac.
- [ ] Confirm native text movement on Office-generated PDFs and Undo / Save / Reopen.

## v0.4.27 additional checks

- [ ] Confirm Standard / High / Ultra at fit, zoom-out, 100%, high DPI and rotated pages.
- [ ] Confirm selection, region placement and text editing stay aligned with rendered content.
- [ ] Confirm View / Edit theme and bottom switch, Customize, and File menu at small window widths.
- [ ] Confirm custom mouse combinations, conflict rejection, saved settings and Mac modifier display on target platforms.

## v0.4.26 additional release checks (target platform)

- Verify startup View + Continuous and independent tab workspace.
- Check View prevents native text edits and allows add text / comment / markup.
- Test Ctrl-drag and Alt-drag for added text, background, nudge, delete, Undo, save/reopen.
- Verify Preferences and keyboard shortcut dialog, conflict check and persistence.
- Verify fresh English/Japanese installation, in-place update preservation, default apps and Open with.
- Native GUI and installer builds are not verified in the headless development environment.

# Public distribution checklist (NOT completed)

Planned download page: https://scarlessediting.com/pdf/ (not deployed by this package).

1. Build natively on Windows x64 and macOS arm64 / x86_64 as applicable, using a fresh venv. Run engine and GUI smoke tests, then exercise the frozen binary on clean machines, including Japanese text editing, SVG/PNG stamps, copy/paste, rotation, undo, save/reopen, and optional OCR. Test portable settings on a writable local folder and confirm no registry writes by the app's settings code. Do not use a work PC to override organization controls.
2. Review current upstream security releases and choose exact dependency versions; retain BUILD_DEPENDENCIES.txt and BUILD_ENVIRONMENT.json for each architecture. Inspect the actual binary distribution including Python, Qt, PySide6, Shiboken, MuPDF/PyMuPDF and native dependencies, codecs, OCR and fonts. Retain all applicable license texts, copyright notices and attribution. Do not remove producer/copyright notices from outputs.
3. The Application Source ZIP is the original project source, NOT the complete corresponding source for the frozen binary. For each version, obtain the precise source used for all covered bundled components (including MuPDF and its bundled third-party code), required interface files, build configuration, installation scripts, modifications/patches and any other material required under the applicable licenses. Verify that the source corresponds to the actual binary, including Qt build configuration and PyInstaller bootloader where applicable. Keep exact source archives and provenance/checksums, not just links to latest upstream releases. Do not use the project-only ZIP as the only source download. Offer exact complete corresponding source from the same versioned page at no additional charge. Preserve access for as long as those binaries are offered. AGPL section 6(d): https://www.gnu.org/licenses/agpl-3.0.html ; https://www.gnu.org/licenses/gpl-faq.html
4. Review LGPL obligations if relying on LGPL options, including notices and replacement/relinking rights; no terms may prohibit exercise of licensed rights. Verify dependencies are mutually compatible under the selected license route. The preliminary notices are not a certification.
5. Code-sign Windows releases with the company's signing identity and notarize macOS with Developer ID for public release; current build is unsigned on Windows, ad-hoc signed only on macOS. Test final signed packages and create new SHA256 checksums. Do not instruct users to bypass organization security or Gatekeeper policies.
6. Publish the signed binaries, checksums and complete corresponding source on the Scarless Editing site. Confirm the About/Download URL works; publish version and changelog. The v0.4.38 app performs optional background update checks with the signed manifest; no document uploads. No server or GitHub publishing has been performed.
7. Keep previous releases and their matching source together. The release-candidate folder is local staging, not an approved public release.

### v0.4.4
- Verify font picker and drag/align smoke tests on Windows and macOS. Confirm exact system font matching and TTC face behavior on each OS. Check fsType + applicable font EULA; never bundle system/custom fonts.
- Verify read-only documents cannot be mutated through normal UI; validate fonts whose embedded data lack flags separately.
- Verify actual signing-service rendering using a synthetic PDF; no DocuSign integration or guarantee of identical rendering.

### v0.4.5
- Test the new Smart Select default, native text and blank double-click, blocked image/stamp hits, drag selection, tab switching while editing, close/save prompts, simultaneous document undo isolation and narrow Properties at actual Windows/macOS DPI settings.
- Verify opening multiple PDFs from Explorer/Finder and command line. A separate OS process may still be launched when opening files from Explorer; cross-process single-instance IPC is not implemented.

### v0.4.6
- [ ] On Windows and macOS, verify click-away commit, formatting-control exclusion, Escape, and Undo.
- [ ] Verify read button hides Properties, detaching tabs by mouse and context menu, dirty-state transfer, and closing windows independently.
- [ ] Verify Smart Copy candidate highlights and Join/Keep menu including Unicode text and manual result editing.
- [ ] Existing release compliance and signing checks remain outstanding.

### v0.4.7
- Verify continuous / two-page reading and page-specific selection on both target OSes.
- Verify native text move for Word/PowerPoint exports and safe rejection of unsupported drawing objects.
- Verify circle/check mark appearance, color, eraser, undo, and re-open in a second PDF viewer.

### v0.4.8
- [ ] On Windows/macOS verify context ribbon visibility, scrolling at high DPI and live inline font controls.
- [ ] Verify mask drag, eraser, normal-save warning, export cancellation, DPI selection, and fresh image-only output in a separate viewer.
- [ ] Verify citation review checkbox behavior and hyphen review after citation removal.
- [ ] Complete release licensing, corresponding-source collection and signing before public distribution.

### v0.4.9

- [x] Non-GUI regression suite (88 tests).
- [ ] Windows/macOS: compact header, no clipped controls, sidebar toggle, tab hover and detach, double/third-click selection, mark dragging/nudging/deletion.
- [ ] Native binary build, signing and corresponding-source review.

### v0.4.10
- [x] Non-GUI regression suite (91 tests).
- [ ] GUI: white group/viewport backgrounds and 1px divider on Windows/macOS at different DPI settings.
- [ ] Verify partial native text drag/align, nonmodal unsupported move feedback and current-thumbnail refresh with real paper PDFs.
- [ ] Native binaries, code signing and corresponding-source review.

### v0.4.11
- [x] Non-GUI regression suite (95 tests).
- [ ] GUI: modifier gestures, full-run vs partial movement, inline edit, no multi-click shortcuts.
- [ ] GUI: rotate actions in main toolbar, compact page toolbar and overflow, tab strip white at different DPI settings.
- [ ] Native binaries, code signing and corresponding-source review.

### v0.4.12
- [ ] Target OS: rerun GUI smoke test including tab detachment, font size control and state transfer.
- [ ] Native build and release audit.

- [x] Non-GUI regression suite (96 tests).

### v0.4.14
- [x] Non-GUI regression suite (99 tests).
- [ ] Native GUI smoke test: synthetic IME events in both editors, Shift-click latch and plain drag, delete/undo, tab detachment.
- [ ] Real Japanese IME on macOS/Windows: candidate display, Enter/Esc during conversion, click-away commit, font change.
- [ ] Native build and release audit.

### v0.4.14 OCR release checks
- On clean Windows and macOS without external Tesseract, install official models via the optional download dialog; verify pinned hashes, TLS/network handling, cancellation, offline reuse, and OCR after freezing. Test Japanese vertical models and realistic mixed-language scans. Verify portable language data survives relocation. Verify saved text layer and visual parity. Check upstream OCR engine and model notices; do not distribute downloaded models in the main app archive.

### v0.4.15 toolbar regression checks
- [ ] Verify toolbar and sidebar PNG icons in frozen Windows and macOS builds (including high DPI).
- [ ] Verify all Smart Copy labels remain fully visible in selector and popup.

### v0.4.16
- Verify logo opens the default browser and the three layout icons reflect the actual layout.
- Select a previously saved stamp in Smart Select and Stamp modes; drag, resize, nudge, delete and Undo.

### v0.4.17 — Windows installer and signing
- [ ] Compile NSIS on Windows with actual frozen app; test unsigned and signed builds (verify the extracted uninstaller too).
- [ ] On clean standard-user Windows, test both languages, optional components, opening PDF paths with spaces/Japanese, Settings uninstall, and upgrade while preserving stamps/settings/OCR. Test removal with keep/delete data, silent uninstall, and locked app protection. Confirm unrelated PDFs and other apps/associations remain untouched.
- [ ] Test rollback after interruption and legacy manual installation coexistence. The previous manual installation is not migrated automatically.
- [ ] Obtain approved Public Trust signing identity, configure external command file, sign with timestamp, verify app/setup/uninstaller and final packages. Review unsigned third-party components. Complete corresponding-source requirements before external release.

### v0.4.18 - Windows build regression fixes

- [x] Source-reading tests explicitly use UTF-8, not the platform ANSI code page.
- [x] Deterministic embedded TrueType fixture and rounding-boundary regression.
- [x] Previously failing local Noto Serif Display Regular, Open Sans Bold, and Roboto Bold moves pass on Linux.
- [x] Full non-GUI regression suite: 119 tests passed using PyMuPDF 1.26.7 and pypdf 5.9.0.
- [ ] Windows Japanese-locale build, GUI smoke test, NSIS compilation, install/uninstall on actual Windows.

### v0.4.19 - Installer path identity
- [x] Installer output and signing target tests compare actual file identity, including alternate path spelling.
- [ ] Windows 8.3 TEMP path, native GUI smoke and NSIS build on Windows.

### v0.4.20 - Qt API name collisions
- [x] Rename application helpers that shadow Qt methods. Static regression guard.
- [ ] Run expanded Qt smoke tests (window detach, page reordering, actual Qt API collision check), Windows installer compilation and install/uninstall on target.

### v0.4.21 - Qt ExtraSelection lifetime in smoke test
- [x] Retain owning wrappers, verify both highlighted words and rebuild/clear preview.
- [ ] Execute GUI smoke test and NSIS build on Windows; PySide6 is unavailable in the Linux development environment.

### v0.4.22 — verified save and continuous annotations

- [ ] Windows/macOS GUI smoke test: continuous markup, erase and scroll coordinates.
- [ ] Reopen edited complex Japanese Type 3 PDFs in independent viewers.
- [ ] Verify native Windows installer and macOS build.

### v0.4.23 — text backgrounds and shapes
- [ ] Verify native Windows/macOS direct-edit refusal, background color dialog, shape selection/resizing/nudging/delete, and refreshed desktop/file-association icon.
- [ ] Confirm saved files in an independent PDF viewer and re-open after save.
