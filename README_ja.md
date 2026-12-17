## v1.0.1 — 正式リリース用ビルド

Windows: `Build_Windows.bat` は署名設定必須です。`%USERPROFILE%/ScarlessSigning/windows-sign.json` を用意してください（WINDOWS_SIGNING.md参照）。Mac: `Build_Mac.command` は既存の Developer ID と Scarless Notarization を使用します。開発用ビルドは従来通りです。署名済みバイナリの生成と公開は別工程です。

## v0.4.68 統合版

通常ビルドは Build_Windows.bat / Build_Mac.command、開発用は Build_Windows_Dev.bat / Build_Mac_Dev.command。Run_Windows.bat / Run_Mac.command はソース起動。通常ビルドで共通 Source ZIP と OS 別 Licenses JSON を生成。Backup_Sources は上流ソースの別途保管用。Help > Open Source & Licenses で確認。旧版のソース収集手順は SOURCE_BUILD_GUIDE.md の現行手順を優先。

# Scarless PDF Editor v0.4.58

## v0.4.51 — 更新画面のQt化

Windowsの独立した更新進捗画面をPySide6に統一し、更新専用画面は英語表示としました。失敗時には再起動・再インストールの案内と詳細ログを表示します。復旧処理の仕様は従来どおりです。`UPDATE_QT_VALIDATION.md` 参照。

## v0.4.45 — 更新時の操作性・Release Managerの改善

Windowsでは独立した進捗画面が表示されてから本体が閉じます。インストール版の既定アプリ登録・ショートカットは更新対象外のランチャーを経由し、更新終了を待ってPDFを開きます。同じ配置先のPDFは既存プロセスに渡します。更新時は全PDFを閉じる確認と未保存変更の個別確認を行います。このバージョンをスキップしても次版は通知します。Release ManagerをPySide6化し、Config.ini選択とOS資格情報ストアに対応しました。UPDATE_EXPERIENCE_TEST.md参照。

## v0.4.43 — Windowsインストール版の更新

NSISの更新時に起動確認を実施し、失敗時は旧本体へ戻します。アプリからの更新はサイレント実行し、既存の登録設定を維持します。INSTALLER_VALIDATION.md参照。

## v0.4.42 — Windows自動更新検証

v0.4.41からの更新通知・アイコン・起動確認を検証するためのバージョン更新です。エディタ・更新機能の動作仕様は変更していません。`UPDATE_VALIDATION.md` を参照してください。

## v0.4.41 — 更新通知・Windowsポータブル版の起動確認と復旧

起動ごとにバックグラウンドで更新を確認します。新しいバージョンがあればダイアログとツールバー右端の更新アイコンを表示します。起動時のダイアログだけを無効にして、更新確認とアイコン表示を維持できます。環境設定から再表示できます。Store版は従来どおりStoreで更新します。新しいポータブル版アップデーターは新バージョンのGUI起動確認まで旧版を保持し、起動失敗時に復旧を試みます。ビルド時にも一時フォルダでEXEの起動を確認します。v0.4.40以前からの更新には新しい復旧機能が働かないため、最初は手動導入してください。

## v0.4.40 — リリース配信の自動化

Release ManagerからCloudflare R2へのアップロード・公開ファイルの検証・配信開始／停止が可能です。手順は `R2_PUBLISH_SETUP.md` を参照してください。エディタの機能・公開鍵は従来どおりです。

## v0.4.39 — 従来のロゴ表示に戻す・Windows更新テスト用

スポンサー表記はAboutに残し、メイン画面のロゴは従来の表示に戻しました。既存の更新公開鍵・データ保存方式は変更していません。

## v0.4.38 — 更新基盤と著作権・スポンサー表示

著作権：Kazuya Ikeda（AGPL-3.0-only）。Founding Sponsor：Bayspair。更新は署名済みマニフェストによる明示承認方式。`UPDATE_GUIDE.md`・`COPYRIGHT.md`・`PRIVACY.md` 参照。最初の公開ビルド前に更新用公開鍵を設定してください。既存の内部ファイル名と設定パスは互換性のため維持。

## v0.4.37 — 背景色テストのOS差対策とMacの実行権限
- 文字の描画と背景色を分けてテストし、自動サイズの背景も独立した描画との比較で検証します。本体の描画・保存検証は変更しません。
- ZIP内のMac用 `.command` は実行権限付き（0755）です。macOS標準のアーカイブユーティリティで展開し、`Build_Mac.command` をダブルクリックしてください。権限を失う展開ツールでは `bash Build_Mac.command` でも実行できます（chmod不要）。Gatekeeperの許可は別です。

## v0.4.36 — 署名の再利用と表示位置の維持
- 挿入済みの画像・署名を選択し、**署名として保存…** から名前を付けてローカルに登録できます。元の画像データと透明度をPNGとして保存します。保存済み署名・スタンプから再利用できます。
- 署名選択ダイアログ、挿入、オブジェクト選択・移動時に表示位置を維持し、画像リソース追加で無効になった他ページの参照も更新します。

## v0.4.35 — 保存検証のキャッシュ修正
- 保存前後の厳密な比較前と画像スタンプ移動後にMuPDFの描画キャッシュを消去します。古い画像の再サンプリングに起因する誤判定を防止します。ページ形状・描画・文字列の一致条件は変更せず、失敗時には元ファイルと編集中のデータを保護します。

## v0.4.34 — Figure操作とURLリンク
- 選択・切り抜き・四角・楕円・矢印をアイコン化。初期状態と図形追加後は選択モード。小さな文字ラベルをクリック時に優先し、矩形選択に2画面ピクセル相当の許容幅を追加。
- View、Select、Smart SelectでPDFのHTTP(S)リンクや単語単位で検出したURLをクリックするとブラウザで開く。ドラッグは文字選択。右クリックでリンクを開く／URLをコピーできる。
- Figure CopyにOpen sourceを追加（DOI・PMID・URL）。ベクタークリップボード処理は変更なし。

