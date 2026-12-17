; SPDX-License-Identifier: AGPL-3.0-only
Unicode true
!include "MUI2.nsh"
!include "LogicLib.nsh"
!include "StrFunc.nsh"
${StrStr}
${UnStrStr}
!define APP "Bayspair PDF Editor"
!define DISPLAY_APP "Scarless PDF Editor"
Var QuietUpgrade
!define EXE "Bayspair PDF Editor.exe"
!define UNKEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\BayspairPDFEditor"
!define PROGID "Bayspair.PDFEditor.Installed"
!define CAP "Software\Bayspair\PDFEditorRegistration\Capabilities"
Name "${DISPLAY_APP} ${APP_VERSION}"
OutFile "${OUTPUT_EXE}"
InstallDir "$LOCALAPPDATA\Bayspair\PDF Editor"
RequestExecutionLevel user
SetCompressor /SOLID lzma
BrandingText "Scarless Editing | Sponsored by Bayspair"
VIProductVersion "${APP_VERSION}.0"
VIAddVersionKey /LANG=1033 "ProductName" "${DISPLAY_APP}"
VIAddVersionKey /LANG=1033 "CompanyName" "Kazuya Ikeda"
VIAddVersionKey /LANG=1033 "FileDescription" "Scarless PDF Editor Setup"
VIAddVersionKey /LANG=1033 "FileVersion" "${APP_VERSION}"
VIAddVersionKey /LANG=1033 "ProductVersion" "${APP_VERSION}"
VIAddVersionKey /LANG=1033 "LegalCopyright" "Copyright (c) 2026 Kazuya Ikeda"
!define MUI_ICON "icon.ico"
!define MUI_UNICON "icon.ico"
!define MUI_ABORTWARNING
!define MUI_LANGDLL_REGISTRY_ROOT HKCU
!define MUI_LANGDLL_REGISTRY_KEY "Software\Bayspair\PDFEditorRegistration"
!define MUI_LANGDLL_REGISTRY_VALUENAME "InstallerLanguage"
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_LICENSE "LICENSE"
!insertmacro MUI_PAGE_COMPONENTS
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_UNPAGE_FINISH
!insertmacro MUI_LANGUAGE "English"
!insertmacro MUI_LANGUAGE "Japanese"
LangString MainDesc ${LANG_ENGLISH} "Install the application for this Windows user."
LangString MainDesc ${LANG_JAPANESE} "現在のWindowsユーザーにアプリをインストールします。"
LangString MainName ${LANG_ENGLISH} "Application (required)"
LangString MainName ${LANG_JAPANESE} "アプリ本体（必須）"
LangString DesktopName ${LANG_ENGLISH} "Desktop shortcut"
LangString DesktopName ${LANG_JAPANESE} "デスクトップショートカット"
LangString DesktopDesc ${LANG_ENGLISH} "Add a desktop shortcut."
LangString DesktopDesc ${LANG_JAPANESE} "デスクトップにショートカットを追加します。"
LangString AssocName ${LANG_ENGLISH} "Register in Open with"
LangString AssocName ${LANG_JAPANESE} "プログラムから開くに登録"
LangString AssocDesc ${LANG_ENGLISH} "Offer this editor for PDF files; do not change the default app."
LangString AssocDesc ${LANG_JAPANESE} "PDFを開くアプリの候補に登録します。既定アプリは変更しません。"
LangString Running ${LANG_ENGLISH} "Close all Bayspair PDF Editor windows before continuing."
LangString Running ${LANG_JAPANESE} "Bayspair PDF Editorをすべて終了してから実行してください。"
LangString CheckFailed ${LANG_ENGLISH} "Could not check running processes. Installation cannot continue."
LangString CheckFailed ${LANG_JAPANESE} "起動中のプロセスを確認できませんでした。処理を中止します。"
LangString Failed ${LANG_ENGLISH} "Could not install or replace the application files. Close the editor and retry."
LangString Failed ${LANG_JAPANESE} "アプリのファイルを更新できませんでした。アプリを終了して再実行してください。"
LangString Unsafe ${LANG_ENGLISH} "An unrecognized or incomplete folder exists at the fixed install location. No files were removed. Review the folder before retrying."
LangString Unsafe ${LANG_JAPANESE} "インストール先に未確認のフォルダがあります。削除せず中止しました。内容を確認してから再実行してください。"
LangString RemoveData ${LANG_ENGLISH} "Also delete your settings, saved stamp templates, local font folder and downloaded OCR language packs? Your PDF documents will not be removed. Choose No to keep them for a later reinstall."
LangString RemoveData ${LANG_JAPANESE} "設定・保存したスタンプ・ローカルフォントフォルダ・OCR言語パックも削除しますか？PDF文書は削除対象外です。再インストール時に使う場合は「いいえ」を選択してください。"
LangString UnFailed ${LANG_ENGLISH} "Some application files could not be removed. Close the editor and retry."
LangString UnFailed ${LANG_JAPANESE} "一部のアプリファイルを削除できませんでした。アプリを終了して再実行してください。"
!ifdef SIGN_PYTHON
  !uninstfinalize '"${SIGN_PYTHON}" "${SIGN_SCRIPT}" "%1"' = 0
