import tempfile,threading,zipfile,json
from pathlib import Path
from PIL import Image
import studio
cancel=threading.Event()
args=cancel,lambda *_:None
with tempfile.TemporaryDirectory() as tmp:
    base=Path(tmp)
    clips=[]
    for n in ('muerte','victoria'):
        folder=base/n
        folder.mkdir()
        files=[]
        for j in range(6):
            im=Image.new('RGBA',(48,36))
            im.putpixel((11,9),(j,25,30,200))
            f=folder/f'{j:06}.png'
            im.save(f)
            files.append(f)
        d=studio.fresh(n,24,'Original')
        d.update(edge=0,columns=3,marks={1:[[1,2,3,1]]})
        clips.append(studio.Clip(folder,d,files))
    clips[1].data['mode']='Color'
    clips[1].result=clips[1].frames
    project=base/'studio.ffproj'
    studio.save(project,clips,*args)
    loaded=studio.load(project,base,*args)
    assert loaded[1].data==clips[1].data and loaded[1].output[2].read_bytes()==clips[1].frames[2].read_bytes()
    for count in (1,2):
        name='Pack '+str(count)
        folder=studio.export(loaded[:count],base,name,'Bedrock',4096,*args)
        again=studio.import_pack(folder/(name+'.mcpack'),base,*args)
        assert len(again)==count and again[0].data['fps']==24
        assert again[0].data['token']=='muerte' and len(again[0].frames)==6
        with zipfile.ZipFile(folder/(name+'.mcpack')) as z:
            assert z.testzip() is None
            hud=json.loads(z.read('ui/hud_screen.json'))
            assert not any(word in str(hud) for word in ['ruleta','azul','roja','naranja'])
            assert ('victoria' in str(hud))==(count==2)
            assert len(hud['root_panel']['modifications'][0]['value'])==count
            assert hud['ff_muerte']['uv_size']==[48,36]
            assert studio.token(clips[0].data) in str(hud)
            meta=json.loads(z.read('textures/ui/muerte.json'))
            assert sum(f['duration'] for f in meta['frames'])==250
            assert len(json.loads(z.read('manifest.json'))['modules'])==1
            with z.open('textures/ui/muerte.png') as file,Image.open(file) as atlas:
                assert atlas.size==(144,72)
                for j,frame in enumerate(meta['frames']):
                    r=frame['frame']
                    assert atlas.getpixel((r['x']+11,r['y']+9))==(j,25,30,200)
    for kind in ('Spritesheet','PNG','GIF','WebM','Minecraft'):
        folder=studio.export(loaded[:1],base,'Test'+kind,kind,4096,*args)
        assert any(f.name.lower().startswith('test') for f in folder.iterdir())
    print('Portable project, two HUD packs, metadata, alpha, grid, time and named exports OK')
