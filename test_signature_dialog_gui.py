# SPDX-License-Identifier: AGPL-3.0-only
"""Native Qt smoke check, without camera access or saved templates."""
import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PySide6.QtWidgets import QApplication
from PIL import Image, ImageDraw
from signature_dialog import SignatureDialog

def main():
    app=QApplication.instance() or QApplication([])
    dlg=SignatureDialog(None,one_time=True);dlg.show();app.processEvents()
    photo=Image.new('RGB',(220,120),'white');d=ImageDraw.Draw(photo)
    d.ellipse((15,15,85,85),outline='black',width=10);d.line((165,12,165,94),fill='black',width=5)
    dlg.set_photo(photo);dlg.timer.stop();dlg.refresh();app.processEvents()
    assert dlg.save.text()=='Insert signature' and dlg.save.isEnabled()
    assert len(dlg.elements)==2 and dlg.result.count(b'<path ')==2
    dlg.preview.items_by_id[0].setSelected(True);dlg.delete_selected()
    assert dlg.result.count(b'<path ')==1 and dlg.undo_button.isEnabled()
    dlg.undo_delete();assert dlg.result.count(b'<path ')==2
    dlg.angle.setValue(90);dlg.timer.stop();dlg.refresh();assert dlg.full_photo.size==(120,220)
    dlg.close();app.processEvents()
    unified=SignatureDialog(None,registered_picker=lambda:'/example/registered.svg');assert unified.save.text()=='Insert only' and not unified.insert_register.isEnabled()
    unified.set_photo(photo);unified.timer.stop();unified.refresh();assert unified.save.isEnabled() and unified.insert_register.isEnabled()
    unified.accept_and_register();assert unified.register_on_insert
    registered=SignatureDialog(None,registered_picker=lambda:'/example/registered.svg');registered.choose_registered();assert registered.registered_path=='/example/registered.svg' and not registered.register_on_insert
    print('Signature editor GUI smoke check passed.')

if __name__=='__main__':main()
