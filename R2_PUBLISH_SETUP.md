# Scarless Release Manager — v0.4.53

## 初回設定（Windows）

1. `Build_Windows.bat` でビルドする。インストール版の試験手順は INSTALLER_VALIDATION.md を参照。既存のポータブル版はテスト用コピーを残す。
2. Cloudflare Dashboard の R2 Object Storage の Overview を開く。Account Details > API Tokens > Manage を選択する。
3. Create User API token を選ぶ（個人で運用する場合）。Token name: `Scarless Release Manager`。Permissions: Object Read & Write。Specify bucket(s): `scarless-updates` のみ。必要以上の権限は付けない。
4. 作成後、Access Key ID と Secret Access Key を安全な場所に保存する。Secret は作成直後にしか表示されない。Account ID（32桁の16進文字列）も確認する。通常の Cloudflare API Token の値とは異なる。
5. `Release_Manager_Windows.bat` を実行する。R2 用ライブラリを自動インストールして起動する。
6. 右上の Settings を開き、Account ID を入力して Connect。Access Key ID と Secret Access Key を入力し、接続確認の結果を待つ。Remember in OS credential store を選ぶと次回から自動接続します。Config.ini の既定位置は ~/ScarlessSigning/Config.ini。Open / Save as で任意のファイルを指定できます。INIにはAccount ID、秘密鍵ファイルへのパス、資格情報プロファイルIDだけを保存し、Access Key ID・Secret Access KeyはWindows資格情報マネージャー（macOSではKeychain）に保存します。

## v0.4.53 の画面

- Developer profile は右上 Settings に移動。既存 Config.ini と OS 資格情報をそのまま利用。
- Publishing の下に Release Packages を表示。各 ZIP / EXE タイルをクリックするかファイルをドロップする。選択後はバージョンだけを表示し、ファイル名はツールチップで確認できる。誤ったOS・アーキテクチャ・種類・バージョンは配信前に拒否する。
- 上部固定のステータスカードで接続状態、処理段階、プログレスバー、最後に確認したライブ配信状態を表示する。バーは実測パーセントではなく処理中を示す。
- Windows x64 / ARM64 と macOS x64 / ARM64 のターゲットは独立。配信するターゲットだけを指定する。他ターゲットは維持する。

## 配信テスト

- インストール版だけを配信する場合は Windows Portable x64 の選択を Clear で消し、Windows Installer x64 にビルド済み Setup.exe を指定する。Version が配信対象のビルドと一致することを確認。
- Sign & Publish を押し、確認の後、既存の秘密鍵のパスフレーズを入力する。任意でOS資格情報ストアへの保存を選択できます（既定は保存しない）。Forget signing passphraseで個別削除できます。
- ツールは既存の署名付きマニフェストを取得して他のターゲットを維持する。新パッケージは既存の異なる内容を上書きしない。R2 本体と公開 URL の両方で SHA-256 / サイズを検証する。すべて確認した後に `manifest.json` を条件付き書き込みする。ライブ URL から署名・内容を再検証する。
- `Published and verified` の表示を確認。v0.4.41 の新しいアップデーターを検証するには、次のバージョンをテスト用に作り、v0.4.41 のコピーから更新する。旧アップデーターによる更新は起動確認・ロールバックの対象外。Help > About のバージョン、設定・署名・スタンプを確認する。
- テスト後は Disable Updates を押す。Check live feed で DISABLED を確認する。

## ボタン

- Sign & Publish: 選択したターゲットを更新して配信を有効化。配信済み他ターゲットを維持する。必ず確認を表示する。
- Disable Updates: パッケージの情報を保持したまま全対象への配信停止。ファイルは削除しない。
- Enable / Renew: 保持された対象の公開ファイルを検証して配信を有効化し、署名の期限を30日更新。古い手動停止マニフェストに対象が残っていない場合、再度 Sign & Publish で対象を指定する。
- Check live feed: 公開マニフェストの署名、配信状態、対象バージョン、期限を確認。期限切れは無効として表示される。期限7日未満は renew soon と表示。
- History: 個人フォルダ `~/ScarlessSigning/release-history` 内の過去の署名付きマニフェストを表示。履歴には認証情報・秘密鍵・パスフレーズは含まれません。
- Restore feed: 保存済みの過去の有効な署名付きマニフェストを選択して再署名し、配信対象を戻す。クライアントは古いバージョンをインストールしないため、すでに更新済みのアプリをダウングレードする操作ではない。不具合を修正した上位バージョンを配信するのが基本。
- Prepare enabled/disabled manifest: 旧手動方式。自動配信との混用は避ける（旧方式は他ターゲットを自動維持しない）。

## 注意点と検証範囲

- R2 バケット名と公開 URL は既存の `scarless-updates` / `https://update.scarlessediting.com/manifest.json` を利用する。Cache Rule は既存のものを維持。
- 認証情報はアプリ本体に含めず、ソース・GitHub・R2 にアップロードしない。既存の公開鍵を変更しない。秘密鍵の再生成は不要。
- 公開ドメインにアップロードしたファイルは URL を知っていれば取得可能。テスト用のバイナリのみをアップロードする。
- マニフェスト発行の有効期間は30日。Release Manager は常駐せず、自動で再署名しない。期限前に手動更新する。
- R2 API の書き込みで通信エラーが出たときは、実際には反映済みの可能性があるため、Check live feed で確認してから再実行する。公開検証エラー時は自動で過去のマニフェストに戻さない。
- LinuxでモックR2・資格情報ストアによる自動テストを実施。v0.4.45のWindows GUI、OS資格情報ストア実接続、更新時のランチャー動作は未検証。
- 電源断からの完全な復旧、Mac署名・公証、MSIXは次工程。インストール版の起動確認付き更新は実機検証が必要。

公式情報: https://developers.cloudflare.com/r2/api/tokens/ および https://developers.cloudflare.com/r2/api/s3/conditional-operations/