## v0.4.33 — Smart Figure Copyの操作改善
- 図上のクリック・矩形ドラッグによる選択、重なり／完全包含、Shift/Ctrl複数選択、削除、選択のみ残す、反転、種類別選択、Undo。
- 矩形トリミング、余白の自動調整、ラベル・四角・楕円・矢印の追加。パネルラベル候補選択に対応（自動パネル分割は未対応）。
- Citationのテンプレート・フォント・文字サイズ・色・太字／斜体・配置を設定保存。DOI・タイトル・PMID検索、引用付きコピー／保存。検索入力のみ外部サービスに送信。
- ベクターのクリップボード出力は従来通り。範囲選択は描画要素の境界ボックスに基づく近似で、トリミングは機密情報の完全削除ではありません。

## v0.4.32 — 再編集時の文字列分断を修正

- v0.4.31のGUIテストで再現した文字列分断を修正。標準PDFフォントで元の字間を確認できる場合は一続きの文字として置換します。その他のフォントでは従来の保守的な処理を維持。編集範囲と重ならない末尾の追加文字オブジェクトも保護します。GUIテストの元の判定と安全性検証は維持しています。

## v0.4.31 — インライン編集時の表示安定化

- 入力欄のサイズ変更・確定・キャンセルにわたって表示位置を維持。Qtのレイアウト更新後に復元し、内部処理によるページ追跡を抑制します。標準PDFフォントのASCII文字置換は元のフォントを再利用。GUIテストは従来の検証を維持し、失敗条件を個別に出力します。

## v0.4.30 — 表示形式の維持・Smart Figure Copy試験版

- 図形・画像・スタンプ・チェック等も連続／見開きのまま操作できる構成へ変更。対象ページのみ再描画し、レイアウト・倍率・スクロール位置の維持を優先します。ページのトリミングはページ寸法の変更を伴います。
- Edit → Smart Figure Copy (preview)、またはコピーリボンのFigure…から図を囲むと別ウィンドウが開きます。描画要素の一覧から選択・単独プレビュー・削除・Undo、ラベル追加、SVG/PDF/PNG保存が可能です。元PDFは変更しません。ベクターはベクター、写真は写真のままです。
- Copy figureではSVG/PDF/ビットマップをクリップボードに設定します。PowerPointの採用形式は未確認です。SVG保存→PowerPointの画像挿入を代替手段としてください。
- PDFのメタデータと1ページ目からDOI候補を取得します。Fetch citationを押したときのみDOIをCrossrefへ送信し、著者・誌名・年等を統一形式で表示します。引用文は編集、コピー、図への配置が可能です。
- 試験版の制限：描画要素一覧から選択する方式で、図の直接クリックによる選択やパネルの自動グループ化は未実装。範囲外の描画データがSVG内にクリップされた状態で残る場合があり、機密情報の削除には使えません。元のPDF注釈は抽出対象外です。GUI・実際のPowerPoint貼付け・Crossref通信は未検証です。

## v0.4.29 — 表示を維持した文字編集

連続ページ・見開きのまま直接編集・新規文字入力が可能。Smart SelectのCtrl＋クリックは一時編集として動作し、確定・キャンセル後もツールは変わりません。対象ページだけを再描画し、表示形式・倍率・スクロール位置を維持します。


## v0.4.28 — 文字移動と表示位置の改善

- 検証用PDFはページの取り込みではなく元文書全体の複製を使用。元のフォント・文字座標・対象外の描画内容の検証を維持。
- View / Edit切替時に表示形式、倍率、スクロール位置を維持。連続・見開きで文字移動可能。直接文字入力・一部の編集ツールは引き続き単一ページ表示に移行します。

## v0.4.27 — 表示画質・操作設定の改善

- Smart Copy modeのラベル、ロゴ周囲の余白、下部のView / Edit切替スイッチを追加。閲覧は青系、編集は暖色系の背景。初期状態はView＋連続ページ。
- File > Preferences > Display qualityでStandard（1倍）、High（2倍、初期値）、Ultra（3倍）を選択。画面の物理解像度に合わせて高解像度で描画し、滑らかに縮小する。大きなページでは追加サンプリングを制限する。PDFの保存内容や表示座標は変わらない。
- File > Controls & Shortcuts（F1）または画面下部のCustomizeで設定。追加文字、画像・図形・スタンプ（単一ページ）、既存文字の編集・移動、ページ移動、ズーム、横スクロールの修飾キーを設定できる。ページ移動は中ボタンまたは修飾キー付き左ボタン。競合を検出し、設定を保存する。通常の文字選択と浮動選択後の修飾キーなしドラッグは固定。
- 非GUIテストは合格。実機GUIとインストーラは未検証。

## v0.4.26 — 閲覧・編集の切替、コメント、追加文字の移動、環境設定

