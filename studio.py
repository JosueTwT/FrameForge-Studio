"""Portable project format and Bedrock HUD compiler."""
import json, re, math, uuid, zipfile, tempfile, shutil, unicodedata
from pathlib import Path
from PIL import Image
import engine

def slug(s):
    value=re.sub('[^a-z0-9_-]+','_',unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower()).strip('_-')
    if not value or len(value)>64 or re.fullmatch('con|nul|aux|prn|com[0-9]|lpt[0-9]',value):
        raise ValueError("Elige un nombre de 1 a 64 caracteres con letras o números.")
    return value

def fresh(name,fps,mode):
    return dict(name=name,fps=fps,mode=mode,model='tiny',device='auto',color=[0,0,0],threshold=22,softness=24,
        particles='No',radius=10,grow=0,feather=0,marks={},offset_x=0,offset_y=0,scale=100,layer=31,
        cycles=1,token=name,legacy=False,edge=0,columns=8,fit=False,palette=[],tool='Trazo',action='Quitar',analysis=512)

class Clip:
    def __init__(self,path,data,frames,result=None):
        self.path=path
        for key,value in fresh(data['name'],data['fps'],data['mode']).items():
            if key not in data:data[key]=value
        self.data=data
        self.frames=frames
        self.result=result or []
        self.index=0
        self.preview=None
        self.mask=False
    @property
    def output(self):
        if self.data['mode']=='Original':return self.frames
        if not self.result:raise ValueError('Procesa primero «'+self.data['name']+'» o usa el método Original.')
        return self.result

def save(path,clips,cancel,report):
    path=Path(path)
    temp=None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:temp=Path(f.name)
        with zipfile.ZipFile(temp,'w',allowZip64=True) as z:
            items=[]
            for i,c in enumerate(clips):
                items.append(dict(settings=c.data,count=len(c.frames),ready=bool(c.result)))
                for key,files in [('src',c.frames),('out',c.result)]:
                    for j,file in enumerate(files):
                        engine.check(cancel)
                        z.write(file,f'{i}/{key}/{j:06}.png')
                report(100*(i+1)/len(clips),'Guardando '+c.data['name'])
            z.writestr('project.json',json.dumps(dict(version=1,clips=items)))
        temp.replace(path)
    finally:
        if temp:temp.unlink(missing_ok=True)

def load(path,base,cancel,report):
    clips=[]
    with zipfile.ZipFile(path) as z:
        if z.getinfo('project.json').file_size>16000000:raise ValueError('Proyecto demasiado grande.')
        doc=json.loads(z.read('project.json'))
        if doc['version']!=1 or not doc['clips']:raise ValueError('Proyecto vacío o incompatible.')
        if sum(i.file_size for i in z.infolist())>shutil.disk_usage(base).free:raise ValueError('Falta espacio temporal.')
        for i,item in enumerate(doc['clips']):
            d=item['settings']
            slug(d['name'])
            if not (0<d['fps']<=1000 and 0<item['count']<=len(z.namelist())):raise ValueError('Tiempos inválidos.')
            d['marks']={int(k):v for k,v in d['marks'].items()}
            root=Path(tempfile.mkdtemp(dir=base))
            def images(key):
                folder=root/key
                folder.mkdir()
                files=[]
                for j in range(item['count']):
                    engine.check(cancel)
                    dest=folder/f'{j:06}.png'
                    with z.open(f'{i}/{key}/{dest.name}') as src,dest.open('wb') as out:shutil.copyfileobj(src,out)
                    with Image.open(dest) as img:
                        if img.format!='PNG':raise ValueError('Fotograma inválido.')
                        img.verify()
                    files.append(dest)
                return files
            clips.append(Clip(root,d,images('src'),images('out') if item['ready'] else []))
            report(100*(i+1)/len(doc['clips']),'Abriendo '+d['name'])
    return clips

def token(d):
    if not re.fullmatch('[A-Za-z0-9_-]{1,64}',d['token']):raise ValueError('El activador admite letras sin tildes, números, _ y -.')
    return (','+' '*50 if d['legacy'] else '')+d['token']

def command(d):return '/title @s title '+token(d)

