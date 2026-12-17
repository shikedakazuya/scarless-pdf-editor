# v0.4.56 macOS PDF association
- Preserve bundle identifier com.bayspair.pdfeditor and signing/notarization settings.
- Show the opt-in prompt when default-handler lookup raises an exception, unless the user has disabled the prompt.
- Help > Set default PDF app explicitly requests a change, even if startup notifications are disabled.
- Validate the installed bundle identifier before requesting a change; after completion, verify the actual default bundle and its path, retrying briefly if necessary.
- On failure show the native error or verification result, with Finder Change All instructions. Local log: ~/Library/Logs/Scarless PDF Editor/association.log.
- The source and frozen macOS build probes check native API imports and read the current default without changing OS settings. The GUI tests mock native actions.
- The exact cause of the user's v0.4.55 failure has not been reproduced on macOS.
