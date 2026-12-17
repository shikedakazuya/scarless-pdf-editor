# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
"""Persistent UI defaults, independent of the selected tool."""
DEFAULTS = {'language':'en','workspace':'view','layout':'continuous','quality':'high'}
OPTIONS = {'language':('en','ja'),'workspace':('view','edit'),'layout':('continuous','single','spread'),'quality':('standard','high','ultra')}
DIRECT_TOOLS = frozenset(('smart_select','direct','move_text','replace','redact'))
DIRECT_ACTIONS = DIRECT_TOOLS | {'edit_selection','advanced_edit'}

def setting(settings,key):
    value=settings.value('preferences/'+key,DEFAULTS[key])
    return value if value in OPTIONS[key] else DEFAULTS[key]

def initial_tool(workspace):
    return 'smart_select' if workspace=='edit' else 'view'

JA = dict(zip(
    ('File|Edit|Pages|Tools|Help|New|Open|Save|Save as|Close tab|Next tab|Previous tab|Undo|Redo|Read / select (no editing)|Cancel / Smart select|Smart select|Text select|Area select|Copy selected text|Smart copy preview|Direct edit|Edit selected text|Advanced text edit...|Add text|Move / align text|Replace text|Image / Sign|Saved stamp|Register stamp|Move / resize object|Image templates|Delete selected image|Remove underlying content|Black mask (reversible)|Highlight|Underline|Strikeout|Double strikeout|Squiggly|Circle selected text|Check mark|X mark|Erase annotation|Manage annotations|Rectangle outline (legacy)|Rectangle shape|Ellipse shape|Comment|Fill form|Insert PDF|Blank page|Extract pages|Delete pages|Move up|Move down|Rotate left|Rotate right|Crop|Page numbers|Split all pages|Find text|OCR / searchable PDF...|Manage OCR language packs...|Compare PDFs|Batch compress|Export page as PNG|Manage fonts|About|Open-source license|Bayspair website|Downloads / check for updates|Confidential export...|Preferences|Controls & Shortcuts|View|Continuous|Single page|Two pages|PAGES|Open or drop a PDF here|Language|Default mode|Default page layout|Reset all|Action|Shortcut|Mouse controls|Open PDFs|Save PDF|Add comment|Edit comment|Annotation|Annotations|Delete|Change color / opacity / line width|Text color|Background: none|Preview / copy|Apply|Cancel|White cover|Fit|Ready|Register|Templates|Move / resize|Fill / outline...|Size / position|No object selected|Opacity|Width|Left|Center|Right|Delete text|Erase|Manage|Export secure copy...|Erase mask|Set default PDF app').split('|'),
    ('ファイル|編集|ページ|ツール|ヘルプ|新規|開く|保存|名前を付けて保存|タブを閉じる|次のタブ|前のタブ|元に戻す|やり直す|閲覧・選択|キャンセル・スマート選択|スマート選択|文字選択|範囲選択|選択文字をコピー|スマートコピー|直接編集|選択文字を編集|詳細文字編集...|文字を追加|文字の移動・整列|文字の置換|画像・署名|保存済みスタンプ|スタンプ登録|オブジェクトの移動・サイズ変更|画像テンプレート|選択画像を削除|元の内容を削除|黒塗り（可逆）|ハイライト|下線|取り消し線|二重取り消し線|波線|文字を囲む|チェック|バツ|注釈を消去|注釈の管理|四角枠（従来）|四角形|楕円|コメント|フォーム入力|PDF挿入|空白ページ|ページ抽出|ページ削除|上へ|下へ|左回転|右回転|トリミング|ページ番号|全ページ分割|文字検索|OCR・検索可能PDF...|OCR言語パック管理...|PDF比較|一括圧縮|ページをPNGで出力|フォント管理|このアプリについて|オープンソースライセンス|Bayspairウェブサイト|ダウンロード・更新確認|機密文書の出力...|環境設定|操作ガイドとショートカット|閲覧|連続ページ|単一ページ|見開き|ページ|PDFを開くか、ここにドロップ|表示言語|初期操作モード|初期ページ表示|すべてリセット|操作|ショートカット|マウス操作|PDFを開く|PDFを保存|コメントを追加|コメントを編集|注釈|注釈一覧|削除|色・透明度・線幅を変更|文字色|背景なし|プレビュー・コピー|適用|キャンセル|白い背景で覆う|全体表示|準備完了|登録|テンプレート|移動・サイズ変更|塗りつぶし・枠線...|サイズ・位置|未選択|透明度|線幅|左|中央|右|文字削除|消去|管理|機密コピーを出力...|黒塗りを消去|既定のPDFアプリを設定').split('|')))

def translate(language,text):
    return JA.get(text,text) if language=='ja' else text

JA.update({"Handwriting / Sign":"手書き・サイン","HANDWRITING / SIGN":"手書き・サイン","Manage signatures":"サインの管理"})
JA.update({"Display quality":"表示画質","Standard":"標準","High":"高画質","Ultra":"最高画質","Customize":"カスタマイズ","Smart Copy mode":"スマートコピーモード"})

JA.update({'Mode':'モード','Smart Copy':'スマートコピー'})
JA.update({'Smart Figure Copy (preview)':'スマート図コピー（試験版）','Smart Figure Copy':'スマート図コピー','Figure…':'図をコピー…'})

JA.update({'Drag a rectangle around a figure':'図を囲むようにドラッグ'})

JA.update({"Saved signature / stamp":"保存済み署名・スタンプ","Saved signatures":"保存済み署名","Save as signature…":"署名として保存…","Template name":"テンプレート名","Replace existing template?":"既存テンプレートを置き換えますか？","Signature saved for reuse":"署名を保存しました"})

JA.update({'Check for updates':'更新を確認','Downloads / source code':'ダウンロード・ソースコード','Scarless Editing website':'Scarless Editing 公式サイト','Automatically check for updates':'自動的に更新を確認'})

JA.update({"Show update pop-ups on startup":"起動時に更新ダイアログを表示","Update available":"更新があります","Update ready on quit":"終了時に更新します"})

JA.update({"Image":"画像","Saved stamps":"保存済みスタンプ","Saved signature":"保存済み署名","Register signature":"署名を登録","SIGNATURE":"署名","Sign once":"単回サイン","Signatures":"署名一覧","Stamps":"スタンプ一覧"})
