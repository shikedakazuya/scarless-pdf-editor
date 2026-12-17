# Windows updater GUI acceptance test

1. Build v0.4.51 and install it manually, or update to it from an existing working build. That initial transition uses the old updater UI.
2. Build v0.4.52, select the desired Windows artifact in Release Manager and publish. Use a test installation, not a public release.
3. Launch v0.4.51, choose Update Now, confirm document closure, and check that the separate Qt progress window appears before the editor closes. The window stays visible during verification, installation and startup checks. It cannot be closed during installation. Verify the app relaunches and About shows v0.4.52.
4. Repeat from a separate v0.4.51 test installation with Update on Quit; the editor should stay closed after successful update. Test the portable and installer channels separately. For installer, open a PDF through the associated launcher during installation and confirm it opens after the update gate is released.
5. Set the editor language to Japanese and confirm the update-specific offer and progress are English. PDF save/discard prompts continue to use normal editor localization. OS diagnostics and developer-authored release notes are shown verbatim.
6. For an isolated failure test, download an update with Update on Quit, disable the feed in Release Manager, and quit. The helper should decline the withdrawn update, show a failure message with diagnostic details and log location, and leave program files intact. Re-enable the feed only after testing. This does not simulate failed startup; the existing Test_Rollback_Windows.bat is the separate portable startup rollback test.

The standalone helper is a one-file Qt build, and will be larger than the previous Tk helper. Its pre-close readiness timeout is 90 seconds. No change to signing, package validation, installation transaction, or rollback mechanics. Native Windows build and GUI verification remain required.