- 初期設定は View（閲覧）＋Continuous（連続ページ）。新しく開いた文書もこの設定で開始します。上部の View / Edit 切替で、既存文字の直接編集・移動・元コンテンツの削除を許可するか選べます。タブごとに状態を保持します。一部の編集ツールは従来通り単一ページ表示を使用し、View に戻ると連続表示へ戻ります。
- 起動画面は控えめな太字の「Open or drop a PDF here」のみ。クリックでPDFを開く、またはドロップして開けます。
- Add text：入力後に外側をクリックして確定。空欄なら消えます。Ctrl（MacはCommand）＋左ドラッグで、追加文字と背景をまとめて移動できます。Ctrl＋クリックで選択、矢印キーで微調整、Deleteで削除。検索・コピーは従来通り可能です。この版で追加した文字が対象で、外部PDF編集で構造が変わった場合や回転ページは対象外です。ダブルクリックによる一体型テキストボックスの再編集は未対応です。
- コメント：ツールバーの吹き出しアイコンを選び、PDF上をクリックして付箋コメントを追加。既存の付箋を同じツールでクリックすると編集できます。注釈管理・消去ツールからも削除できます。連続表示に対応しています。
- Help > Preferences（環境設定）：言語、初期操作モード、初期表示を選択できます。言語は再起動後に反映します。日本語化は主要メニュー・ツール・起動画面・新設定画面が対象で、従来のダイアログやステータス文言には英語が残ります。
- Help > Controls & Shortcuts（操作ガイドとショートカット、F1）：キー入力による変更、競合チェック、全リセット、マウスピクトグラム、追加文字の移動修飾キー（Ctrl/Alt、MacはCommand/Option）を選択できます。その他のマウス操作は固定です。
- Windows：既存版をアンインストールせず上書き更新できます。設定・テンプレートを維持し、インストーラ言語を初回起動に反映します。ポータブル版の初期言語は英語。既定アプリを強制せず、Open with 登録を補強しました。Help から Windows の既定アプリ設定を開けます。実行ファイルは `%LOCALAPPDATA%\Bayspair\PDF Editor\app\Bayspair PDF Editor.exe` です。
- ビルド完了後にインストーラ・ポータブル用の作業フォルダを削除します。自動ダウンロード更新は未対応です。GUI・NSIS・Windows/Macの実機ビルドは要確認です。

## v0.4.25 — アイコンの微調整

グレーの曲線をv0.4.23の75%に等比縮小しました。その他のデザイン・機能は変更していません。

## v0.4.24 — アイコンの微調整

グレーの曲線のみ15%縮小しました。その他のデザイン・機能は変更していません。

## v0.4.23 — PDFアイコン・文字背景・図形

- 正式な曲線パスを変更せずグレーにした赤いPDFアイコン。アプリ内ロゴは従来の青。
- 透明文字など直接編集できない場合は編集欄を開かず、ステータスバーに表示。
- Add text の Background で背景色・透明度を設定。文字は検索・コピー可能。最小幅・高さの指定で元の長い文字も覆える。背景は追加時の文字範囲以上に描画し、文字とは独立したページ内容。
- 四角・楕円は範囲をドラッグし、Fill / outline で色・枠線・線幅・透明度を設定。配置後の移動、自由なサイズ変更、微調整、削除に対応。初期設定は白塗り・枠なし。元データは除去しない。


## v0.4.22 — 安全保存と連続表示の注釈操作

- 通常保存ではPDFオブジェクトの重複統合を避け、保存前後のページ形状・描画・抽出文字を検証してから置き換えます。不一致時は既存ファイルを維持します。直接編集時にも未編集の文字や図形が変わる場合は取り消します。
- 連続・見開き表示のまま取り消し線等を追加・削除でき、変更ページのみ再描画するためスクロール位置を維持します。

## v0.4.21 — Smart CopyのGUIテスト修正

- ExtraSelectionの参照を保持した状態でQTextCursorと書式を検証します。絵文字を含む文字列の2候補の強調表示と再生成も検証。GUIテストは省略せず、アプリ本体とインストーラ処理は変更していません。

## v0.4.20 — Qt標準APIとの名前衝突修正

- ページ移動を `move_page` に変更し、タブ分離時にはQt標準の `move` を使用します。描画・スクロール・アクション・検索の内部名も変更し、Qtの標準APIを保護。静的テストとGUIでの衝突検査、ページ移動の回帰テストを追加しました。

## v0.4.19 — Windowsインストーラのパス比較修正

- インストーラのテストはパス文字列ではなく実ファイルの同一性を比較します。Windowsの8.3短縮パスに対応。インストーラ本体・署名処理に変更はありません。

## v0.4.18 — Windowsビルドの修正

- ソース読み込みテストはUTF-8を明示し、WindowsのCP932に依存しません。
- 文字移動の検証は文字・フォント・書式・個数を維持し、座標の浮動小数点誤差だけ0.002 ptまで許容します。画像比較・ロールバックは維持します。
- 埋め込みフォントのテストは独自に生成したTrueTypeフォントで行い、PC内の最初のフォントに依存しません。

## v0.4.17 — Windowsインストーラ・署名対応

- 初回のビルド時のみNSIS 3.xを導入（`winget install -e --id NSIS.NSIS`）。従来の `Build_Windows.bat` でGUI・非GUIテスト、PyInstaller、NSISの順に実行します。NSISが見つからなければビルド前に停止します。必要なら環境変数 `BAYSPAIR_MAKENSIS` に実行ファイルのフルパスを指定してください。
- `release-candidate` のバージョン別フォルダに Setup.exe、Portable.zip、アプリソースZIPを生成。Setup.exeはユーザー単位で `%LOCALAPPDATA%\Bayspair\PDF Editor` にインストールし、管理者権限を要求しません。日本語/英語、スタートメニュー、任意のデスクトップショートカットとOpen With登録。既定アプリは自動変更しません。
- 更新時はアプリ本体の管理対象フォルダのみ交換。設定、スタンプ、OCRパックを維持します。Windowsの設定からアンインストール可能。ユーザーデータ削除は任意（既定で保持、サイレント時も保持）。PDF文書や外部フォントへの参照先は削除しません。管理対象アプリ領域を文書保存場所にしないでください。
- 旧 `Install_Built_Windows` 手動方式でインストールしたアプリは別フォルダにあり、自動移行・削除しません。旧アプリを閉じ、必要に応じ旧コピー・ショートカットを手動整理してください。
- コード署名は任意。`WINDOWS_SIGNING.md` の外部設定を指定するとアプリEXE、アンインストーラ、Setup.exeを署名・検証してから配布ファイルを作成します。未設定なら署名なしの内部候補です。Windows実機インストール・署名は未検証。

