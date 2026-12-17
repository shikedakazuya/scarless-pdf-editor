# v0.4.61 validation

- 246 non-GUI unit tests passed on Linux (Python 3.13, PyMuPDF 1.26.7).
- Tested development-channel detection, distinct bundle metadata, isolated PyInstaller arguments, source archive allowlist and output rollback with temporary fixtures.
- Python syntax checks and shell syntax checks passed.
- Native macOS/Windows builds, Qt GUI appearance, camera permission and hardware capture remain unverified in this environment (PySide6 is unavailable here).
- Development build: no installer, updater, Developer ID, notarization or release packages. macOS uses ad-hoc signing and a separate bundle identifier; real permission retention across rebuilds is not guaranteed. Close the app before rebuilding.
- Production release/source review process is unchanged. Native build and exact upstream corresponding-source collection are still required for publication.
- NSIS temporary candidate filename is now ScarlessInstaller.exe; the previous short-path staging logic remains.
