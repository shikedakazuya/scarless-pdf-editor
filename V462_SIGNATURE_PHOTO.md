# v0.4.62 — Signature photo workspace

- Crop commits the displayed region to a working image; subsequent rotation and horizontal flip affect only this region. Repeated crop is supported. Reset crop / photo restores the original photo and orientation.
- Rotation is computed from the current working base, not the last interpolated image. 90-degree buttons, numeric angle and horizontal modifier-drag share the same angle. Vector tracing is deferred until release for drag rotation.
- Middle drag pans the photo view only; wheel zooms around the pointer; Fit photo restores the view. Unmodified left drag crops. Panning and zooming never change the exported signature.
- File > Controls & Shortcuts > Signature photo / camera: configure pan and rotate independently from PDF gestures; persisted in QSettings. Duplicate bindings rejected. Ctrl on Windows / Command on macOS by default.
- Camera live preview has 90-degree rotation buttons; captured image matches preview orientation and flip. No changes to camera permissions or capture backend.
- v0.4.61 lossless compression, SVG vector placement, signed PDF protection, source release and NSIS fixes retained.
- Validation: pure Python tests exercise crop, rotate, recrop, flip, reset, vector output and mouse binding conflicts. Native GUI/camera/build are not verified in this Linux environment (PySide6 unavailable).
