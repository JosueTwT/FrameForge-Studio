from pathlib import Path
import io,tempfile,threading,zipfile,json,wave
from PIL import Image
import engine,studio,motors
cancel=threading.Event()
def log(*args):pass
with tempfile.TemporaryDirectory() as f:
    root=Path(f)
    src=root/'src'
    src.mkdir()
    frames=[]
    for i in range(6):
        im=Image.new('RGBA',(80,48),(0,0,0,255))
        im.paste((220,0,0,255),(10+i,10,35+i,35))
        frames.append(src/f'{i:06}.png')
        im.save(frames[-1])
    d=studio.fresh('flash',10,'Ligero')
    d.update(device='cpu',track=False,marks={1:[[1,16,13,1]],4:[[1,20,20,1]]},delay=80,volume=65)
    c=studio.Clip(root,d,frames)
    motors.run(frames,d['marks'],root/'m',d,cancel,log)
    for i in range(6):
        with Image.open(root/'m'/f'{i:06}.png') as m:assert m.getbbox()[0]==(11 if i<4 else 14)
    engine.render(frames,root/'m',root/'out',d,cancel,log)
    c.result=sorted((root/'out').glob('*.png'))
    d['paint']={1:[[False,8,[[15,15],[24,15]]],[True,4,[[4,4]]]]}
    with wave.open(str(root/'input.wav'),'wb') as audio:
        audio.setparams((1,2,44100,0,'NONE',''))
        audio.writeframes(b'\0\0'*2205+b'\xff\x3f'+b'\0\0'*13000)
    studio.import_sound(c,root/'input.wav',cancel)
    studio.save(root/'test.ffproj',[c],cancel,log)
    c=studio.load(root/'test.ffproj',root,cancel,log)[0]
    assert c.data['paint']==d['paint'] and (c.path/'sound.wav').exists()
    out=studio.export([c],root,'Pack','Bedrock',8192,cancel,log,'native',True)
    with zipfile.ZipFile(out/'Pack.mcaddon') as z:
        with zipfile.ZipFile(io.BytesIO(z.read('RP.mcpack'))) as rp,zipfile.ZipFile(io.BytesIO(z.read('BP.mcpack'))) as bp:
            defs=json.loads(rp.read('sounds/sound_definitions.json'))['sound_definitions']
            event=next(iter(defs))
            assert rp.read(defs[event]['sounds'][0]+'.ogg')[:4]==b'OggS'
            lines=bp.read('functions/ff/flash.mcfunction').decode().splitlines()
            assert lines[0]=='title @s title flash' and lines[1].startswith('playsound '+event+' @s')
            assert json.loads(bp.read('manifest.json'))['dependencies'][0]['uuid']==json.loads(rp.read('manifest.json'))['header']['uuid']
            assert 'ui/hud_screen.json' in rp.namelist()
    out=studio.export([c],root,'Raw','PNG',8192,cancel,log)
    png=sorted(out.glob('*.png'))
    with Image.open(png[1]) as im:
        assert im.getpixel((20,15))[3]==0 and im.getpixel((4,4))[3]==255
    with Image.open(png[2]) as im:assert im.getpixel((20,15))[3]==255
    out=studio.export([c],root,'Video','WebM',8192,cancel,log,sound=True)
    assert b'A_OPUS' in (out/'Video.webm').read_bytes()
    print('Bedrock BP/RP, audio, project roundtrip, brush, eraser, fixed keyframes and WebM Opus OK')
