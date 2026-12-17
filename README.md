## v0.4.68 unified release

Use the existing formal or development build launchers. Formal builds generate a shared application source ZIP and platform-specific license JSON. See SOURCE_BUILD_GUIDE.md for the current workflow, superseding historical source packaging instructions.

# Scarless PDF Editor v0.4.58

## v0.4.51 — Qt updater

The independent Windows installation progress window now uses PySide6. Update notifications, progress and failure explanations are English-only. Failure diagnostics are retained in `result.txt`; rollback behavior is unchanged. See `UPDATE_QT_VALIDATION.md`.

## v0.4.45 — Update experience and developer profile

Windows updates now show a separate progress window before the editor closes. Installed PDF associations and shortcuts use a stable launcher that waits for the update lock. The same installation routes shell PDF opens to its existing editor process. Update Now asks permission to close all documents and preflights save/discard decisions before closing windows. Skip this version suppresses only that release; the badge and manual checks remain. Release Manager uses PySide6, selectable Config.ini profiles and native OS credential storage. See UPDATE_EXPERIENCE_TEST.md.

## v0.4.43 — Windows installer update

Per-user NSIS setup now probes the installed GUI before committing. Installed-app updates use silent setup, preserve registration and restart only on request. See INSTALLER_VALIDATION.md.

## v0.4.42 — Windows update validation

Version-only update candidate for testing v0.4.41 startup notification, update badge and startup recovery. No editor or updater behavior changed. See `UPDATE_VALIDATION.md`.

## v0.4.41 — Update notifications and portable startup recovery

Each launch checks for updates asynchronously by default. A new release opens a dialog and shows a download-arrow badge at the right of the main toolbar. Suppress startup dialogs without disabling automatic checks; click the badge or Help > Check for updates to review a release. Preferences can restore startup dialogs. Store builds remain managed by the Store.

Windows portable builds now require a frozen startup probe before packaging. The v0.4.41 updater retains previous binaries until the new editor acknowledges GUI startup, with rollback on failure. Install v0.4.41 manually before testing the new updater. Windows Installer and macOS startup recovery are not included.

## v0.4.40 — Developer release automation

Release Manager can now upload signed packages directly to Cloudflare R2, verify the public download, and publish or disable the feed. See `R2_PUBLISH_SETUP.md`. Editor features and the existing verification key are unchanged.

## v0.4.39 — Restore the original logo; Windows update test candidate

For Windows update testing, see `WINDOWS_UPDATE_TEST.md` and run `Release_Manager_Windows.bat` after building. The sponsor attribution remains in About. The main toolbar uses the original logo without a caption. The existing update public key and storage layout are unchanged.

## v0.4.38 — Update infrastructure and sponsorship

Copyright Kazuya Ikeda (AGPL-3.0-only). Founding sponsor: Bayspair. Signed update feed with explicit consent. See `UPDATE_GUIDE.md`, `COPYRIGHT.md`, and `PRIVACY.md`. Configure the update public key before the first public build. Existing internal file names and storage identities are retained for compatibility.

## v0.4.37 — Cross-platform background tests and macOS launch permissions
- Test opaque and translucent backgrounds in glyph-free regions and compare automatic backgrounds against independently rendered text; no changes to production rendering or save verification.
- Source ZIP carries executable permission (0755) on all macOS `.command` scripts. Extract with Archive Utility and double-click `Build_Mac.command`; if an extractor strips permissions, `bash Build_Mac.command` works without chmod. Gatekeeper approval, if requested, is separate.

## v0.4.36 — Reusable signatures and viewport preservation
- Select a placed image/signature and use **Save as signature…**. The original embedded image and transparency are saved locally as a reusable PNG; no source file is required. Use **Saved signatures** or the saved signature/stamp toolbar icon, then drag a placement rectangle. Existing templates remain available.
- Preserve the viewport during image and signature dialogs, placement and object selection/movement; refresh page handles invalidated by allocating image resources. Applies to continuous and spread layouts. These are graphical signatures, not certificate signatures.

## v0.4.35 — Save verification cache fix
- Clear MuPDF image rendering caches before both sides of the exact save verification, and after stamp relocation. This prevents stale image resampling from incorrectly blocking saves. Exact page geometry, raster hash and text checks remain mandatory. Failed saves retain the open document and original file.

## v0.4.34 — Figure tool clarity and web links
- Distinct icon buttons for Select, Crop, Rectangle, Ellipse and Arrow; selection is the default and drawing returns to Select. Small text labels take priority on exact clicks; box containment has a two-screen-pixel allowance.
- In View, Select and Smart Select, click HTTP(S) PDF links or recognized single-word web URLs; dragging still selects text. Right-click offers Open link in browser and Copy link address. Non-web protocols are not launched.
- Open source in Figure Copy opens a DOI/PMID or entered web URL in the browser. Vector clipboard formats are unchanged.

## v0.4.33 — Interactive Smart Figure Copy
- Click or drag a box directly on the figure; choose overlap or containment, add with Shift/Ctrl, remove, keep only, invert, or select by element type. Delete and Undo work while the preview or list has focus.
- Crop to box, trim visible whitespace with padding, add labels, rectangles, ellipses and arrows. Standalone letter labels can be selected as candidates; automatic panel splitting is not included.
- Citation preferences persist templates, fonts, size, color, emphasis and footer alignment. DOI and title lookup use Crossref; PMID uses PubMed, then Crossref when a DOI is available. Only the search input is transmitted. Title results require user confirmation.
- Copy or save with a citation footer; existing SVG/PDF/bitmap clipboard formats are unchanged. Bounds selection is approximate; clipped glyphs and resources may remain, so figure crop is not secure redaction.