!endif

!macro CheckRunning prefix
Function ${prefix}CheckRunning
  !if "${prefix}" == ""
    InitPluginsDir
    IfFileExists "$PLUGINSDIR\ScarlessCheck.exe" check_path
    SetOutPath "$PLUGINSDIR"
    File /oname=ScarlessCheck.exe "${PAYLOAD}\_internal\ScarlessUpdater.exe"
    SetOutPath "$TEMP"
check_path:
    ClearErrors
    ExecWait '"$PLUGINSDIR\ScarlessCheck.exe" --check-running "$INSTDIR\app"' $0
    IfErrors check_path_failed
    StrCmp $0 "0" check_path_ok
check_path_failed:
    MessageBox MB_OK|MB_ICONSTOP "$(Running)" /SD IDOK
    SetErrorLevel 1
    Abort
check_path_ok:
    Return
  !endif
  nsExec::ExecToStack '"$SYSDIR\tasklist.exe" /FI "IMAGENAME eq ${EXE}" /FO CSV /NH'
  Pop $0
  Pop $1
  ${If} $0 != 0
    MessageBox MB_OK|MB_ICONSTOP "$(CheckFailed)" /SD IDOK
    SetErrorLevel 1
    Abort
  ${EndIf}
  !if "${prefix}" == ""
    ${StrStr} $2 $1 "${EXE}"
  !else
    ${UnStrStr} $2 $1 "${EXE}"
  !endif
  ${If} $2 != ""
    MessageBox MB_OK|MB_ICONSTOP "$(Running)" /SD IDOK
    SetErrorLevel 1
    Abort
  ${EndIf}
FunctionEnd
!macroend
!insertmacro CheckRunning ""
!insertmacro CheckRunning "un."

Function .onInit
  SetShellVarContext current
  StrCpy $INSTDIR "$LOCALAPPDATA\Bayspair\PDF Editor"
  ReadRegStr $0 HKCU "Software\Bayspair\PDFEditorRegistration" "InstallerLanguage"
  ${If} $0 == ""
    StrCpy $LANGUAGE ${LANG_ENGLISH}
  ${EndIf}
  StrCpy $QuietUpgrade "0"
  IfSilent quiet_init interactive_init
quiet_init:
  StrCpy $LANGUAGE ${LANG_ENGLISH}
  IfFileExists "$INSTDIR\app\.bayspair-installed" quiet_upgrade 0
  IfFileExists "$INSTDIR\app.old\.bayspair-installed" quiet_upgrade init_done
quiet_upgrade:
  StrCpy $QuietUpgrade "1"
  Goto init_done
interactive_init:
  !insertmacro MUI_LANGDLL_DISPLAY
init_done:
  Call CheckRunning
FunctionEnd
Function un.onInit
  SetShellVarContext current
  !insertmacro MUI_UNGETLANGUAGE
  ${If} $INSTDIR != "$LOCALAPPDATA\Bayspair\PDF Editor"
    MessageBox MB_OK|MB_ICONSTOP "$(Unsafe)" /SD IDOK
    Abort
  ${EndIf}
  Call un.CheckRunning
FunctionEnd

!macro RemoveRegistration
  DeleteRegValue HKCU "Software\Classes\.pdf\OpenWithProgids" "${PROGID}"
  DeleteRegKey /ifempty HKCU "Software\Classes\.pdf\OpenWithProgids"
  DeleteRegKey HKCU "Software\Classes\${PROGID}"
  DeleteRegKey HKCU "Software\Classes\Applications\${EXE}"
  DeleteRegValue HKCU "Software\RegisteredApplications" "${APP}"
  DeleteRegKey HKCU "${CAP}"
  System::Call 'shell32::SHChangeNotify(i 0x08000000, i 0, p 0, p 0)'
!macroend

