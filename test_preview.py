import sys,threading,tempfile
from pathlib import Path
from unittest.mock import patch
from PIL import Image
import engine
with tempfile.TemporaryDirectory() as folder:
    f=Path(folder)/"013042.png"
    im=Image.new("RGB",(30,20),"black");im.paste("red",(5,5,15,15));im.save(f)
    opts=dict(mode="Color",threshold=10,softness=5,color=(0,0,0),grow=0,feather=0,particles="No")
    cancel=threading.Event()
    args=(f,[(1,10,10,1)],opts,"Tiny (rápido)","cpu",cancel,lambda *_:None)
    res=engine.preview_frame(*args)
    assert res.getchannel("A").getbbox()==(5,5,15,15)
    def fake(frames,marks,masks,*rest):
        assert frames==[f] and marks=={0:args[1]}
        masks.mkdir();res.getchannel("A").save(masks/"000000.png")
    opts["mode"]="SAM 2"
    with patch.object(engine,"sam_masks",fake):
        assert engine.preview_frame(*args).tobytes()==res.tobytes()
    cancel.set();opts["mode"]="Color"
    try:engine.preview_frame(*args)
    except engine.Cancelled:pass
    else:raise AssertionError
    import os
    os.environ["LOCALAPPDATA"]=folder
    old=sys.stdout,sys.stderr
    try:
        sys.stdout=sys.stderr=None
        import app
        sys.stderr.write("prueba sin consola\n")
        sys.stdout.flush()
        assert "prueba sin consola" in app.LOG.read_text()
        app.stream.close()
    finally:sys.stdout,sys.stderr=old
print("Color, simulated SAM routing, cancellation and missing streams OK")