## v0.4.16 — ロゴリンク・表示切替・スタンプ移動

ロゴをクリックすると既定ブラウザで bayspair.com を開きます。ページ表示切替を3つのアイコンに変更。Smart Select・Image・Stampモードで既存のBayspairスタンプをクリックすると画像移動モードになり、そのままドラッグできます。矢印キーで1pt、Shift併用で5pt移動。右クリックでサイズ・位置調整や削除。PDFに統合済みの画像は対象外です。

## v0.4.15 — ツールバーアイコンとSmart Copyの表示改善

既存SVGデザインを1倍・2倍PNGとして同梱し、ツールバー・ページ操作・左パネル切替の表示をQt SVGプラグインに依存しない方式に変更。Smart Copyの最長モード名が収まる幅を確保し、一覧でも省略しません。OCR等の機能は変更していません。

## v0.4.13 — 日本語IME・移動枠・文字削除

- Direct edit / Add text の日本語変換中はフォント・スタイル更新を保留し、Enter/Escをアプリの確定・キャンセルに横取りしない。外側クリック時にはIME確定を要求してからPDFに反映。
- Smart Select：Shift＋クリックで文字ラン全体を移動枠にする。Shiftを離して通常ドラッグで移動可能。Ctrl/Cmd＋Shift＋クリックは選択済みの連続部分を移動枠にする。別の場所をクリックまたはEscで解除。移動枠はプレビューで、ドロップに成功するまでは元PDFを変更しない。
- Move text / Smart Selectの移動枠でDelete/Backspace、右クリックまたはリボンのDelete textで文字削除。Undo対応。対象外の文字を検証し、重複・不可視文字・リンクと重なる場合等は変更しない。機密エクスポートとは別機能。
- 非GUIテスト99項目合格。IMEイベントと修飾キーなしの再ドラッグ・削除のGUIテストを追加したが未実行。macOS/Windows実機IME・ビルドは未検証。

## v0.4.12 — タブ分離時のビルドエラー修正

- フォントサイズ入力欄を `self.font_size_spin` に改名し、Qtの `size()` メソッドとの名前衝突を解消。タブ分離時は同じPDFオブジェクト・ページ・ズーム・編集履歴を引き継ぐ。
- 静的回帰テストと、実機GUIテストの詳細なアサーションを追加。GUIテストとOS別ビルドは引き続き実機で確認する。

## v0.4.11 — 修飾キー操作・ページ操作の省スペース化

- Smart Select：通常ドラッグで選択。Shift＋ドラッグでクリックした文字の書式単位全体を移動。Ctrl（MacはCmd）＋クリックでその単位を直接編集、空白なら文字追加。部分移動は通常ドラッグで範囲を選択してから、その内側をCtrl＋Shift＋ドラッグ。元フォントを維持する移動エンジンを使用し、非対応構造は変更しない。
- Read / SelectとSmart Selectのダブルクリック・トリプルクリックによる特殊操作は廃止。専用Direct edit / Add textは1クリックで開始。
- 回転（左・右）は上部ツールバーへ移動。ページ欄のInsert PDF、Blank、Move up/down、Extract、Deleteは18pxのアイコン1列とツールチップに変更。狭い場合はツールバーのオーバーフローから操作。Pagesメニューも維持。
- タブ右側の未使用領域を白に統一。PDF表示領域との境界は従来通り#E0E0E0の1px線。
- 非GUIテスト95項目合格。Qt実機操作・ビルドは未検証。文字単位はPDF内部の同じ書式の連続文字ラン（段落全体とは限らない）。

## v0.4.10 — 白背景ヘッダー・元フォントを維持した文字移動の改善

- メインツールバー・コンテキストリボン・グループの背景を白で統一。PDF表示領域との間に1論理pxの薄いグレー線（#E0E0E0）を配置。選択状態の青は維持。
- Smart Selectと整列は1つの文字スタイルラン内の連続する部分選択にも対応。文字描画命令を1回の識別用プローブで特定し、元の文字コード・フォントを維持したまま座標を変更する。対象外の文字位置・描画の検証に成功した場合のみ確定する。Form XObject内の文字、複数書式ランの選択、縦書き、複雑な文字コードなどは引き続き非対応。安全に処理できない場合は変更せず、ステータスバーに表示する。移動成功時は現在ページのサムネイルのみ更新する。
- 非GUIテスト91項目合格（部分選択・字間調整命令・日本語CIDフォントを含む）。Qt実機操作・OS別ビルドは未実施。報告された論文PDFそのものは未検証。

## v0.4.9 — コンパクトヘッダー・クリック操作・チェック/X