## v0.4.32 — Contiguous repeated text editing

- Fix the exact v0.4.31 smoke-test failure: an unchanged prefix and appended suffix could be separated by unrelated text in PDF extraction. Replace ordinary Base-14 runs as one text object when the prefix metrics match; retain the conservative prefix path for other fonts. Protect intact, non-overlapping trailing added-text streams through redaction. Existing safety checks and GUI assertions remain in place.

## v0.4.31 — Inline editing viewport stability

- Preserve the viewport across inline editor geometry changes, commit and cancel, including pending Qt layout requests and page tracking. Reuse original unembedded PDF standard fonts for ASCII replacements. The GUI regression retains all original checks and reports the failing condition separately.

## v0.4.30 — All tools retain the reading layout / Smart Figure Copy preview

- Region tools, objects, stamps and marks use the active page in continuous and spread layouts, rather than forcing Single Page. Drawing, moving, resizing and deleting an object repaint the affected page. Explicit crop changes page geometry and may refit the layout.
- Select **Edit → Smart Figure Copy (preview)** (or **Figure…** in the copy ribbon), then drag around the figure. In the independent dialog, select drawing elements from the list, isolate them, remove/undo, and place text labels. The original PDF is unchanged. Save SVG, PDF or PNG, or copy multiple clipboard formats. SVG preserves vector paths and outlined source glyphs; raster panels stay raster. PowerPoint clipboard acceptance is unverified; Save SVG → Insert Picture is the fallback.
- A DOI candidate is read from metadata and the first page. Confirm the DOI and click Fetch citation to request metadata from Crossref; only the DOI is sent. The formatted citation can be edited, copied, or placed as a label. No automatic upload of the source PDF.
- Experimental: objects are SVG paint elements and grouped glyphs, not reconstructed scientific chart objects. Direct visual object picking, panel grouping, automatic title matching, advanced annotation tools and native PowerPoint vector paste are not verified/implemented. Crop clipping may retain non-visible drawing data. This is not a secure redaction tool. PDF annotations are not copied into the initial SVG extraction.

## v0.4.29 — Inline text editing without layout changes

Direct Edit and Add Text now work on the active page in continuous and spread layouts. Ctrl-click in Smart Select opens a temporary inline editor without changing tools. Applying or cancelling repaints only the edited page; zoom, layout and scroll remain intact. Explicit zoom/Fit during a draft retains the draft.


## v0.4.28 — Native movement and stable workspace switching

- Native movement validates against an exact document snapshot instead of importing the page into a different PDF.
- Keep layout, zoom and scrollbar position when switching View / Edit; native movement is available in continuous and spread layouts. Explicit inline text editing and other single-page-only tools can still change the layout.

## v0.4.27 — Display quality and customizable controls

- Smart Copy mode has a prominent label beside the dropdown. The brand logo has more whitespace. View / Edit is now a segmented switch in the bottom navigation bar, with cool blue / warm beige workspace colors; initial View + Continuous is unchanged.
- File > Preferences > Display quality: Standard (1x), High (2x, default), Ultra (3x). Render at the chosen sampling factor relative to physical display pixels and smooth-scale to the display size, with a memory-oriented 24-million-pixel sampling budget on ordinary pages. On extremely large or highly zoomed pages the extra sampling is reduced. Document scale and PDF geometry do not change; output PDFs are unaffected. Applies to fit, zoom and continuous/spread pages. Actual visible detail depends on the display and source PDF.
- File > Controls & Shortcuts (F1), or Customize at the bottom: customize modifier combinations for added text, image/shape/stamp (single-page tools), native text edit, native unit/partial movement, pan, zoom and horizontal scroll. Pan supports middle-button or modified left-button drag. Existing modifier preference migrates; ambiguous bindings are rejected. Ordinary text selection and unmodified floating-text drag remain fixed. Settings persist across restarts.
- Core and sizing tests passed; native GUI and installer builds still require platform testing.

## v0.4.26 — Workspace, comments, movable text, preferences

- Fresh launch and every newly opened document: View workspace, Continuous page layout. Use the View / Edit selector in the lower header; existing text edits, native text moves, and underlying-content removal require Edit. Tabs keep their own workspace. The page-layout preference is independent, but some tools still use the single-page editor; switch back to View to resume continuous reading.
- Empty workspace: click the muted **Open or drop a PDF here** text to open files, or drag PDFs onto it.
- Add text: click and type, click outside to commit; a blank draft disappears. Ctrl (Command on Mac) + left drag moves new text and its background together. Ctrl-click selects it, arrow keys nudge it, Delete removes it. This applies to text added by this release with an intact Bayspair content-stream group, not earlier text or externally rewritten streams. New text is normal searchable PDF content. Movement is limited to upright pages with unchanged geometry. Double-click re-edit of a grouped added text box is not yet supported.
- Comment: click the note icon and then the page to add a standard PDF sticky note; click an existing note using the same tool to edit, or use Manage annotations / Erase to remove. Comments can be added in continuous layout.
- Help > Preferences: choose initial workspace, layout, and English / Japanese. Language takes effect on restart. Japanese covers main menus, actions, empty screen, and the new preference/guide screens; legacy dialogs and status messages are not fully translated.
- Help > Controls & Shortcuts (F1): keyboard shortcut recording, duplicate/prefix conflict checks, reset, mouse guide with pictograms, Ctrl/Alt (Command/Option on Mac) added-text movement modifier. Other mouse gestures remain fixed.
- Windows setup uses the same per-user install location and preserves existing preferences and templates during an in-place upgrade. Initial installer language is passed to the application; portable mode defaults to English with its own settings. Added explicit Windows Open with registration, without forcing default association. Use Help > Set default PDF app to open Windows default-app settings. Installer path: `%LOCALAPPDATA%\Bayspair\PDF Editor\app\Bayspair PDF Editor.exe`.
- Build cleans installer and portable staging folders after successful packaging. Auto-download of updates is not implemented. Native GUI, NSIS compilation and Windows/macOS build require target-platform verification.