Section "$(MainName)" SEC_MAIN
  SectionIn RO
  Call CheckRunning
  SetOutPath "$INSTDIR"
  ; Only replace our own marked payload directories. Never recurse over INSTDIR.
  IfFileExists "$INSTDIR\app\*.*" 0 check_new
  IfFileExists "$INSTDIR\app\.bayspair-installed" check_new unsafe
check_new:
  IfFileExists "$INSTDIR\app.new\*.*" 0 check_old
  IfFileExists "$INSTDIR\app.new\.bayspair-installed" 0 unsafe
  RMDir /r "$INSTDIR\app.new"
  IfFileExists "$INSTDIR\app.new\*.*" failure 0
check_old:
  ; Preserve an interrupted upgrade backup. Do not delete until new app is in place.
  IfFileExists "$INSTDIR\app.old\*.*" 0 extract
  IfFileExists "$INSTDIR\app.old\.bayspair-installed" 0 unsafe
  ; An interrupted swap can leave both app and app.old. Restore the backup first.
  IfFileExists "$INSTDIR\app\.bayspair-installed" recover_both 0
  ClearErrors
  Rename "$INSTDIR\app.old" "$INSTDIR\app"
  IfErrors failure extract
recover_both:
  ClearErrors
  Rename "$INSTDIR\app" "$INSTDIR\app.new"
  IfErrors failure
  ClearErrors
  Rename "$INSTDIR\app.old" "$INSTDIR\app"
  IfErrors recover_failed
  RMDir /r "$INSTDIR\app.new"
  IfFileExists "$INSTDIR\app.new\*.*" failure extract
recover_failed:
  Rename "$INSTDIR\app.new" "$INSTDIR\app"
  Goto failure
extract:
  ClearErrors
  SetOutPath "$INSTDIR\app.new"
  File "${PAYLOAD}\.bayspair-installed"
  File /r /x .bayspair-installed "${PAYLOAD}\*.*"
  IfErrors failure
  SetOutPath "$INSTDIR"
  Call CheckRunning
  IfFileExists "$INSTDIR\app\.bayspair-installed" 0 activate
  ClearErrors
  Rename "$INSTDIR\app" "$INSTDIR\app.old"
  IfErrors failure
activate:
  ClearErrors
  Rename "$INSTDIR\app.new" "$INSTDIR\app"
  IfErrors rollback
  ; Keep app.old until the actual installed binary acknowledges GUI startup.
  ClearErrors
  ExecWait '"$INSTDIR\app\_internal\ScarlessUpdater.exe" --check-startup "$INSTDIR\app\${EXE}" --version "${APP_VERSION}"' $0
  IfErrors rollback_active
  StrCmp $0 "0" 0 rollback_active
  ; Keep a stable shell launcher outside the app folder. It queues opens behind the update gate.
  IfFileExists "$INSTDIR\ScarlessLauncher.exe" launcher_ready
  ClearErrors
  SetOutPath "$INSTDIR"
  File /oname=ScarlessLauncher.exe "${PAYLOAD}\_internal\ScarlessUpdater.exe"
  IfErrors rollback_active
launcher_ready:
  ; The old uninstaller is untouched if the startup probe fails.
  ClearErrors
  WriteUninstaller "$INSTDIR\Uninstall.new.exe"
  IfErrors rollback_active
  ; Replace the uninstaller only after the new app passes its probe.
  ClearErrors
  Delete "$INSTDIR\Uninstall.previous.exe"
  IfFileExists "$INSTDIR\Uninstall.exe" 0 activate_uninstaller
  Rename "$INSTDIR\Uninstall.exe" "$INSTDIR\Uninstall.previous.exe"
  IfErrors rollback_active
activate_uninstaller:
  ClearErrors
  Rename "$INSTDIR\Uninstall.new.exe" "$INSTDIR\Uninstall.exe"
  IfErrors rollback_uninstaller
  Delete "$INSTDIR\Uninstall.previous.exe"
  RMDir /r "$INSTDIR\app.old"
  CreateDirectory "$SMPROGRAMS\Bayspair"
  SetOutPath "$INSTDIR\app"
  CreateShortCut "$SMPROGRAMS\Bayspair\${APP}.lnk" "$INSTDIR\ScarlessLauncher.exe" "--open" "$INSTDIR\app\${EXE}" 0
  ; Remove only our optional registration/shortcut if the user deselects them.
  StrCmp $QuietUpgrade "1" preserve_registration
  Delete "$DESKTOP\${APP}.lnk"
  !insertmacro RemoveRegistration
preserve_registration:
  ; Migrate existing optional shell registration, without changing the Windows default app.
  IfFileExists "$DESKTOP\${APP}.lnk" 0 migrate_assoc
  CreateShortCut "$DESKTOP\${APP}.lnk" "$INSTDIR\ScarlessLauncher.exe" "--open" "$INSTDIR\app\${EXE}" 0
