# Windows portable update validation (0.4.41 -> 0.4.42)

1. Keep the working 0.4.41 portable folder and make separate test copies while the app is closed. Do not test on 0.4.40 or earlier. Close all other editor instances before each installation.
2. Build 0.4.42 with Build_Windows.bat; the build checks frozen startup before packaging.
3. In Release Manager, select the 0.4.42 Portable ZIP, use release notes such as "Windows startup and update validation", and Sign & Publish. Check Published and verified.
4. Open a 0.4.41 test copy; wait for its background update check. Confirm the startup dialog and toolbar badge. Select Later. Click the badge to reopen the dialog.
5. On one copy, select Do not show update pop-ups on startup again and Later; restart and confirm that only the badge appears. Preferences can restore startup pop-ups.
6. On one copy, choose Update Now and verify the app restarts as 0.4.42. Check About and existing test settings, stamps and signatures. On another copy, select Update on Quit, close the editor, and manually reopen it to check 0.4.42.
7. For a local rollback test (no publishing a broken package), run Test_Rollback_Windows.bat and choose the original 0.4.41 portable ZIP. The test extracts it into a temporary directory, performs a real startup probe, attempts to install a synthetic invalid executable with the portable replacement routine, checks that the old files and UserData were restored, and runs another startup probe. It does not exercise the frozen updater process, signed feed, or network path; those are covered separately by the normal update test. It never changes your installed copy or R2 feed.
8. Disable Updates after testing. Do not publish any deliberately broken package.
