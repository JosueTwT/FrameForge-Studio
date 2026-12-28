import tkinter as tk
from PIL import Image
from app import App
import time
root=tk.Tk()
a=App(root,startup=False)
root.update()
a.mode.set("Color")
f=a.base/"f.png"
im=Image.new("RGB",(60,40),"black");im.paste("red",(5,5,15,15));im.save(f)
a.frames=[f];a.go(0);a.preview_frame()
end=time.monotonic()+15
while a.busy and time.monotonic()<end:
    root.update();time.sleep(.03)
assert a.preview and a.view.get()=="Selección"
for v in ("Transparencia","Máscara","Original","Selección"):
    a.choose_view(v);assert a.view.get()==v and a.views[v].instate(["selected"])
a.threshold.set(20)
assert a.preview is None
a.close()

import updater
from unittest.mock import patch
def children(w):
    for child in w.winfo_children():
        yield child
        yield from children(child)
info=dict(current=updater.VERSION,latest="1.5.0",notes="Prueba",available=True)
root=tk.Tk()
with patch.object(updater,"check",return_value=info),patch.object(updater,"save_skip") as saved,patch.object(updater,"should_notify",return_value=True):
    a=App(root)
    end=time.monotonic()+6
    while not root.grab_current() and time.monotonic()<end:
        root.update()
        time.sleep(.03)
    for title,expected in [("Recordar más tarde",""),("Saltar actualización","1.5.0")]:
        dialog=root.grab_current()
        assert dialog is not None
        buttons={b.cget("text"):b for b in children(dialog) if b.winfo_class()=="TButton"}
        assert len(buttons)==3 and "Instalar ahora" in buttons
        buttons[title].invoke()
        saved.assert_called_with(expected)
        if not expected:a._update_result(info,False)
    a.close()