- 64論理pxのヘッダー。正式ロゴは32pxのメインツールバーと32pxのリボンの2段にまたがる。リボン左端でページ一覧を表示/非表示。狭い画面では矢印で設定を横送りできる。
- タブはリボンの右側に配置し、短い付箋風の名称からホバーで展開する。未保存の*を維持。別ウィンドウへの分離も維持。
- Read / Select・Smart Select共通：ドラッグで範囲、未選択の文字をダブルクリックで単語、トリプルクリックで行選択。日本語の単語選択は文字種による簡易判定。
- Smart Select：選択済みの文字をダブルクリックして移動モード、2回目のクリックを保持してドラッグ、移動モードでダブルクリックまたは3回目のクリックで編集。空白ダブルクリックで追加。移動は安全に独立移動できる完全なPDF文字ランに限る。部分選択・複数フォントランの移動は再描画せず拒否する。文字編集も1フォントラン単位。専用Move textでラン全体を選択可能。
- チェック/X：既存マークをクリックして選択、ドラッグで移動、矢印キーで1pt、Shift+矢印で5pt微調整、Deleteで削除。Undo対応。右クリックでマークアップ選択・削除。選択文字に重なる注釈をサブメニューから個別操作できる。文字に付随するハイライト等の自由移動は未対応。
- 非GUIテスト88項目合格。Qt未導入のため、GUI実機検証・ビルドは未実施。ホバーやクリック間隔の挙動は要実機確認。

## v0.4.8 — コンテキストリボン・機密エクスポート・引用番号レビュー

- 常設の右側プロパティパネルを廃止し、上部ツールバーの下に横スクロール可能なリボンを配置しました。閲覧時は Smart Copy、文字編集中はフォント・サイズ・色・Apply/Cancel、注釈時は色・透明度・線幅、移動時は整列、画像操作時はテンプレート・位置・サイズなどを表示します。以下の旧版の説明でいう右側パネルは上部リボンに移行しています。
- **Black mask**：黒塗り範囲をドラッグで指定。解除可能な注釈として保存し、消しゴム・Undo に対応します。通常の Save は背後の情報を残すため、黒塗りがある場合は確認を表示します。機密文書の配布用には通常保存ではなく次の操作を使用してください。
- **File > Confidential export** または黒塗りリボンの Export secure copy：別名の新しい画像のみのPDFを作成。全ページの表示をレンダリングし、最終RGBピクセルにも黒塗りを重ねます。元PDFのオブジェクト、添付、メタデータ、文字レイヤー、リンク、フォーム、インタラクティブな注釈は引き継ぎません。300 DPI が初期値です。元文書とUndo履歴は変更されません。指定範囲外に機密内容が残っていないか出力結果を確認してください。旧来の Remove underlying content は対象範囲の元データを除去する編集機能であり、文書全体の機密エクスポートとは別です。
- **Smart copy preview > Review citation candidates**：上付き数字（Unicode またはPDF上付きフラグ）、角括弧・丸括弧の数字引用候補を列挙。チェックした候補だけを削除します。通常コピーは変更しません。著者名・年形式の自動検出は未対応です。
- 非GUIテスト81項目合格。Qt実行・Windows/macOSバイナリビルド・一般配布向けライセンス最終確認とコード署名は未実施です。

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
- Register image: enter a reusable template name. Manage templates shows thumbnails and allows register / rename / delete. Insert saved image: drag a rectangle and select a template. Deleting the template does not affect already placed images. The normal app uses a new PDFEditor application data directory; previous templates can be copied manually. Portable builds use UserData/stamps.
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

The finished app contains Python and dependencies; no separate Python installation is required to run it after building. OCR needs optional language models (see v0.4.14 section below). The source install/launch scripts are also retained. Build on each target OS; no cross-compilation. Source package only: no exe/app binary is included. The new image engine passed all 19 regression tests (including the previous 11). Qt and native packaging cannot be tested in the current Linux environment because PySide6 is unavailable; the build scripts fail before packaging if the local smoke test fails. See TEST_RESULTS.txt. The custom stamp appearance was visually checked with both MuPDF and Poppler. Project code uses AGPL-3.0-only. See RELEASE_CHECKLIST.md before publishing binaries.

## v0.4.0 公開候補

- Windows: Build_Windows.bat でビルド後、release-candidate 内に Portable.zip を作成。展開して exe を起動します。管理者権限や Python は不要です。portable.flag があると、設定と社印は UserData に保存します。フォルダを丸ごと移動してください。
- 通常インストール: release-candidate の Setup.exe を実行します。Windows の既定アプリは自動変更しません。
- Mac: Build_Mac.command で .app と DMG を作成します。現状は ad-hoc 署名のみです。
- Help > About / Bayspair website / Downloads: ユーザー操作でのみブラウザを開きます。予定URLは scarlessediting.com/pdf/（未公開）。
- AGPL-3.0-only。LICENSE・THIRD_PARTY_NOTICES.md・TRADEMARKS.md を同梱。実行ファイルの公開には対応する依存ライブラリのソース等を揃える必要があります。release-candidate は未公開の検証用です。
- UI は従来の英語表記です。日本語UI切り替え、コード署名・公証、完全な対応ソースの収集は未完了です。

## v0.4.1: Toolbar / UI

- Main toolbar: original Bayspair wordmark, icon-only controls, grouped actions, native shortcut tooltips and active mode highlight. All text menus and existing side-panel controls are retained.
- 上部ツールバーに文字入り公式ロゴ、アイコン、ツールチップを追加。下線・波線・保存済み印影に直接アクセス可能。
- Native GUI smoke test checks toolbar assets, icon-only buttons, and active modes before packaging.

## v0.4.2 — フォントとPDFナビゲーション