## v0.4.25 — Icon refinement

Gray symbol reduced to 75% of the original v0.4.23 size (uniform scaling). All other artwork and application functions are unchanged.

## v0.4.24 — icon refinement

Reduced the gray Bayspair symbol by 15% uniformly; all other artwork and application functions are unchanged.

## v0.4.23 — document icon, text backgrounds and shapes

- Uses original Bayspair curve paths in a red PDF document icon; toolbar brand is unchanged.
- Unsupported direct text edits show a nonmodal status message; no draft for invisible text.
- Add text: Background button enables colored fill and opacity behind new selectable text. Optional minimum width/height allow covering a longer old line. Background follows at least the initial text extent and is page content, not a movable text-box object.
- Rectangle and ellipse: drag a region, choose fill, outline, width and shared opacity via Fill / outline. Select and move, freely resize, nudge or delete as PDF annotations. Default white fill, no outline. Visual covering does not remove original content.


## v0.4.22 — Safe save and continuous markup

- Regular Save avoids merging PDF objects and verifies page geometry, rendered pixels and extracted text before atomic replacement. Failed verification leaves the previous destination intact. Direct text editing rejects changes to unrelated glyphs or graphics.
- Continuous and spread reading remain active for text markup and erasing. Annotation changes repaint only the affected page without resetting scroll position.

## v0.4.21 — Smart Copy Qt smoke test lifetime fix

- Keep the ExtraSelection wrappers alive while inspecting their QTextCursor and format in the GUI smoke test. Verify both Unicode-offset highlights and repeated preview rebuilding. No GUI checks are bypassed. Application behavior and installer logic are unchanged.

## v0.4.20 — Qt API name collision fix

- Page reordering now uses `move_page`, leaving QWidget.move intact for detached windows. Renamed application-specific render, scroll, actions and find members to avoid Qt API collisions. Static regression guard and target Qt smoke checks cover these names and page reordering.

## v0.4.19 — Windows installer path comparison fix

- Installer tests compare actual file identity rather than path spelling, including Windows 8.3 TEMP paths. The installer and signing implementation are unchanged.

## v0.4.18 — Windows build regression fixes

- Explicit UTF-8 for source-reading tests, independent of the Windows ANSI code page.
- Native move validates exact font/style/glyph counts with unrounded geometry (0.002 pt tolerance); existing raster verification and rollback remain in place.
- Embedded-font regression uses a generated TrueType fixture, not the first installed system font. No tests are bypassed.

## v0.4.17 — Windows installer and optional Authenticode

- Install NSIS 3.x once (`winget install -e --id NSIS.NSIS`), then run the usual `Build_Windows.bat`. It builds Setup.exe, Portable.zip and the application source archive under the versioned release-candidate folder. Set `BAYSPAIR_MAKENSIS` to the compiler path if needed.
- The bilingual installer uses a fixed per-user path `%LOCALAPPDATA%\Bayspair\PDF Editor` without elevation. Start menu entry, optional desktop shortcut and Open With registration; never changes the default PDF application.
- Upgrades replace only the managed application payload; normal settings, stamps and OCR packs are preserved. Uninstall via Windows Settings; optional app-data removal defaults to No (also preserved in silent mode). Keep documents outside managed program/data folders. The previous manual installation in a different directory is not automatically migrated or deleted.
- Optional signing hook signs and verifies the application EXE, NSIS uninstaller and installer before packaging. See `WINDOWS_SIGNING.md`. Without configuration, builds remain unsigned internal candidates. Native installer execution and real signing are not yet verified.

## v0.4.16 — Website, reading layout and editable stamps

Click the logo to open bayspair.com in the default browser. Three icon buttons replace the reading layout dropdown. In Smart Select, Image or Stamp mode, click an existing Bayspair image stamp to enter Move / resize image mode and drag immediately. Arrow keys nudge by 1 pt (Shift: 5 pt); right-click for size/position or deletion. Existing flattened images are not editable stamp objects.

## v0.4.15 — Toolbar icon compatibility and full Smart Copy labels

Toolbar and sidebar buttons now use bundled 1x/2x PNG versions of the original SVG artwork, independent of the Qt SVG icon engine. Smart Copy sizes its selector and popup to the longest label. OCR and other behavior are unchanged.

## v0.4.14 — IME input and persistent text movement

- Native Qt input method events are preserved in Direct edit and Add text; preedit defers font/style changes, and Enter/Escape during composition do not trigger application apply/cancel. Click-away requests an IME commit before saving the draft.
- Smart Select: Shift+click selects a complete style run into a floating movement frame. Release Shift and drag the frame freely. Ctrl/Cmd+Shift+click floats a previously selected contiguous fragment. Click elsewhere or Esc to leave movement. The original text stays in the PDF until a successful drop; the frame is a preview.
- Delete/Backspace or the context menu/ribbon Delete text removes the selected native text in Move text or floating Smart Select. Undo restores it. Other glyphs are validated before committing; ambiguous overlaps, invisible text and intersecting links are refused. This is not secure redaction.
- Non-GUI: 99 tests passed. Synthetic Qt IME and modifier-free follow-up drag/delete tests added but not run; actual macOS/Windows IME and native builds remain unverified.