migrate_assoc:
  ReadRegStr $0 HKCU "Software\Classes\${PROGID}\shell\open\command" ""
  StrCmp $0 "" migrate_app_assoc
  WriteRegStr HKCU "Software\Classes\${PROGID}\shell\open\command" "" '"$INSTDIR\ScarlessLauncher.exe" --open "%1"'
migrate_app_assoc:
  ReadRegStr $0 HKCU "Software\Classes\Applications\${EXE}\shell\open\command" ""
  StrCmp $0 "" migration_done
  WriteRegStr HKCU "Software\Classes\Applications\${EXE}\shell\open\command" "" '"$INSTDIR\ScarlessLauncher.exe" --open "%1"'
migration_done:
  System::Call 'shell32::SHChangeNotify(i 0x08000000, i 0, p 0, p 0)'
  ; Keep an explicit app preference on upgrades. QSettings uses this per-user registry path.
  ReadRegStr $0 HKCU "Software\Bayspair\PDFEditor\preferences" "language"
  ${If} $0 == ""
    ${If} $LANGUAGE == ${LANG_JAPANESE}
      WriteRegStr HKCU "Software\Bayspair\PDFEditor\preferences" "language" "ja"
    ${Else}
      WriteRegStr HKCU "Software\Bayspair\PDFEditor\preferences" "language" "en"
    ${EndIf}
  ${EndIf}
  WriteRegStr HKCU "${UNKEY}" "DisplayName" "${DISPLAY_APP}"
  WriteRegStr HKCU "${UNKEY}" "DisplayVersion" "${APP_VERSION}"
  WriteRegStr HKCU "${UNKEY}" "Publisher" "Kazuya Ikeda"
  WriteRegStr HKCU "${UNKEY}" "DisplayIcon" '"$INSTDIR\app\${EXE}",0'
  WriteRegStr HKCU "${UNKEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${UNKEY}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  WriteRegStr HKCU "${UNKEY}" "QuietUninstallString" '"$INSTDIR\Uninstall.exe" /S'
  WriteRegStr HKCU "${UNKEY}" "URLInfoAbout" "https://scarlessediting.com/"
  WriteRegDWORD HKCU "${UNKEY}" "NoModify" 1
  WriteRegDWORD HKCU "${UNKEY}" "NoRepair" 1
  Goto done
rollback_uninstaller:
  IfFileExists "$INSTDIR\Uninstall.previous.exe" 0 rollback_active
  Rename "$INSTDIR\Uninstall.previous.exe" "$INSTDIR\Uninstall.exe"
rollback_active:
  Delete "$INSTDIR\Uninstall.new.exe"
  ; Do not destroy the backup if a file is locked during recovery.
  IfFileExists "$INSTDIR\app.old\.bayspair-installed" 0 rollback_fresh
  ClearErrors
  Rename "$INSTDIR\app" "$INSTDIR\app.new"
  IfErrors failure
  ClearErrors
  Rename "$INSTDIR\app.old" "$INSTDIR\app"
  IfErrors failure
  RMDir /r "$INSTDIR\app.new"
  Goto failure
rollback_fresh:
  Delete "$INSTDIR\ScarlessLauncher.exe"
  RMDir /r "$INSTDIR\app"
  Goto failure
rollback:
  IfFileExists "$INSTDIR\app.old\.bayspair-installed" 0 failure
  ClearErrors
  Rename "$INSTDIR\app.old" "$INSTDIR\app"
  IfErrors failure
failure:
  MessageBox MB_OK|MB_ICONSTOP "$(Failed)" /SD IDOK
  SetErrorLevel 1
  Abort
unsafe:
  MessageBox MB_OK|MB_ICONSTOP "$(Unsafe)" /SD IDOK
  SetErrorLevel 1
  Abort
done:
SectionEnd
Section /o "$(DesktopName)" SEC_DESKTOP
  StrCmp $QuietUpgrade "1" desktop_done
  CreateShortCut "$DESKTOP\${APP}.lnk" "$INSTDIR\ScarlessLauncher.exe" "--open" "$INSTDIR\app\${EXE}" 0