- Direct edit の自動フォント選択：元の埋め込みフォント（必要な文字を収録）→ 対応するローカルフォント → 明朝／ゴシックを区別した代替フォント。既知の標準日本語PDFフォントは元の系統を優先します。
- `Tools > Manage fonts` で TTF / OTF / TTC / OTC をアプリ用に登録・削除できます。OS全体へのインストールは不要です。Direct edit の Replacement font から登録済みフォントや任意のファイルを指定できます。フォントコレクションはフェイス選択に対応します。埋め込み禁止フォントは拒否します。ポータブル版の登録先は `UserData/fonts` です。
- `Preserve unchanged leading characters and original spacing`（初期ON）：書式・位置・整列を変更しない場合、変更していない先頭文字を元のPDF上に残します。明示的なフォント指定、白マスク、移動などでは全選択範囲を書き直します。全文字の完全な元書式再現や任意の字間の再現を保証するものではありません。
- 全角スペース U+3000 は保持します。抽出時に幅の広い合成スペースとして検出された場合は全角スペースに復元します。別々のテキストブロック間の空白は独立した座標で保持されます。
- Ctrl（MacではCommandも可）＋ホイール：マウス位置を基準としたズーム。中ボタンを押したままドラッグ：スクロール可能な範囲内でパン。編集モードを切り替えず操作できます。
- ローカルフォントは必要な文字のみにサブセット化して埋め込みます（フォント条件・形式により全体を埋め込む場合があります）。ユーザーのフォントファイルは配布物に収録しません。
- 更新したソースを展開し、Install_Windows.bat / Install_Mac.command で fontTools を含む依存関係を更新してから起動、または Build スクリプトで再ビルドしてください。

PDF処理テスト29項目合格（Linux、PyMuPDF 1.26.7）。PySide6未導入のため、Qtの新規操作テストとWindows/Mac実行ファイルビルドは未実施です。公開時のライセンス監査は引き続き RELEASE_CHECKLIST.md を参照してください。

## v0.4.3 — PDF上の直接入力とスマートコピー

- Direct edit：文字をクリック、または範囲選択して右クリック > Edit selected text。PDF上に直接入力欄を表示します。右側の Font size / Text color / Font を変更すると入力欄に反映します。Enter または Apply で確定、Esc または Cancel で取消。元のPDFは確定まで変更しません。詳細な整列・位置調整は Advanced text edit を利用できます。
- Add text：ページ上をクリックして入力します。Enter は改行、Ctrl+Enter（Mac は Cmd+Enter）または Apply で確定。文字サイズ・色・フォントはリアルタイムに表示へ反映します。必要に応じて改行を手入力してください。ページ外へのはみ出しは確定時にエラーとなります。
- インライン入力の描画は Qt による近似プレビューです。PDF保存後は埋め込みフォント・ローカルフォント・代替フォントの解決結果で描画するため、字間・改行間隔や書体がプレビューと完全に同一とは限りません。直接編集は横書きの単一フォントランのみ、ページは正立が必要。透明文字層の場合は白マスクを明示的に選択してください。v0.4.6 では入力欄の外をクリックすると自動確定します。
- Shift＋ホイールで横スクロール。Ctrl/Cmd＋ホイールでマウス位置を中心にズーム、中ボタンドラッグでパン（従来通り）。
- SMART COPY：右側のドロップダウンで Ctrl+C のコピー方法を選択。Original（原文）、Remove line breaks（改行削除）、Line breaks to spaces（改行をスペース化）、English / paper（行末ハイフンの連結）、Japanese / patent（日本語文字間のスペース削除）、Smart auto（英語と日本語の混在）を用意。右クリック Copy as... から1回限りのモードも選べます。
- Smart copy preview（ツールバーまたは Ctrl+Shift+C）は原文と整形結果を確認し、必要に応じて修正してからコピーできます。行末ハイフン判定はヒューリスティックであり、本来必要なハイフンを誤って削除する場合があります。日本語間の余分なスペースを除去しますが、英数字間の意味のある空白は保持します。文字の読み取り順そのものは従来のPDF抽出順に依存します。2段組は列ごとの選択を推奨します。
- Linuxで44項目のエンジン・整形・回帰テストが合格。Qt GUIテストはビルドスクリプトに追加しましたが、PySide6がないためこの環境では未実行です。Windows/Macビルドも未実施です。

## v0.4.4 — Installed fonts / text positioning

- Font: automatic opens searchable local TTF/OTF/TTC/OTC faces with style, embedding status and sample preview. Direct edit and Add text share this picker. Files registered in Tools → Manage fonts are referenced, not copied; old registered copies remain available for backwards compatibility.
- Editable embedding requires valid OS/2 fsType (installable/editable; no bitmap-only); unknown and conflicting flag combinations are excluded from re-embedding. No-subsetting fonts are kept intact. Explicit Preview/Print-only embedded OpenType/TrueType fonts detected on opening make the PDF read-only. This is a technical check, not an exhaustive review of each font EULA.
- Move / align text: select a visible, opaque, horizontal native text run on an upright page and drag; dashed box previews destination; the selected run is rewritten upon release. Existing text is removed; background graphics remain. Font replacement and spacing can differ. OCR/outline-only and vertical text are not supported for movement.
- Align to page: Left / Center / Right align a selected complete text run or movable image/stamp to page; change Margin (mm), initially 15 mm. Single object at a time; no cross-object group alignment, no paragraph reflow. Undo/Redo available.
- Portable mode never automatically copies installed or newly registered fonts. Custom font references must point to available files on the destination PC.

### 日本語操作手順

文字を移動するにはツールバーの Move / align text（Tと左右矢印）を選択し、文字行をドラッグします。右側 ALIGN TO PAGE で Left / Center / Right、Margin で左右の余白をmm単位で指定できます。画像・印影の場合は Move / resize image で選択して同じ整列ボタンを使用します。文字の移動は元の文字を除去して再描画する方式です。

Direct edit / Add text 中の Font ボタンでPCのフォントを名前・書体で検索できます。埋め込み可否を表示し、編集用に埋め込めないフォントは選択不可。登録はファイルへの参照のみ。元のPDFに閲覧印刷専用の埋め込みフォントが検出された場合は編集と保存を拒否します。

## v0.4.5 — Smart Select・複数PDFタブ・プロパティの自動レイアウト