## v0.4.12 — Fix tab-detach build smoke test

- Renamed the font-size spinbox from `self.size` to `self.font_size_spin` so Qt’s `QWidget.size()` method works when detaching tabs. The PDF and its page, zoom, dirty state and undo history remain the same document object.
- Added a static regression check and clearer target-platform GUI assertions. GUI and native packaging still require verification on the target OS.

## v0.4.11 — Modifier-based Smart Select and compact page controls

- Smart Select: ordinary drag selects text; Shift+drag moves the clicked PDF style run; Ctrl/Cmd+click edits that run, or adds text in a blank area. Select a contiguous fragment first, then Ctrl/Cmd+Shift+drag inside it to move only that fragment. The native movement engine retains the original font and glyph positions; unsupported structures remain unchanged.
- Read/Select and Smart Select no longer use double/triple-click shortcuts. Dedicated Direct edit / Add text use a single click.
- Rotate left/right are in the main toolbar. Six sidebar page actions (Insert PDF, Blank, Move up, Move down, Extract, Delete) use 18px icon buttons in one compact row with tooltips. Narrow panels can use toolbar overflow. The Pages menu retains all actions.
- White tab strip, including unused space; preserve the 1px #E0E0E0 header divider.
- 95 non-GUI tests passed. Qt smoke test updated but not executed; native GUI and builds remain unverified.

## v0.4.10 — White header and faster native text movement

- White header, ribbon group and scroll viewport backgrounds; a separate 1 logical px neutral-gray divider below the header. Active tools and document tabs retain the blue accent.
- Smart Select and alignment accept a contiguous portion of one text style run. Native movement now identifies text-show operators using one disposable color-coded probe, then splits supported original one- or two-byte glyph strings and adjusts PDF text positioning without replacing fonts or changing the original character codes. The candidate is checked against the original glyph geometry and rendering outside the affected areas before committing. Unsupported structures (including Form XObjects, mixed-style selections, ambiguous encodings and vertical text) remain unchanged. Expected unsupported moves are reported non-modally in the status bar. Successful moves refresh the current page thumbnail only.
- Non-GUI regression suite: 91 tests passed, including a partial word, kerning array and Japanese CID text. Qt runtime and OS binaries remain untested in this environment. The reported paper itself was not available for reproduction.

## v0.4.9 — Compact header, click gestures, editable form marks

- A 64 logical-pixel header spans the original wordmark across the 32 px toolbar and 32 px context row. The leftmost lower-row button toggles page thumbnails. Overflow arrows scroll the context row; menus retain access to every action.
- Compact right-aligned tabs expand their label on hover. Dirty tabs keep an asterisk. Existing detach-to-window behavior is retained.
- Read / Select and Smart Select: drag to select, double-click unselected text to select a word, triple-click to select a visual line. Japanese selection uses script runs, not morphological analysis.
- Smart Select: double-click a selected region to enter move mode; hold the second click and drag to move, or double-click again / third click to edit. Blank-area double-click still adds text. Native move requires a full, independently movable PDF text run; incomplete/mixed-font selections are not moved or regenerated. Inline edit remains limited to a single font run. The dedicated Move text mode can select a complete run.
- Check and X tools: clicking an existing check or X selects it instead of inserting another. Drag to move, arrow keys to nudge (1 PDF pt; Shift = 5 pt), Delete to remove. Undo restores edits. Right-click selects/deletes markup; the selected-text submenu lists overlapping text markups. Text-bound markups are not freely moved in this version.
- GUI smoke tests were updated but not run in the development environment (PySide6 unavailable); native builds and actual hover/multi-click behavior remain to be verified. 88 non-GUI tests passed.

## v0.4.8 — context ribbon, confidential export, citation review

- The permanent right-side Properties pane is replaced by a horizontal, scrollable ribbon under the main toolbar. The active mode determines which controls appear. Read/Select shows Smart Copy; active inline edits show font, size, color, Apply and Cancel; mark tools show annotation controls; Move/Align and image tools show geometry controls. Earlier descriptions of the right pane below refer to earlier releases.
- **Black mask** creates an opaque, reversible rectangle annotation. Drag over the entire sensitive area. Erase / Undo removes it. Ordinary Save preserves the original underlying data and warns when masks exist. Do not distribute the working PDF as a sanitized copy.
- **File > Confidential export** (also available in the mask ribbon) writes a separate, newly created image-only PDF. Select DPI (300 default). Every visible page is rendered; the masks are additionally applied to the final RGB pixels. No original PDF objects, attachments, metadata, selectable text, hyperlinks, forms or interactive annotations are copied. The original document and undo history remain intact. Inspect the result for any sensitive pixels outside the selected masks. The existing Remove underlying content tool instead modifies the PDF content directly; it is not the same whole-document sanitization procedure.
- **Smart copy preview > Review citation candidates** lists bracketed numeric references and recognized superscript numbers (Unicode or PDF superscript-span flags). No candidate is removed unless explicitly checked. Scientific notation and ambiguous numeric parentheses can still be candidates; check context. Regular Ctrl+C is unchanged. Author/year citations are not detected.
- 81 non-GUI unit tests passed. Qt runtime, Windows/macOS binary builds and public-release corresponding-source/signing review are still outstanding.

