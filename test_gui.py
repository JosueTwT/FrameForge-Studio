import tkinter as tk
from PIL import Image
from app import App
import time
root=tk.Tk()
a=App(root)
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
    a.view.set(v);a.draw()
a.threshold.set(20)
assert a.preview is None
a.close()