Smart Selectを初期モードに変更。ドラッグで文字選択、文字のダブルクリックでインライン編集、空白のダブルクリックで文字追加。画像、印影、リンク、フォーム、OCR文字は空白とみなしません。図形は意味的に分類していません。意図的に画像の上に文字を置く場合はAdd textを利用します。既存のDirect edit、Add text、閲覧専用の各モードも残しています。Escで編集キャンセル、またはSmart Selectに戻ります。

Open/New、複数PDFのドラッグ＆ドロップで個別のタブを開きます。Ctrl+W（MacはCmd+W）で現在のタブを閉じ、Ctrl+Tab / Ctrl+Shift+Tabでタブを切り替えます。ページ、倍率、選択、モード、スクロール位置、Undo/Redo履歴は文書ごとに保持されます。未保存のタブは*表示、閉じる際には保存確認。v0.4.6 ではタブ切り替え時も自動確定します。同一ファイルは重複して開かず、既存タブに移動。PDFの結合はInsert PDFから行います。

右プロパティは幅に応じてボタン群を縦並びに変更し、縦スクロールで全項目にアクセスできます。長いフォント名は省略表示とツールチップで対応。極端な表示倍率では横スクロールが保険として利用できます。

Linuxで非GUIテスト57項目合格。Qt実機テストとネイティブビルドは未実施。ビルド前に実行するQtスモークテストにスマート選択、タブ切替、Undo、保存確認、狭いプロパティ表示を追加しました。