Windows / macOS 向けのローカル PDF エディタ（Python / PySide6 / PyMuPDF）。

## インストール

ZIP を展開し、ローカルディスクにフォルダを保存してください。Python 3.11〜3.13 を推奨します。初回のみ pip で依存ライブラリを取得するためインターネットが必要です。

- Windows: `Install_Windows.bat` を実行 → `Launch_Windows.bat` で起動。起動エラーの調査は `Debug_Windows.bat`。
- Mac: `Install_Mac.command` → `Launch_Mac.command`。標準のアーカイブユーティリティで展開すれば実行権限付きです。権限が失われた場合も `bash Install_Mac.command`、`bash Launch_Mac.command` で実行できます。
- 仮想環境 `.venv` はアプリフォルダ内に作成。削除すれば再構築できます。

## 基本操作

- Open で PDF を開く。中央のビューでページを確認。Fit で画面に合わせる。ページ番号欄、Next / Previous で移動。
- 左側のページ一覧をドラッグして並べ替え、Ctrl / Shift（Mac は通常の Qt 複数選択操作）で複数ページを選択。Insert PDF は現在のページの直後に挿入。Extract は選択ページのみ新しい PDF に保存。Pages > Split all pages は全ページを分割。
- Add text: 右側に文字とサイズ・色を指定し、ページ上をドラッグして配置範囲を選択。日本語にも対応。
- Replace text: 同様の操作で範囲内の既存文字を除去し、新しい文字を配置。元フォントや段落の自動再現は行いません。背景図形は維持。文字が入らない場合は変更を取り消してエラーを表示します。
- Image / Sign: 範囲をドラッグし、PNG/JPEG/SVG を選択。Register image で署名画像・社印をローカル登録し、Insert saved image で再利用可能。画像による署名であり、証明書を使った電子署名ではありません。
- Redact: 範囲をドラッグして確認。PDFページ内の文字・対象画像領域・対象線画を除去して黒塗り。保存時に未参照オブジェクトを除去します。メタデータ・添付ファイル・別ページなどの文書全体の機密情報を自動検査する機能はありません。元ファイルやクラウドの版履歴は別です。
- Highlight / Rectangle / Comment: 範囲指定。Comment は右側にコメントを入力してから実行。
- Crop: ページ表示範囲をトリミング（範囲外のコンテンツを削除する機能ではありません）。
- Edit > Fill form: 現在ページの文字入力欄・選択欄を編集。
- Tools > Compare PDFs: 2文書を左右で比較し、抽出テキストの行差分も表示。ページ挿入による対応ページのずれは自動補正しません。
- Tools > Batch compress: 複数PDFを可逆最適化して指定フォルダに保存。画像の再圧縮は行いません。
- Tools > Export page as PNG: 現在ページの画像保存。
- Undo / Redo: 直近12編集分の文書スナップショット。Save as で別名保存。Save は元ファイルを更新。

## 動作・制約

PDFはメモリ上で編集し、保存時に一時ファイルを作って置換します。ネットワーク上への自動送信やAI通信はありません。登録画像と設定はOSのアプリデータ領域に保存されます。


## 検証

`python -m unittest -v test_engine test_text_layer test_image_objects`（インストールスクリプトでも実行）で PDF処理のテストを実行します。作成環境では PyMuPDF 1.26.7 / Python 3.13 でテストを実施。PySide6 の取得がネットワーク制限でできなかったため、GUIの起動・Windows/macOSの実機テストは未実施です。Python構文チェック済み。初版はソースコード配布で、exe / app のネイティブインストーラーではありません。

## v0.2.0: 文字選択・文字編集

- **Select / View**: 文字をドラッグすると青い選択範囲が表示されます。Ctrl+C (MacではCmd+C) でコピー。Edit > Area select は矩形で文字を抽出します（表のセル構造の完全な復元ではありません）。
- **右クリック**: Copy / Edit selected text / Highlight / Underline / Strikeout / Double strikeout / Squiggly。
- **Direct edit**: 文字列をクリック、または選択後に右クリックして Edit selected text。元のサイズ・色・ベースラインを取得します。文字列、サイズ、色、左右・中央揃え、水平・垂直オフセットを変更できます。空文字で削除できます。フォントは埋め込みフォントの再利用を試み、使用できなければ類似フォントへ切替。TTF/OTFファイルの手動指定も可能です。文字選択は1つのフォントラン内、横書きの直接編集のみ対応しています。段落の再組版や周辺の自動移動は行いません。
- **注釈**: ハイライト、下線、取り消し線、二重取り消し線、波線。文字を選択してボタンを押すか、ツールを選択してドラッグ。色と透明度は右側で設定。線幅は二重取り消し線（Ink）等で変更可能です。標準の文字注釈の線幅はPDF描画エンジンに従います。Manage annotationsから選択して変更・削除できます。二重取り消し線は標準Ink注釈で、2本の平行線を1つの注釈として保存します。
- **透明文字レイヤー**: 見えている文字がベクター図形または画像で、文字データが透明なPDFがあります。この場合、白背景であればDirect editのWhite coverオプションで表示上の置換ができます。背景図形や画像自体は残ります。機密情報を消す場合は別のRedact機能を使用してください。複雑な背景、隣の文字への重なり、罫線付近はUndoで確認しながら作業してください。
- **OCR / searchable PDF**: optional language packs, single or batch OCR, and searchable PDF saving. See v0.4.14 section below. / オプション言語パックと検索可能PDF保存。末尾のv0.4.14説明を参照。

### 検証・既知の制約