desktop_done:
SectionEnd
Section "$(AssocName)" SEC_ASSOC
  StrCmp $QuietUpgrade "1" assoc_done
  WriteRegStr HKCU "Software\Classes\${PROGID}" "" "PDF Document (Bayspair PDF Editor)"
  WriteRegStr HKCU "Software\Classes\${PROGID}\DefaultIcon" "" '"$INSTDIR\app\${EXE}",0'
  WriteRegStr HKCU "Software\Classes\${PROGID}\shell\open\command" "" '"$INSTDIR\ScarlessLauncher.exe" --open "%1"'
  WriteRegStr HKCU "Software\Classes\.pdf\OpenWithProgids" "${PROGID}" ""
  WriteRegStr HKCU "Software\Classes\Applications\${EXE}" "FriendlyAppName" "${APP}"
  WriteRegStr HKCU "Software\Classes\Applications\${EXE}\shell\open\command" "" '"$INSTDIR\ScarlessLauncher.exe" --open "%1"'
  WriteRegStr HKCU "Software\Classes\Applications\${EXE}\SupportedTypes" ".pdf" ""
  WriteRegStr HKCU "Software\Classes\Applications\${EXE}\DefaultIcon" "" '"$INSTDIR\app\${EXE}",0'
  WriteRegStr HKCU "${CAP}" "ApplicationName" "${APP}"
  WriteRegStr HKCU "${CAP}" "ApplicationDescription" "Local PDF editor"
  WriteRegStr HKCU "${CAP}" "ApplicationIcon" '"$INSTDIR\app\${EXE}",0'
  WriteRegStr HKCU "${CAP}\FileAssociations" ".pdf" "${PROGID}"
  WriteRegStr HKCU "Software\RegisteredApplications" "${APP}" "${CAP}"
  System::Call 'shell32::SHChangeNotify(i 0x08000000, i 0, p 0, p 0)'
assoc_done:
SectionEnd
!insertmacro MUI_FUNCTION_DESCRIPTION_BEGIN
  !insertmacro MUI_DESCRIPTION_TEXT ${SEC_MAIN} $(MainDesc)
  !insertmacro MUI_DESCRIPTION_TEXT ${SEC_DESKTOP} $(DesktopDesc)
  !insertmacro MUI_DESCRIPTION_TEXT ${SEC_ASSOC} $(AssocDesc)
!insertmacro MUI_FUNCTION_DESCRIPTION_END

Section "Uninstall"
  Call un.CheckRunning
  SetOutPath "$TEMP"
  IfFileExists "$INSTDIR\app\*.*" 0 un_check_new
  IfFileExists "$INSTDIR\app\.bayspair-installed" un_check_new un_unsafe
un_check_new:
  IfFileExists "$INSTDIR\app.new\*.*" 0 un_check_old
  IfFileExists "$INSTDIR\app.new\.bayspair-installed" un_check_old un_unsafe
un_check_old:
  IfFileExists "$INSTDIR\app.old\*.*" 0 un_remove
  IfFileExists "$INSTDIR\app.old\.bayspair-installed" un_remove un_unsafe
un_remove:
  ClearErrors
  RMDir /r "$INSTDIR\app"
  RMDir /r "$INSTDIR\app.new"
  RMDir /r "$INSTDIR\app.old"
  IfFileExists "$INSTDIR\app\*.*" un_failed
  IfFileExists "$INSTDIR\app.new\*.*" un_failed
  IfFileExists "$INSTDIR\app.old\*.*" un_failed
  Delete "$SMPROGRAMS\Bayspair\${APP}.lnk"
  RMDir "$SMPROGRAMS\Bayspair"
  Delete "$DESKTOP\${APP}.lnk"
  !insertmacro RemoveRegistration
  DeleteRegKey HKCU "${UNKEY}"
  DeleteRegKey HKCU "Software\Bayspair\PDFEditorRegistration"
  MessageBox MB_YESNO|MB_ICONQUESTION|MB_DEFBUTTON2 "$(RemoveData)" /SD IDNO IDNO keep_data
  DeleteRegKey HKCU "Software\Bayspair\PDFEditor"
  RMDir /r "$APPDATA\Bayspair\${APP}\stamps"
  RMDir /r "$APPDATA\Bayspair\${APP}\ocr"
  RMDir /r "$APPDATA\Bayspair\${APP}\fonts"
  RMDir "$APPDATA\Bayspair\${APP}"
  RMDir "$APPDATA\Bayspair"
keep_data:
  Delete "$INSTDIR\ScarlessLauncher.exe"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
  Goto un_done
un_unsafe:
  MessageBox MB_OK|MB_ICONSTOP "$(Unsafe)" /SD IDOK
  SetErrorLevel 1
  Abort
un_failed:
  MessageBox MB_OK|MB_ICONSTOP "$(UnFailed)" /SD IDOK
  SetErrorLevel 1
  Abort
un_done:
SectionEnd