## v0.4.6 — 自動確定・閲覧モード・タブ分離・Smart Copy改善
- PDF上の別の場所などをクリックすると編集中の文字を自動確定します。フォント、文字サイズ、色、白マスク、Apply/Cancelの操作は編集中のまま使用可能です。Escは取消、Undoは確定後に利用できます。未変更の文字と空の追加欄はPDFを書き換えません。確定エラーが出た場合は入力を保持します。
- Read / select は独立したツールバーアイコンで選択でき、右側のプロパティを非表示にします。ドラッグ選択・コピー・検索に対応し、ダブルクリックによる文字編集・追加は行いません。起動時は従来通りSmart Selectです。明示的な編集メニューは使用可能です。
- タブをタブバーの外へドラッグして離すと別ウィンドウに移動します。右クリック > Move tab to new window でも可能です。PDF本体・Undo/Redo履歴・未保存状態・ページ・選択状態を引き継ぎます。ページに合わせる倍率は新しい窓で再計算される場合があります。別ウィンドウからタブを戻して統合する機能は未実装です。
- テーマとツールバーをロゴに合わせた青系 (#4472C4) に変更しました。注釈の色は従来通り変更できます。
- Smart CopyのEnglish/paper、Smart autoでは、protein等の頻出単語を優先的に結合します。行末のハードハイフン候補を黄色で表示し、クリックするとJoin/Keepから選択できます。ソフトハイフンは自動結合します。任意編集はEdit result manually、候補の再表示はReset choices。通常のCtrl+Cは自動判定の結果をコピーします。PDFそのものは変更しません。
- 非GUIテストはLinuxで合格。Qtの実機テスト、Windows/Macのビルドは未実施です。公開前のライセンス対応・署名についてはRELEASE_CHECKLIST.mdを参照してください。

## v0.4.7 — 閲覧レイアウト・消しゴム・元フォント維持移動・丸／チェック

- Read / Select：下部の Single page / Continuous / Two pages で単ページ・縦連続・見開きを切り替えます。連続・見開きでの文字選択はページ単位。編集時は単ページに戻ります。
- Erase annotation：消したい注釈をクリック、または右クリックの Delete annotation here。Undoで復元できます。
- Move / align text：PDFの元の描画命令を移動し、フォント・字間・色を保持します。共有描画やForm XObject等の安全に移動できない文字は変更せず通知します。
- Circle text：文字列を選択して丸アイコンを押すか、丸ツールで文字をドラッグ。各行に合わせた楕円を追加します。Check mark：チェックアイコンを押し、好きな位置をクリック。右側でmm単位のサイズ、色、線幅、透明度を調整できます。どちらもPDF注釈として保存されます。

## v0.4.14 — オプションOCRパック・検索可能PDF

上部のOCRアイコン、または Tools → OCR / searchable PDF から起動します。言語は英語・日本語（横書き／縦書き）・混在を選択できます。Current page / Selected pages / All pages に対応します。解像度は200/250/300/400 DPI。通常は250〜300 DPIを推奨します。

- インストール済みの言語データを自動検出。なければ確認後に公式 tessdata_fast 4.1.0 のデータを取得し、固定SHA-256を照合してから保存。通常のPDF編集・閲覧で通信は行いません。
- Tools → Manage OCR language packs から任意の言語の導入・削除・手動ファイル読み込みができます。ポータブル版は UserData/ocr/tessdata、通常版はOSのアプリデータ領域。手動導入は互換ファイルを選択してください（公式固定ハッシュ対象外）。
- Save invisible text layer in document（既定）では、元の画像・ベクターを維持したまま透明文字を追加し、通常のSave / Save Asで保存。既存文字のあるページは重複回避のため必ずスキップ。Undoは一括OCR全体を戻します。
- チェックを外すと従来のセッション限定OCR。既存文字ページも任意で認識可能です。コピー・Smart Copy・注釈に利用できます。
- キャンセルはページ間で反映。実行中の単一ページの認識は即時停止しません。黒塗りマスクのあるページへの永続OCRは禁止しています。
- 永続OCR済みページでは誤って透明文字だけを直接編集しないよう、ページ単位で直接編集・移動を抑止します。元の画像内の文字の直接修正や混在ページへの永続OCRは対象外。
- 言語パックはアプリ本体に含めません。英語約4MB、日本語約2.4MB、縦書き約3MB。通信は利用者が選んだ公式モデル取得時のみ。独立Tesseract CLIは不要（ビルドに含まれるPyMuPDF OCRが利用可能な環境）。

### Windows: PDFの既定アプリ
インストール版の起動時、PDFの既定アプリでない場合に設定を案内します。設定を開くと、候補登録を行ってWindowsの既定のアプリ画面を表示します。ポータブル版・ストア版・起動確認プローブでは表示しません。Help > Set default PDF app からも設定できます。


macOS signed build: see MAC_BUILD_GUIDE.md.

### v0.4.57 UI改善
マークアップ・文字・図形ツールのアイコン下に現在の色を表示します。チェック・X・文字を囲む丸の初期色は黒です。チェック・Xの上にカーソルを合わせ、手の形になった状態でDelete（MacではBackspaceも可）を押すと削除できます。Undoで元に戻せます。Smart Copyのモードは6つのアイコンで選択できます。

### v0.4.58 Smart Copyの改行判定

- English / paper、Japanese / patent、Smart autoでは、選択範囲外も含む近隣行の配置から段組み幅を推定し、折り返し、意図的な改行、段落を区別します。見出し、日付、箇条書き、文字サイズ、行間を判断材料にします。
- Original selectionの青い行末をクリックするか、Review line breaksを開くと、個別にJoin lines / Keep line break / Keep paragraph breakを選べます。
- Original、Remove line breaks、Line breaks to spacesは従来どおりの明示的な処理です。PDF内の重複文字の除去は行いません。
- 位置情報に基づく推定のため、元文書の論理構造を常に復元できるわけではありません。

### v0.4.59
- Edit > Photo to vector signature… または Image templates > Photo to vector… から手書きサイン写真を選び、濃淡・平滑化・微小ノイズ除去・色を調整し、SVGとして保存／テンプレート登録できます。生成したSVGをPDFに配置してもベクターのままです。原写真はテンプレートとして保存しません。白紙に濃いインクの写真を選び、画面内でドラッグしてサイン部分をトリミングできます。HEICや自動台形補正は未対応です。
- 配布用ソースの作成手順は `SOURCE_BUILD_GUIDE.md`。アプリソースのスナップショットはビルド時に自動生成。依存する正確な上流ソース・ライセンス等のレビュー後、Build_SourceでWeb Toolkit対応のOS別ソースZIPを作成します。

## v0.4.60 — 署名登録・カメラ
ペンのアイコン → Register からベクター署名（既定）または画像をそのまま登録。カメラ撮影、左右反転、クリップボード画像にも対応。Macでは連係カメラとして検出されるiPhoneを選択可能。iPhone側のネイティブ撮影シートは未実装。詳細は V460_SIGNATURE_CAMERA.md。

## v0.4.61 — ボタンデザインと開発版

最上位の Run_Mac.command / Run_Windows.bat は Python から直接起動します。
Build_Mac_Dev.command / Build_Windows_Dev.bat は開発用のアプリを生成します。
Mac は Apple Silicon 向けで、Developer ID や公証を使わず ad-hoc 署名します。
Mac の開発版は Project/dev-output/Scarless PDF Editor Dev.app、Windows は
Project/dev-output/Scarless PDF Editor Dev/Scarless PDF Editor Dev.exe に固定されます。
開発版は閉じてから再ビルドしてください。起動確認後に前の出力を置き換えます。
開発版は別のアプリ名・設定・Mac Bundle IDを使用し、自動更新と既定のPDFアプリ設定を無効にします。
カメラ使用目的は Info.plist に設定していますが、ad-hoc 署名では再ビルド後に再許可が必要な場合があります。
正式リリースは引き続き Build_Mac.command / Build_Windows.bat と Build_Source を使います。
開発出力は配布・公開用ではありません。正式版のソース開示手順は従来通りです。

固定の開発フォルダに新しいZIPの中身をマージしてください。Project/.venv と dev-output は
削除しないでください。Mac Finder の「置き換え」はフォルダ全体を消す場合があるため、
マージまたは ditto を使用してください。Mac の開発版はインストール不要です。

## v0.4.62 — 署名の回転・要素編集・単回サイン

- 撮影時のプレビューを左右90度ずつ回転でき、撮影結果にも同じ向き・左右反転を反映します。
- 撮影後の写真はAngleで任意の角度（0.1度単位）を指定できます。回転後にトリミングしてください。回転、トリミング、抽出条件変更ではパスを再抽出するため、手動削除はリセットされます。インク色の変更では削除を維持します。
- ベクタープレビューで独立した筆跡を選択すると青色になります。Delete selected、Undo、Restore allに対応。文字内の穴は一体として保持します。残ったパスに合わせてSVGの外枠を自動調整します。接触した筆跡は一つの要素として扱います。
- 署名ツール > Sign once > PDF上で配置範囲をドラッグ > 写真を編集 > Insert signature。登録せずにそのPDFへベクター署名を挿入します。Register・Signaturesは従来どおりです。
- v0.4.61の開発ビルドパス修正を統合済み。固定開発フォルダに結合・上書きし、既存の仮想環境は維持できます。

## v0.4.63 — 手書き・サインの統合

ツールバーのペンアイコンから Registered / Open photo / Take photo / Paste photo を選択。新しい写真は従来のベクター編集後に Insert only または Insert & register を選び、PDF上で配置範囲をドラッグします。登録は挿入成功後に実行され、Escやツール・文書切替で配置をキャンセルすると登録も行われません。登録済みサインは再登録せず挿入します。管理・単独登録機能も維持しています。