- `python -m unittest -v test_engine test_text_layer test_image_objects` : 19項目合格（開発環境では英語OCRも検証）。実機の言語データ未導入時はOCRテストはスキップします。
- 添付された実際の見積書: 全12ページの文字座標取得、1ページ目の透明文字を白マスク方式で置換・抽出・描画確認。添付された個人のPDFは配布ZIPに含めていません。
- PySide6が開発環境にないためGUI起動・操作、Windows/macOSでの実機確認は未実施。Python構文は検証済み。

## v0.3.0: Editable images / signatures / stamps

- Image / Sign: drag a placement rectangle and choose PNG, JPEG or SVG. The image fits the rectangle while retaining aspect ratio. PNG alpha is retained. SVG is rendered to a transparent PNG (long side 1800 pixels); vector paths are not preserved.
- Register image: enter a reusable template name. Manage templates shows thumbnails and allows register / rename / delete. Insert saved image: drag a rectangle and select a template. Deleting the template does not affect already placed images. The library uses the same OS app-data directory as v0.2.0.
- Move / resize image: click a placed image, drag its body to move, or drag any of its four corner handles to resize with the aspect ratio locked. Size / position (mm) permits numeric input, including unlocked resizing. Delete selected image or Delete/Backspace on the canvas removes the object.
- The placements use standard PDF Stamp annotations with a custom appearance, including a persistent identifier. They remain movable after saving and reopening in this application. They are printable. Existing PDF page-content images (including images burned into PDFs by v0.2.0) are not editable as these objects. Redact removes any intersecting Bayspair image object in full, rather than leaving it covering the redaction.
- The stamps are graphical images, not certificate-based digital signatures.

## Build (Windows / macOS)

### Windows

1. Unzip to a local folder. Install 64-bit Python 3.11-3.13 if necessary.
2. Install NSIS 3.x, then run `Build_Windows.bat`. It creates/uses `.venv`, installs PyInstaller and dependencies, runs all engine tests and a Qt smoke test, then builds the application.
3. Launch `dist/Bayspair PDF Editor/Bayspair PDF Editor.exe`. Do not separate the exe from its `_internal` directory.
4. Run the versioned Setup.exe in `release-candidate` for per-user installation, or use Portable.zip without installing. The default PDF app is not changed automatically.

### macOS

1. Run `Build_Mac.command` on the target Mac (use a native arm64 Python on Apple Silicon, or native x86_64 Python on Intel). Executable mode is preserved in the ZIP; if lost by extraction, use `bash Build_Mac.command`.
2. Copy `dist/Bayspair PDF Editor.app` to Applications. Finder PDF Open With is declared in Info.plist, and the app receives file-open events.
3. The build is locally ad-hoc signed, not notarized. It is intended for use on the machine where it was built.

The finished app contains Python and dependencies; no separate Python installation is required to run it after building. OCR needs optional language models (see v0.4.14 section below). The source install/launch scripts are also retained. Build on each target OS; no cross-compilation. Source package only: no exe/app binary is included. The new image engine passed all 19 regression tests (including the previous 11). Qt and native packaging cannot be tested in the current Linux environment because PySide6 is unavailable; the build scripts fail before packaging if the local smoke test fails. See TEST_RESULTS.txt. The custom stamp appearance was visually checked with both MuPDF and Poppler. PyMuPDF is AGPL/commercial licensed; confirm distribution terms before distributing closed-source builds outside your organization.

## v0.4.1: Toolbar / UI

- Main toolbar: original Bayspair wordmark, icon-only controls, grouped actions, native shortcut tooltips and active mode highlight. All text menus and existing side-panel controls are retained.
- 上部ツールバーに文字入り公式ロゴ、アイコン、ツールチップを追加。下線・波線・保存済み印影に直接アクセス可能。
- Native GUI smoke test checks toolbar assets, icon-only buttons, and active modes before packaging.

## v0.4.2 — Font fidelity and navigation

Direct edit prefers an embeddable original font, matching installed/registered fonts, and a serif/sans-aware fallback. Register TTF/OTF/TTC/OTC files in Tools > Manage fonts (portable storage: UserData/fonts); select a face in the edit dialog. Fonts are registered locally, not installed system-wide or bundled. Unchanged leading glyphs are preserved by default when formatting and placement are unchanged. Explicit font/placement overrides rewrite the selection. U+3000 is retained; wide synthetic spaces are restored where detectable. Original font availability, PDF layout and encoding can limit fidelity.

Ctrl-wheel (or Command-wheel on macOS) zooms about the pointer; middle-button drag pans without switching edit modes. Reinstall dependencies or rebuild to include fontTools. PDF engine tests: 29 passed on Linux. Qt smoke tests and native builds have not been executed here.

## v0.4.3 — Inline editing and Smart Copy

Click an existing horizontal text run in Direct edit, or click the page in Add text. Edit on the page, adjust size/color/font in Properties, and Apply (Enter for Direct edit; Ctrl/Cmd+Enter for Add text) or Cancel (Esc). Add text supports manual line breaks. PDF content is not changed until Apply or click-away commit. Qt previews are approximate; committed PDF glyph spacing and fonts may differ. Advanced text edit retains positioning/alignment options. Inline editing is limited to upright pages and single horizontal runs for Direct edit. Shift-wheel scrolls horizontally.

Smart Copy modes: Original, remove line breaks, replace breaks with spaces, English/paper (heuristic dehyphenation), Japanese/patent (remove gaps between Japanese characters), and mixed-language auto. Set the Ctrl/Cmd+C mode in Properties or choose Copy as... for one-off copying. Ctrl+Shift+C / Smart copy toolbar opens original and editable result previews. The PDF itself is unchanged. Hyphen joining can misclassify true compounds; multi-column reading order depends on PDF extraction, so select one column at a time.

