# v0.4.61 — SVG and save safety

- All SVG imports use MuPDF SVG-to-PDF form conversion; only thumbnail previews are rasterized. Embedded raster content in an SVG remains raster; complex SVG renderer features may not be supported. The original SVG is retained in a compressed stream for re-registration. Legacy Scarless SVG annotations are still readable.
- PNG RGB/alpha streams are compressed losslessly at insertion. Normal unsigned save, extraction and undo snapshots use deflate; existing round-trip page image and extracted text verification stays enabled for normal Save.
- Signed/certified PDFs are protected read-only. Save is a no-op on the same unchanged source; Save As copies the original bytes. Batch compress skips signed PDFs. The detection is structural, not a cryptographic validation or permission evaluator. Permitted incremental editing (DocMDP P2/P3) and certificate-based signing are not implemented in this release. Obtain a suitable unsigned original or use a signing workflow that respects the existing certification policy.
- NSIS temporary output filename is ScarlessInstaller.exe.
- Regression tests cover an external path-only SVG, exact SVG recovery, lack of image XObjects, large transparent PNG compression, synthetic signed dictionary protection and empty signature widgets.
- GUI and native Windows/macOS builds require native testing.

## Local verification

245 non-GUI tests passed with PyMuPDF 1.26.7. A supplied certified PDF was blocked from editing; an unchanged Save As copy was byte-identical, all 16 pages rendered identically, and pdfsig reported Signature is Valid for both. A separate synthetic path-only SVG placed on a blank page increased file size from 460 to 1,582 bytes. No actual original user SVG was supplied.
