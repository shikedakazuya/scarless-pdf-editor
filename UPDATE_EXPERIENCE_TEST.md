# Windows update experience validation — v0.4.49 → v0.4.50

## Baseline

- Disable the live feed if necessary. Close existing editor instances, keeping user data.
- Build v0.4.49 (`Build_Windows.bat`). Install its Setup.exe manually (keep the PDF association and desktop options as desired). The old v0.4.44 updater does not contain the new progress window or launch gate. A fresh v0.4.49 Portable ZIP can also be used as a separate test copy.
- Run `Release_Manager_Windows.bat`. Enter Account ID, Connect, Access Key ID and Secret Access Key once, with Remember in OS credential store selected. Optional signing passphrase storage is off by default. Quit and reopen Manager; confirm automatic reconnection. Config.ini can be selected with Open or Save as. It must not contain secrets. Moving the INI to another PC does not transfer the OS vault credentials; enter them once on that machine. Keep the original PEM and its passphrase backup independent of the vault.

## Test update

- Build v0.4.50 (version-only target using the same implementation).
- Run its Release Manager, select the same Config.ini if necessary. Select Setup.exe for windows-installer-x64. Clear the portable entry if testing only installer. Sign & Publish after confirming the target.
- Open two or more PDFs via the registered PDF association, and detach one tab into a separate window. Confirm they belong to the same editor process for that installation. Edit a PDF without saving.
- Start Update Now. Confirm the all-documents question. Cancel at the save prompt: all windows and tabs must remain. Repeat, approve each save or discard. A standalone update progress window should appear before the editor closes, remain visible throughout installation/startup validation, then close.
- While the progress window is visible, double-click a different PDF using the installed association, or use the Start menu shortcut. The stable launcher waits behind the update gate and opens the requested PDF after the update. Verify About v0.4.50 and preservation of user settings, stamps and signatures.
- A direct EXE or previously pinned shortcut pointing at `app/Bayspair PDF Editor.exe` can bypass the stable launcher; do not use it during replacement. The portable EXE is also replaceable and should be opened after the update window closes. The registered installer association and newly generated shortcuts are the scope of the queued launch implementation.
- Repeat on a v0.4.49 portable test copy by publishing the appropriate Portable.zip. Do not use the installed app's PDF association to test portable routing.
- Test Skip this version before accepting: restart v0.4.49 and verify no popup for 0.4.50, but the badge and Help > Check for updates remain available. Later releases should trigger a new startup dialog (the GUI smoke test covers different versions).
- Disable the feed when testing is finished. Do not make public releases until native tests, license/corresponding-source review, signing and platform requirements are complete.

The progress window cannot make a direct replaceable EXE launch safe; native Windows file locking and power-loss recovery still require real-machine testing. The existing portable startup rollback and installer startup probe are retained. No remote or native GUI tests were performed here.