def put(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')

def grid(c,limit,quality='fit'):
    """Choose a uniform grid. Native ignores the profile cap. Fixed uses the requested column count."""
    with Image.open(c.frames[0]) as im:w,h=im.size
    d=c.data
    n=len(c.frames)
    if quality in ('native','fixed'):
        if quality=='fixed':cols=min(n,max(1,d['columns']))
        else:
            cols=min(range(1,n+1),key=lambda x:(max(w*x,h*math.ceil(n/x)),x*math.ceil(n/x)))
        return w,h,cols,math.ceil(n/cols)
    if d['edge']:
        ratio=min(1,d['edge']/max(w,h))
        w,h=max(1,round(w*ratio)),max(1,round(h*ratio))
    best=None
    for cols in range(1,min(limit,n)+1):
        rows=math.ceil(n/cols)
        ratio=min(1,limit/(cols*w),limit/(rows*h))
        fw,fh=int(w*ratio),int(h*ratio)
        if min(fw,fh)<1:continue
        rank=(fw*fh,-(rows*cols-n),-abs(cols-d['columns']))
        if best is None or rank>best[0]:best=(rank,(fw,fh,cols,rows))
    if not best:raise ValueError('Demasiados fotogramas para una textura. Reduce los FPS.')
    return best[1]

def resolution(c,limit,quality='fit'):
    with Image.open(c.frames[0]) as im:src=im.size
    w,h,x,y=grid(c,limit,quality)
    return (f"{c.data['name']}   ·   {src[0]} × {src[1]} → {w} × {h} px"
        f"\nPNG {x*w} × {y*h} px   ·   {x} × {y} celdas   ·   {x*y*w*h/1e6:.1f} MP", (w,h)!=src)

def write_sheet(path,files,grid_spec,cancel,progress):
    """Stream RGBA scanlines in strips. Only a single row of frames is retained."""
    import zlib, struct
    w,h,cols,rows=grid_spec
    width,height=w*cols,h*rows
    if max(width,height)>2147483647:raise ValueError('Dimensiones fuera del formato PNG.')
    pack=lambda i:struct.pack('>I',i)
    frames=[]
    with path.open('wb') as out:
        def chunk(kind,data):
            out.write(pack(len(data))+kind+data+pack(zlib.crc32(kind+data)))
        out.write(b'\x89PNG\r\n\x1a\n')
        chunk(b'IHDR',pack(width)+pack(height)+bytes([8,6,0,0,0]))
        codec=zlib.compressobj(5)
        for line in range(rows):
            strip=Image.new('RGBA',(width,h))
            for col in range(cols):
                j=line*cols+col
                if j>=len(files):break
                engine.check(cancel)
                with Image.open(files[j]) as im:
                    rgba=im.convert('RGBA')
                    if rgba.size!=(w,h):rgba=rgba.resize((w,h),Image.Resampling.LANCZOS)
                    strip.paste(rgba,(col*w,0))
                frames.append(dict(frame=j,page=0,x=col*w,y=line*h,w=w,h=h))
                progress(j+1)
            for y in range(h):
                if y%32==0:engine.check(cancel)
                block=codec.compress(b'\x00'+strip.crop((0,y,width,y+1)).tobytes())
                if block:chunk(b'IDAT',block)
            del strip
        chunk(b'IDAT',codec.flush())
        chunk(b'IEND',b'')
    return frames

def bedrock(clips,dest,name,limit,cancel,report,quality='fit'):
    if not clips:raise ValueError('Selecciona una animación.')
    title=json.loads(Path(__file__).with_name('title.json').read_text())
    hud={'namespace':'hud','hud_title_text':title}
    triggers=[]
    factories=[]
    commands=[]
    pack=dest/name
    textures=pack/'textures/ui'
    textures.mkdir(parents=True)
    for k,c in enumerate(clips):
        d=c.data
        key=slug(d['name'])
        base='ff_'+key
        if base in hud or token(d) in triggers:raise ValueError('Usa nombres y activadores distintos para cada animación.')
        triggers.append(token(d))
        commands.append(command(d))
        files=c.output
        w,h,cols,rows=grid(c,limit,quality)
        write_sheet(textures/(key+'.png'),files,(w,h,cols,rows),cancel,
            lambda j:report(100*(k+j/len(files))/len(clips),'Atlas · '+key))
        frames=[]
        for j in range(len(files)):
            x,y=j%cols*w,j//cols*h
            ms=round((j+1)*1000/d['fps'])-round(j*1000/d['fps'])
            frames.append(dict(filename=f'{key}_{j:06}.png',frame=dict(x=x,y=y,w=w,h=h),rotated=False,trimmed=False,
                spriteSourceSize=dict(x=0,y=0,w=w,h=h),sourceSize=dict(w=w,h=h),duration=ms))
        put(textures/(key+'.json'),dict(frames=frames*d['cycles'],meta=dict(app='FrameForge Studio',image=key+'.png',format='RGBA8888',size=dict(w=cols*w,h=rows*h),scale='1')))
        life=sum(f['duration'] for f in frames)*d['cycles']/1000
        hud[base]=dict(type='image',force_texture_reload=True,layer=d['layer'],offset=[d['offset_x'],d['offset_y']],
            texture='textures/ui/'+key,anchor_from='center',anchor_to='center',size=[str(d['scale'])+'%',str(d['scale'])+'%'],
            keep_ratio=d['fit'],alpha='@hud.'+base+'_life',uv='@hud.'+base+'_uv',uv_size=[w,h],disable_anim_fast_forward=True,
            bindings=[dict(binding_name='#hud_title_text_string'),dict(binding_type='view',source_property_name="(#hud_title_text_string = '"+token(d)+"')",target_property_name='#visible')])
        hud[base+'_uv']=dict(anim_type='aseprite_flip_book',initial_uv=[0,0])
        # Bind lifetime to the image alpha. The UV animation must not own the control.
        hud[base+'_life']={'anim_type':'alpha','easing':'linear','from':1,'to':1,
            'duration':max(.001,life-.001),'next':'@hud.'+base+'_stop'}
        hud[base+'_stop']={'anim_type':'alpha','easing':'linear','from':1,'to':0,
            'duration':.001,'destroy_at_end':base}
        hud[base+'_factory']=dict(type='panel',factory=dict(name='hud_title_text_factory',control_ids=dict(hud_title_text=base+'@hud.'+base)))
        factories.append({base+'_factory@hud.'+base+'_factory':{}})
    expr='('+' and '.join("not (#text = '"+t+"')" for t in triggers)+')'
    title['controls'][0]['title_frame']['controls'][1]['title']['bindings'].append(dict(binding_type='view',source_property_name=expr,target_property_name='#visible'))
    title['bindings']=[dict(binding_name='#hud_title_text_string'),dict(binding_type='view',source_property_name=expr.replace('#text','#hud_title_text_string'),target_property_name='#visible')]
    hud['root_panel']=dict(modifications=[dict(array_name='controls',operation='insert_front',value=factories)])
    put(pack/'ui/hud_screen.json',hud)
    put(pack/'manifest.json',dict(format_version=2,header=dict(name=name,description='FrameForge · HUD',uuid=str(uuid.uuid4()),version=[1,0,0],min_engine_version=[1,20,0]),modules=[dict(type='resources',uuid=str(uuid.uuid4()),version=[1,0,0])]))
    with zipfile.ZipFile(dest/(name+'.mcpack'),'w',zipfile.ZIP_DEFLATED) as z:
        for f in pack.rglob('*'):
            if f.is_file():z.write(f,f.relative_to(pack))
    (dest/'comandos.txt').write_text('\n'.join(commands),encoding='utf-8')

def export(clips,parent,name,kind,limit,cancel,report,quality='pages'):
    name=name.strip()
    if not name or re.search(r'[<>:"/\\|?*\x00-\x1f]',name) or name.endswith('.'):raise ValueError('Nombre de archivo inválido.')
    slug(name.split('.')[0])
    dest=Path(parent)/name
    if dest.exists():raise ValueError('Ya existe una carpeta con este nombre. Elige otro.')
    tmp=Path(tempfile.mkdtemp(dir=parent))
    try:
        if kind=='Bedrock':bedrock(clips,tmp,name,limit,cancel,report,'fit' if quality=='pages' else quality)
        elif kind=='Spritesheet' and quality!='pages':
            c=clips[0]
            spec=grid(c,limit,quality)
            files=c.output
            coords=write_sheet(tmp/(name+'.png'),files,spec,cancel,lambda j:report(100*j/len(files),'Escribiendo PNG'))
            put(tmp/(name+'.json'),dict(fps=c.data['fps'],frame_width=spec[0],frame_height=spec[1],pages=[name+'.png'],frames=coords))
        else:
            c=clips[0]
            files=c.output
            engine.export_frames(files,tmp,kind,c.data['fps'],c.data['columns'],limit,cancel,report)
            if kind in ['WebM','GIF']:
                ext='.'+kind.lower()
                (tmp/('animacion'+ext)).rename(tmp/(name+ext))
            if kind=='PNG':
                for f in tmp.glob('*.png'):f.rename(tmp/(name+'_'+f.name))
            if kind=='Spritesheet':
                for f in tmp.glob('*.png'):f.rename(tmp/(name+'_'+f.stem[6:]+'.png'))
                atlas=json.loads((tmp/'atlas.json').read_text())
                atlas['pages']=[f.name for f in sorted(tmp.glob('*.png'))]
                (tmp/'atlas.json').unlink()
                put(tmp/(name+'.json'),atlas)
            if kind=='Minecraft':
                for suffix in ['.png','.png.mcmeta']:(tmp/('textura'+suffix)).rename(tmp/(slug(name)+suffix))
        engine.check(cancel)
        tmp.rename(dest)
        return dest
    except Exception:
        shutil.rmtree(tmp,ignore_errors=True)
        raise

def import_pack(path,base,cancel,report):
    """Read only FrameForge HUD data. Never extract arbitrary pack paths."""
    from io import BytesIO
    clips=[]
    with zipfile.ZipFile(path) as z:
        def read(name,limit=16000000):
            if z.getinfo(name).file_size>limit:raise ValueError('Archivo demasiado grande en el paquete.')
            return z.read(name)
        hud=json.loads(read('ui/hud_screen.json'))
        entries=[(key,entry) for key,entry in hud.items() if key.startswith('ff_') and isinstance(entry,dict) and entry.get('type')=='image']
        if not entries:raise ValueError('Selecciona un .mcpack de FrameForge 2.x.')
        for index,(key,entry) in enumerate(entries):
            name=slug(key[3:])
            target='textures/ui/'+name
            meta=json.loads(read(target+'.json'))
            if meta['meta'].get('app')!='FrameForge Studio':raise ValueError('Atlas ajeno a FrameForge.')
            frames=meta['frames']
            if not 0<len(frames)<=100000:raise ValueError('Cantidad de cuadros inválida.')
            count=next((j for j,f in enumerate(frames) if j and f['filename']==frames[0]['filename']),len(frames))
            cycles=len(frames)//count
            if cycles>100 or count*cycles!=len(frames):raise ValueError('Ciclos inválidos.')
            frames=frames[:count]
            fps=round(count*1000/sum(f['duration'] for f in frames),3)
            if not 0<fps<=1000:raise ValueError('FPS inválidos.')
            d=fresh(name,fps,'Original')
            binding=entry['bindings'][1]['source_property_name'].split("'")[1]
            d.update(fit=entry.get('keep_ratio',True),legacy=binding.startswith(','),token=binding.lstrip(', '),cycles=cycles,
                offset_x=int(entry['offset'][0]),offset_y=int(entry['offset'][1]),layer=int(entry['layer']),
                scale=int(entry['size'][0].rstrip('%')),edge=0)
            token(d)
            folder=Path(tempfile.mkdtemp(dir=base))
            files=[]
            with Image.open(BytesIO(read(target+'.png',280000000))) as atlas:
                if atlas.width*atlas.height>178956970:raise ValueError('Esta textura supera el límite seguro de reimportación. Abre el proyecto original.')
                w,h=entry['uv_size']
                if not (0<w<=atlas.width and 0<h<=atlas.height and count*w*h<=atlas.width*atlas.height):raise ValueError('Cuadrícula inválida.')
                d['columns']=atlas.width//w
                for j,frame in enumerate(frames):
                    engine.check(cancel)
                    r=frame['frame']
                    x,y=r['x'],r['y']
                    if not (0<=x<=atlas.width-w and 0<=y<=atlas.height-h):raise ValueError('UV fuera del atlas.')
                    file=folder/f'{j:06}.png'
                    atlas.crop((x,y,x+w,y+h)).save(file)
                    files.append(file)
                    report((index+(j+1)/count)*100/len(entries),'Leyendo '+name)
            clips.append(Clip(folder,d,files))
    return clips