44 non-GUI regression tests passed in this Linux environment. Native Qt smoke tests (including inline edits, Shift scrolling and copy) are included but not executed here because PySide6 is unavailable. Native binaries are not included; build on the target OS. See release checklist for distribution conditions.

## v0.4.4 — Installed fonts / text positioning

- Font: automatic opens searchable local TTF/OTF/TTC/OTC faces with style, embedding status and sample preview. Direct edit and Add text share this picker. Files registered in Tools → Manage fonts are referenced, not copied; old registered copies remain available for backwards compatibility.
- Editable embedding requires valid OS/2 fsType (installable/editable; no bitmap-only); unknown and conflicting flag combinations are excluded from re-embedding. No-subsetting fonts are kept intact. Explicit Preview/Print-only embedded OpenType/TrueType fonts detected on opening make the PDF read-only. This is a technical check, not an exhaustive review of each font EULA.
- Move / align text: select a visible, opaque, horizontal native text run on an upright page and drag; dashed box previews destination; the selected run is rewritten upon release. Existing text is removed; background graphics remain. Font replacement and spacing can differ. OCR/outline-only and vertical text are not supported for movement.
- Align to page: Left / Center / Right align a selected complete text run or movable image/stamp to page; change Margin (mm), initially 15 mm. Single object at a time; no cross-object group alignment, no paragraph reflow. Undo/Redo available.
- Portable mode never automatically copies installed or newly registered fonts. Custom font references must point to available files on the destination PC.

## v0.4.5 — Smart Select, document tabs, responsive Properties

- Smart Select is the default. Drag to select text and copy as before. Double-click native horizontal text to edit inline, or blank paper to add text. Stamps, widgets, links, images and OCR-only text are not treated as blank paper. Use the dedicated Add text mode to intentionally place text over an image or other content. Vector drawings are not semantically classified. Existing upright/single-run editing restrictions remain. Esc cancels an active edit or returns to Smart Select.
- Open/New and PDF file drops open separate tabs. Ctrl/Cmd+W closes the current tab; Ctrl+Tab and Ctrl+Shift+Tab cycle tabs. Save and Undo/Redo act on the active document. Page, zoom, mode, selection and scroll position are retained separately; a star denotes unsaved changes. Closing a dirty tab or quitting prompts for each document. Opening the same file selects its existing tab. Save As refuses a destination already open in another tab. Changing tabs commits an inline edit automatically (unless validation fails). Use Insert PDF for merging.
- Properties scrolls vertically and stacks groups of buttons/controls when narrow. Long font names are elided with the full name available in the tooltip. Horizontal scrolling is a fallback for extreme font scaling.
- 57 non-GUI tests passed on Linux. Expanded Qt smoke tests are included for Smart Select, document switching/undo/close and narrow properties; PySide6 is unavailable in this environment, so GUI and native build tests have not been executed.


