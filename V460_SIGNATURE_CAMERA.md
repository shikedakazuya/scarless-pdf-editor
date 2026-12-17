# v0.4.60 signature workflow

- Toolbar: separate image, stamp and pen/signature icons. Signature > Register offers Photo to Vector Signature (default) and Register as is (PNG/JPG/SVG). Drag a placement rectangle and choose a saved template. New signatures are stored in `signatures/`, stamps in `stamps/`; the signature picker also offers Show legacy / stamp templates (enabled initially when there are no new signatures), with existing stamp-folder templates marked Legacy / stamp. No migration or deletion.
- Vector registration: Open photo, Take photo / camera, Paste photo, horizontal flip, crop, threshold, smoothing and SVG registration. The camera picker supports OS-enumerated cameras including iPhone Continuity Camera when exposed. This is live camera capture, not the native iPhone Take Photo remote import sheet. If iPhone is not enumerated, import the photo via file or paste.
- Camera runs only in the dialog. Capture uses the current video frame; the flip setting applies to the captured frame, and the vector dialog offers a second flip correction. Cancel closes camera and saves nothing.
- Mac: camera usage string, Continuity Camera device type opt-in, camera-only hardened runtime entitlement; no microphone permission. The existing Developer ID/notary pipeline is retained.
- Source release: native build snapshots now include camera code, entitlement and assets. Review Qt Multimedia and any packaged FFmpeg/codec dependencies before finalizing corresponding source.

## Native smoke checklist
1. Build both OSes and verify separate icons and Register choices. Register a raw image and a vector photo. Reopen, place and move each. Existing legacy templates remain accessible.
2. Open camera, deny permission and check message. Allow camera, choose a device, verify mirrored preview and final image, capture, crop and register. Cancel and confirm camera light turns off.
3. On Mac, enable Continuity Camera and see whether iPhone is listed; capture and verify vector result. Test on installed signed/notarized bundle.
4. Verify source snapshot includes new files and that source-review gate remains enabled.
