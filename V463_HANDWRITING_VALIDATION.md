# v0.4.63 validation

- Unified toolbar entry, registered template selection, new-photo vector editor, and deferred optional registration.
- Existing 253 non-GUI unit tests passed on Linux. Python compilation checked.
- Native Qt smoke tests updated for the new workflow; not executed here because PySide6 is unavailable. Native build and camera operation are not verified.
- Registered signatures bypass retracing and duplicate registration. Canceling pending placement clears it without saving a template.
- Existing developer build and release source packaging retained.