## v0.4.6 — Blue theme, click-away editing, detachable tabs, read mode
- Clicking elsewhere in an editor window, switching tabs/pages, or opening another document commits the inline draft. Font, size, color, cover, Apply and Cancel controls are excluded; Esc cancels. Empty additions and unchanged direct edits are no-ops. Failed edits stay open for correction. Undo remains available after commit.
- Read / select has its own toolbar button and hides the Properties panel. Smart Select remains the startup default; read-mode double-click does not edit. Explicit editing actions remain available through menus.
- Drag a document tab outside the tab strip and release, or right-click it and choose Move tab to new window. The original document instance, undo history, dirty flag and view state move with it; no duplicate file is created. Fit zoom may recalculate for the new window. Opening an already open path selects its existing window. Dragging back to merge windows is not implemented.
- The UI and toolbar use Bayspair blue (#4472C4). Markup colors remain independent.
- English/paper and Smart auto now default common scientific split words such as pro-\ntein to protein. All detected hard line-end hyphens are yellow in the Smart Copy preview; click to select Join or Keep. Soft hyphens join automatically. Review choices are per copy, not a permanent dictionary. Enable Edit result manually to change arbitrary text; Reset choices restores review mode. Ordinary Ctrl+C uses the automatic defaults without opening a dialog. The source PDF is unchanged.
- Non-GUI tests passed in Linux. GUI smoke tests for click-away commit, reading mode, detached tabs and review highlighting are included but require Qt on the target system. Native packaging and public distribution compliance remain pending.

## v0.4.7 — Reading layouts, eraser and native text movement

- Read / Select: choose Single page, Continuous or Two pages in the bottom navigation. Continuous and spread render nearby pages at full size; text selection is page-local. Editing tools return to single-page mode.
- Erase annotation: click an existing markup or use Delete annotation here in the context menu. Undo restores it.
- Move / align text: change native PDF drawing commands instead of replacing the font. Unsupported shared drawing objects or Form XObjects are rejected without changes.
- Circle text: select text and press the circle icon (or select the tool and drag). Each visual line gets a fitted ellipse. Check mark: select the tick icon and click the desired point; use the size in mm and markup color/width/opacity. Both are standard editable annotations, not new body text.

## v0.4.14 — Optional OCR models and searchable PDF

Use the OCR toolbar action or Tools > OCR / searchable PDF. Choose language, current/selected/all pages and DPI. Optional tessdata_fast 4.1.0 models are downloaded only with consent, checked against pinned SHA-256 hashes and installed in application data (portable: UserData/ocr/tessdata). Existing system data is reused; local .traineddata import and removal are available in Tools > Manage OCR language packs. Manual imports are not checked against the official release hash. No document is uploaded. No separate Tesseract CLI is required if the packaged PyMuPDF OCR engine is functional.

Persistent OCR (default) appends only an invisible text layer without replacing existing artwork. Existing text pages are always skipped to avoid duplicate text. Save normally; one Undo reverses the OCR batch. Session-only OCR can also recognize pages with existing text. Cancellation takes effect between pages. Persistent OCR refuses reversible-black-mask pages. OCR-layer pages are conservatively blocked from native text edit/move operations; mixed text/image pages are skipped in persistent mode. English/Japanese/vertical Japanese models are optional and not bundled.

### Windows default PDF app
On launch, the managed installer edition offers to open Windows default app settings if it is not the current PDF handler. Registration is performed only on explicit request; Windows retains the user's default choice. The portable and Store editions and startup probes do not display the prompt.


macOS signed build: see MAC_BUILD_GUIDE.md.

### v0.4.57 UI
Color indicators show the next-operation color beneath the drawing/markup icons. Check, X and circle markup start in black. Hover over a check or X and press Delete/Backspace to erase it; Undo restores it. The Smart Copy ribbon now uses six mode icons and named Smart Copy / Smart Figure Copy buttons.

### v0.4.58 Smart Copy line structure

English / paper, Japanese / patent, and Smart auto infer wrapped lines, intentional line breaks, and paragraph boundaries from neighboring full-line geometry, including unselected lines. Click a blue line end in Original selection or use Review line breaks to override individual boundaries. Explicit Original / Remove line breaks / Line breaks to spaces retain their previous behavior. Duplicate PDF text is not removed. The geometry heuristic cannot guarantee recovery of the author's original document structure.

### v0.4.59
Photo to vector signature: Edit > Photo to vector signature… or Image templates > Photo to vector…. Import a photo of dark ink on white paper, drag to crop, adjust threshold, smoothing, speck area and color, and export transparent SVG or register as a reusable template. Generated signature SVG stays vector when placed in a PDF. Original photos are not saved in the template store. No HEIC or automatic perspective correction yet.

For corresponding-source publication with Web Toolkit v0.6, see SOURCE_BUILD_GUIDE.md. The app-source snapshot alone is not a complete corresponding-source archive.

## v0.4.60 — Signature registration and camera
See V460_SIGNATURE_CAMERA.md. Use the pen icon > Register; new signature templates are separate from stamps. Photo-to-vector supports webcam capture, optional horizontal flip and clipboard images. iPhone can be selected if macOS exposes it as a Continuity Camera video device. Native iPhone remote Take Photo sheet is not implemented.

## v0.4.61 — Button polish and local development builds

Root Run_Mac.command / Run_Windows.bat launch the development channel directly.
Build_Mac_Dev.command / Build_Windows_Dev.bat generate a local-only frozen application
at a fixed location in Project/dev-output. Close the development app before rebuilding.
The previous output is replaced only after a startup probe succeeds. The macOS build
uses ad-hoc signing and camera usage metadata, with a distinct bundle identifier;
no Developer ID or notarization is required. Permission may be requested again after
an ad-hoc rebuild. Development settings and application data are separate, and updates
and PDF default registration are disabled. Development output is not for publication.
Merge future project files into a stable development directory without replacing the
whole Project folder (preserve .venv and dev-output). Production builds and source
review still use the existing Build and Build_Source scripts.

## v0.4.62 — Signature orientation and one-time signing

- Camera preview and captured still share the 90-degree rotation and horizontal flip settings.
- The photo editor supports arbitrary clockwise rotation in 0.1-degree units, 90-degree shortcuts and reset. Rotate before cropping: orientation/crop/tracing parameter changes recreate the trace and clear manual element deletions. Ink color changes retain those deletions.
- Select independently connected ink elements in the vector preview (including their interior holes), delete, undo or restore all. Selected ink is blue only in the editor; the SVG uses the chosen ink color. The exported SVG is tightly bounded around remaining elements. Connected strokes are one element, not automatically split at crossings.
- Signature toolbar > Sign once > drag an area on a PDF > photo editor > Insert signature. No reusable template is registered. Existing Register and Signatures workflows are retained. Inserted signatures are editable vector annotations, not cryptographic signatures.
- The v0.4.61 absolute PyInstaller asset-path patch is integrated. Continue using the existing development folder and merge/overwrite source files without deleting `.venv` or user settings.

## v0.4.63 — Unified Handwriting / Sign

Click the signature pen in the main toolbar. Choose Registered, Open photo, Take photo, or Paste photo in the same editor. Existing templates go straight to placement. For new photos, edit the vector and select Insert only or Insert & register. Enter the template name when requested, then drag an area on the PDF. Registration happens only after successful insertion; Esc or changing tools/documents cancels pending placement. The existing template-management and standalone registration actions are retained.

## Build Manager 0.2 (1.0.7)
Install requirements.txt and requirements-build.txt in the manager environment. Run main.py, build_dev.py or build_app.py using that interpreter. Windows requires NSIS; macOS requires Apple Silicon and native tools. Outputs: dist/dev and dist/release-candidate; intermediates: build/. Signing requires project.json signing=true AND SCARLESS_SIGNING=1. Unsigned macOS builds use mandatory local ad-hoc signing only, no notarization. Publishing is separate. Legacy BAT/command instructions above are superseded. Native platform builds not verified in this environment.
