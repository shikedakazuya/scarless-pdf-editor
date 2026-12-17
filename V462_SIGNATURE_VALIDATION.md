# v0.4.62 validation

- 253 non-GUI unit tests passed on Linux, including independent path removal, hole preservation, quarter-turn and arbitrary rotation, and direct in-memory vector insertion/reopening of a PDF.
- Python compilation checked. Native macOS/Windows GUI, camera and packaging are not verified here because PySide6 is unavailable. A native Qt signature dialog smoke check is included and invoked by the formal build.
- Crop, orientation and tracing parameter changes regenerate elements and reset manual removals. Connected ink remains one component. Exported SVG bounds reflect the retained components.
- v0.4.61 development asset path fix integrated; production source release flow and signing configuration retained.
