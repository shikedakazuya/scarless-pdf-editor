# v0.4.58 Smart Copy line structure

The full non-GUI build suite (236 tests) passed on Linux. Added eight regression tests for Japanese resume-like line structure, selection fragments and unselected neighbors, separate columns, headings and bullets, explicit modes and manual overrides, citation/hyphen offsets, and leaving duplicate text untouched. The original v0.4.55 paragraph-indent regression is retained. These are synthetic PDFs, not the user's original resume PDF.

Native GUI smoke coverage now includes the blue markers, the review table, overriding a line break and the refreshed result. PySide6 was not available in the execution environment, so that GUI test has not been run here. The usual build scripts retain the target-machine smoke-test gate. No changes to association, update keys, code signing or notarization logic.
