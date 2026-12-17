# Cursor and Release Manager validation

- Build v0.4.49 and install manually with Setup.exe. The Qt Release Manager smoke test now compares Config.ini file identity instead of path spelling (Windows 8.3 aliases). All tests remain enabled.
- In single-page and continuous/spread layouts, select Check or X. Blank area: crosshair. Existing Check/X (including the existing hit tolerance): four-direction move arrow. Drag and release: cursor follows the actual target again.
- Select Erase: eraser cursor with cross hotspot; click the annotation to remove it. Undo restores it. Switch to a different tool: cursor returns to the normal design.
- Build v0.4.50 and publish the installer package to test v0.4.49 to v0.4.50.
