# Third-party notices — release candidate

This project elects AGPL-3.0-only for its original application code. It does not relicense third-party components.

- PyMuPDF / MuPDF — Artifex Software, Inc. and other contributors. AGPLv3 or commercial; this application uses AGPLv3. https://pymupdf.io/licensing ; https://mupdf.com/
- PySide6 / Shiboken6 / Qt — The Qt Company and contributors. GPLv3/LGPLv3/commercial options; for the open-source modules shipped here, follow applicable GPL/LGPL terms. https://doc.qt.io/qtforpython-6/licenses.html
- Python — Python Software Foundation and contributors; PSF license and bundled component licenses. https://docs.python.org/3/license.html
- PyInstaller — PyInstaller contributors; GPL with bootloader distribution exception, and bundled component terms. https://pyinstaller.org/en/stable/license.html
- Tesseract (optional language data and OCR engine) — Apache-2.0 and applicable embedded component notices. https://github.com/tesseract-ocr/tesseract ; https://github.com/tesseract-ocr/tessdata
- Other embedded libraries, fonts and codecs are determined by the exact binary build. Keep the original upstream notices and inspect the wheel and native libraries, not just pip metadata.

The build script collects available installed-wheel notices and exact package versions. This file is an initial inventory, not a complete binary license audit. Before publishing, include all applicable notices and make the exact complete corresponding source available with each binary. See RELEASE_CHECKLIST.md.

- fontTools — fontTools contributors; MIT license. https://github.com/fonttools/fonttools
  User-registered font files are not bundled or distributed by this project.

- pypdf — pypdf contributors; BSD-3-Clause. https://github.com/py-pdf/pypdf

- Optional OCR models: Tesseract tessdata_fast 4.1.0, Apache-2.0. https://github.com/tesseract-ocr/tessdata_fast/tree/4.1.0 ; license text: OCR_APACHE_LICENSE.txt. Models are downloaded separately; manually imported models retain their own terms.

- cryptography — Python Cryptographic Authority and contributors; Apache-2.0 OR BSD-3-Clause; bundled native dependencies have their own notices. https://github.com/pyca/cryptography

- Pillow — Pillow contributors, HPND license; bundled codecs/libraries may have separate terms. See installed wheel notices and https://pillow.readthedocs.io/en/stable/about.html. Used for local photo-to-vector signature tracing.

- Qt Multimedia is included for local still-frame camera capture. Audit the actual shipped Qt Multimedia backend, permission plugins, FFmpeg and/or platform media libraries and bundled codec licenses, notices, source and build configuration before publishing. No recording or audio capture is used by this feature.
