"""Headless smoke test: python test_engine.py (no SAM or GPU needed)."""
import tempfile, threading, json
from pathlib import Path
from PIL import Image, ImageDraw
import engine

def main():
    cancel=threading.Event()
    with tempfile.TemporaryDirectory() as t:
        base=Path(t); src=base/"src";src.mkdir()
        for i in range(5):
            im=Image.new("RGB",(64,64),"black");d=ImageDraw.Draw(im)
            d.rectangle((8+i,10,25+i,30),fill="red");d.point((55,55),fill="white")
            im.save(src/f"{i:06d}.png")
        video=base/"test.mkv"
        engine.run_ff(["-framerate","10","-i",src/"%06d.png","-c:v","ffv1",video],cancel)
        assert engine.probe(video)==10
        frames=engine.extract(video,base/"frames",10,0,cancel,lambda *_:None)
        assert len(frames)==5
        s=dict(mode="Color",color=(0,0,0),threshold=10,softness=10,particles="No",radius=0,grow=0,feather=0)
        out=base/"out";engine.render(frames,None,out,s,cancel,lambda *_:None)
        rgba=sorted(out.glob("*.png"))
        with Image.open(rgba[0]) as im:
            assert im.mode=="RGBA" and im.getpixel((0,0))[3]==0 and im.getpixel((12,12))[3]==255 and im.getpixel((55,55))[3]==255
        for kind in ("PNG","GIF","WebM","Spritesheet","Minecraft"):
            dest=base/kind;engine.export_frames(rgba,dest,kind,10,2,512,cancel,lambda *_:None)
            assert json.loads((dest/"animacion.json").read_text())["frames"]==5
        with Image.open(base/"GIF"/"animacion.gif") as im:
            assert im.n_frames==5 and im.convert("RGBA").getpixel((0,0))[3]==0
        assert (base/"WebM"/"animacion.webm").stat().st_size>0
        engine.run_ff(["-c:v","libvpx-vp9","-i",base/"WebM"/"animacion.webm","-frames:v","1",base/"decoded.png"],cancel)
        with Image.open(base/"decoded.png") as im: assert im.convert("RGBA").getpixel((0,0))[3]==0
        with Image.open(base/"Minecraft"/"textura.png") as im: assert im.size==(64,320)
        assert len(json.loads((base/"Spritesheet"/"atlas.json").read_text())["frames"])==5
        odd=base/"odd.png"
        Image.new("RGBA",(30,16),"red").save(odd)
        engine.export_frames([odd],base/"Square","Minecraft",10,1,64,cancel,lambda *_:None)
        with Image.open(base/"Square"/"textura.png") as im:
            assert im.size==(30,30) and im.getpixel((0,0))[3]==0 and im.getpixel((0,7))[3]==255
        print("OK: extraction, RGB keying, and five export formats; GIF/WebM alpha verified.")
if __name__=="__main__":main()
