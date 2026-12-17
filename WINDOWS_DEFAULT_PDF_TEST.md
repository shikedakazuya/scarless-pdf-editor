# Windows default PDF association validation

- Build and manually install v0.4.49 using Setup.exe. If another PDF viewer is the default, the editor should offer Open Settings, Not now, and Don't ask again on startup.
- Open Settings registers this editor as an available PDF handler and opens the Windows settings page. Choose it for .pdf manually. Confirm that the next startup does not prompt and PDF files open via the stable launcher.
- Not now leaves the prompt eligible for next startup. Don't ask again suppresses the prompt; Help > Set default PDF app remains available.
- Portable, Store, and the hidden startup probe do not show the prompt.
- Build v0.4.50 and publish its installer and/or portable package. Verify update from 0.4.49, multiple PDF closure, queued PDF opening and Skip this version.
- The shell-launch test compares real filesystem identity rather than literal short/long path spelling. It still verifies the gate, target executable, PDF argument and working directory.
