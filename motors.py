"""Optional video engines. Importing this module does not load PyTorch."""
import sys,os,time,shutil,subprocess,tempfile,json,threading,zipfile,urllib.request,importlib.util
from pathlib import Path
import numpy as np
from PIL import Image
import engine
ROOT=Path(__file__).resolve().parent
STORE=ROOT/'models'
NAMES={**{'sam-'+k:'SAM 2.1 · '+label for k,label in engine.LABELS.items()},'edge':'EdgeTAM · experimental','xmem':'XMem · experimental'}
MODES={'Auto':'Automático','Ligero':'Rápido · Color y movimiento','SAM 2':'SAM 2.1','EdgeTAM':'EdgeTAM · Beta','XMem':'XMem · Beta','Color':'Color · Paleta','Lazo fijo':'Lazo fijo','Original':'Original · Sin recorte'}
TRACK={'Auto','Ligero','SAM 2','EdgeTAM','XMem'}
def available_mb():
    try:
        if os.name=='nt':
            import ctypes
            buf=ctypes.create_string_buffer(64)
            ctypes.c_ulong.from_buffer(buf).value=64
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(buf):
                return ctypes.c_ulonglong.from_buffer(buf,16).value//1048576
        else:
            return int(next(s for s in Path('/proc/meminfo').read_text().splitlines() if s.startswith('MemAvailable')).split()[1])//1024
    except Exception:pass
    return None

def weight(key):
    if key not in NAMES:raise ValueError('Modelo desconocido')
    if key.startswith('sam-'):return STORE/engine.MODELS[key[4:]][0]
    return STORE/('edgetam.pt' if key=='edge' else 'XMem.pth')

def ready(key):
    if not weight(key).is_file() or not importlib.util.find_spec('torch'):return False
    if key.startswith('sam-'):return bool(importlib.util.find_spec('sam2'))
    return (STORE/key/('sam2/build_sam.py' if key=='edge' else 'inference/inference_core.py')).is_file()

def choose(d,profile='Color',count=1):
    if d['mode']!='Auto':return d['mode']
    free=available_mb()
    if profile=='GPU' and d['device']!='cpu' and (not free or free>count*14+1800):
        if ready('sam-'+d['model']):return 'SAM 2'
        if ready('edge'):return 'EdgeTAM'
    return 'Ligero'

def warnings_for(d,count):
    free=available_mb()
    if not free:return ''
    if d['mode'] in ('EdgeTAM','SAM 2','XMem'):
        estimate=(3300 if d['mode']=='SAM 2' and d['model'] in ('base+','large') else 1550)
        estimate+=count*(13 if d['mode']!='XMem' else 1)
        if estimate>free*.75:return f'Hay {free/1024:.1f} GB de RAM disponible. Este seguimiento puede agotar la memoria. Prueba Rápido o importa menos FPS. ¿Continuar?'
    return ''

def get(url,path,cancel,report):
    path.parent.mkdir(exist_ok=True,parents=True)
    with tempfile.NamedTemporaryFile(delete=False,dir=path.parent) as f:temp=Path(f.name)
    try:
        with urllib.request.urlopen(url,timeout=60) as source,temp.open('wb') as out:
            size=int(source.headers.get('Content-Length',0))
            while chunk:=source.read(1024**2):
                engine.check(cancel)
                out.write(chunk)
                report(100*out.tell()/size if size else 0,f'{path.name} · {out.tell()//1048576} MB')
            if out.tell()==0 or (size and out.tell()!=size):raise IOError('Descarga incompleta')
        temp.replace(path)
    finally:temp.unlink(missing_ok=True)

def install(key,cancel,report):
    if key not in NAMES:raise ValueError('Modelo desconocido.')
    if not importlib.util.find_spec('torch') or not importlib.util.find_spec('sam2'):
        raise RuntimeError('En Motores pulsa Cambiar instalación y elige CPU o NVIDIA para preparar PyTorch. Después selecciona el modelo.')
    if key.startswith('sam-'):
        engine.checkpoint(key[4:],cancel,report)
        return
    from importlib import metadata
    deps=['timm','einops','iopath','omegaconf'] if key=='edge' else ['einops','gitpython','gdown','hickle','progressbar2']
    missing=[]
    for dep in deps:
        try:metadata.version(dep)
        except metadata.PackageNotFoundError:missing.append(dep)
    if missing:
        report(0,'Preparando componentes de '+NAMES[key])
        exe=Path(sys.executable)
        if exe.name.lower()=='pythonw.exe':exe=exe.with_name('python.exe')
        subprocess.run([str(exe),'-m','pip','install','--disable-pip-version-check',*missing],check=True,
            stdout=sys.stdout,stderr=sys.stderr,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    repo,url=(('facebookresearch/EdgeTAM','https://huggingface.co/facebook/EdgeTAM/resolve/main/edgetam.pt') if key=='edge' else
              ('hkchengrex/XMem','https://github.com/hkchengrex/XMem/releases/download/v1.0/XMem.pth'))
    STORE.mkdir(exist_ok=True)
    if not (STORE/key).is_dir():
        with tempfile.TemporaryDirectory(dir=STORE) as tmp:
            folder=Path(tmp)
            get('https://github.com/'+repo+'/archive/refs/heads/main.zip',folder/'source.zip',cancel,report)
            with zipfile.ZipFile(folder/'source.zip') as z:
                for item in z.infolist():
                    engine.check(cancel)
                    parts=item.filename.split('/')[1:]
                    if not parts or item.is_dir() or parts[0] not in ('sam2','model','inference','util','dataset','LICENSE','LICENSE.txt'):continue
                    if any('\\' in s or ':' in s or s in ('.','..','') for s in parts):raise ValueError('Ruta inválida')
                    target=(folder/'code').joinpath(*parts)
                    target.parent.mkdir(exist_ok=True,parents=True)
                    with z.open(item) as src,target.open('wb') as out:shutil.copyfileobj(src,out)
            (folder/'code').rename(STORE/key)
    if not weight(key).is_file():get(url,weight(key),cancel,report)
    if not ready(key):raise RuntimeError('Instalación incompleta. Revisa el registro.')

def samples(points,count=10):
    out=[]
    for p in points:
        if len(p)>5 and p[5]=='stroke':
            path=p[4]
            lengths=np.r_[0,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]
            for t in np.linspace(0,lengths[-1],min(count,len(path))):
                x,y=path[np.searchsorted(lengths,t)]
                if [p[0],x,y,p[3]] not in out:out.append([p[0],x,y,p[3]])
        else:out.append(p)
    return out

def swatches(frame,points,tolerance):
    with Image.open(frame) as image:
        rgb=image.convert('RGB')
        colors=[]
        for x,y in points[::max(1,len(points)//60)]:
            pixel=list(rgb.getpixel((x,y)))
            if all(max(abs(a-b) for a,b in zip(pixel,c))>max(6,tolerance//2) for c in colors):colors.append(pixel)
            if len(colors)>=10:break
        return colors

def cl_device(cv):
    if hasattr(cv.ocl,'Device_getDefault'):return cv.ocl.Device_getDefault()
    return cv.ocl_Device.getDefault()

def opencl(device):
    if device=='cpu':return None
    try:
        import cv2
        cv2.ocl.setUseOpenCL(True)
        if cv2.ocl.useOpenCL() and cl_device(cv2).type() & 4:
            test=cv2.UMat(np.zeros((128,128,3),dtype=np.uint8))
            if cv2.inRange(test,(0,0,0),(1,1,1)).get().all():return cv2
    except Exception:pass
    if device=='opencl':raise RuntimeError('No se encontró una GPU OpenCL activa. Selecciona Automático o CPU.')
    return None

def region(rgb,marks,prev,colors,tol,cv,exclusions=None):
    from scipy import ndimage
    h,w=rgb.shape[:2]
    pos=[(p[1],p[2]) for p in marks if p[3]]
    neg=[(p[1],p[2]) for p in marks if not p[3]]
    if pos:colors=[rgb[y,x].astype(int) for x,y in pos]
    if not colors:raise ValueError('Añade una marca positiva dentro del objeto.')
    def match(colors):
        if cv:
            source=cv.UMat(rgb)
            result=None
            for v in colors:
                m=cv.inRange(source,tuple((v-tol).tolist()),tuple((v+tol).tolist()))
                result=m if result is None else cv.bitwise_or(result,m)
            return result.get()>0
        result=np.zeros((h,w),bool)
        for v in colors:
            m=np.ones((h,w),bool)
            for i in range(3):
                a=rgb[:,:,i]
                m&=(a>=v[i]-tol)&(a<=v[i]+tol)
            result|=m
        return result
    unique={}
    for color in colors:unique[tuple(color//max(1,tol//2))]=color
    colors=list(unique.values())[:24]
    eligible=match(colors)
    if exclusions is None:exclusions=[]
    if pos:exclusions.clear()
    exclusions.extend(rgb[y,x].astype(int) for x,y in neg)
    if exclusions:eligible &= ~match(exclusions[-24:])
    labels,n=ndimage.label(eligible)
    if pos:
        ids={labels[y,x] for x,y in pos}-{0}
    else:
        overlap=np.bincount(labels[prev],minlength=n+1)
        ids=set(np.flatnonzero(overlap>=max(1,prev.sum()*.01)))-{0}
        if not ids and prev.any() and n:
            # Reacquire a nearby region when motion exceeds the last silhouette.
            sy,sx=ndimage.center_of_mass(prev)
            sizes=np.bincount(labels.ravel())
            candidates=np.flatnonzero((sizes>prev.sum()*.25)&(sizes<prev.sum()*4))
            candidates=candidates[candidates>0]
            if candidates.size:
                centers=np.array(ndimage.center_of_mass(eligible,labels,candidates))
                dist=np.linalg.norm(centers-[sy,sx],axis=1)
                if dist.min()<max(h,w)*.28:ids.add(candidates[dist.argmin()])
    return np.isin(labels,list(ids)) if ids else np.zeros((h,w),bool),colors

def directions(frames,marks):
    first=min(i for i,pts in marks.items() if any(p[3] for p in pts))
    yield range(first,len(frames))
    if first:yield range(first,-1,-1)

def light(frames,marks,folder,d,cancel,report):
    cv=opencl(d['device'])
    backend='OpenCL · '+cl_device(cv).name() if cv else 'CPU'
    seen=set()
    start=time.monotonic()
    for order in directions(frames,marks):
        prev=None
        colors=[]
        exclusions=[]
        for idx in order:
            engine.check(cancel)
            with Image.open(frames[idx]) as im:
                size=im.size
                im=im.convert('RGB')
                cap=d['analysis'] or max(size)
                im.thumbnail((cap,cap),Image.Resampling.BILINEAR)
                rgb=np.asarray(im)
            pts=[[p[0],min(im.width-1,int(p[1]*im.width/size[0])),min(im.height-1,int(p[2]*im.height/size[1])),p[3]] for p in samples(marks.get(idx,[]))]
            for p in marks.get(idx,[]):
                if len(p)==5:
                    pts.extend([[p[0],int(x*im.width/size[0]),int(y*im.height/size[1]),p[3]] for x,y in p[4][::max(1,len(p[4])//8)]])
            mask,colors=region(rgb,pts,prev,colors,int(d['threshold']),cv,exclusions)
            if mask.any():prev=mask
            elif prev is None:raise ValueError('Selección vacía. Ajusta el umbral o las marcas negativas.')
            if idx in seen:continue
            seen.add(idx)
            result=Image.fromarray(mask.astype('uint8')*255)
            if result.size!=size:result=result.resize(size,Image.Resampling.BILINEAR)
            result.save(folder/f'{idx:06}.png',compress_level=1)
            report(100*len(seen)/len(frames),f'Rápido · {backend} · {len(seen)}/{len(frames)} · {len(seen)/max(.01,time.monotonic()-start):.1f} cuadros/s')

def xmem(frames,marks,folder,d,cancel,report):
    import torch
    from model.network import XMem
    from inference.inference_core import InferenceCore
    from torchvision.transforms.functional import to_tensor,normalize
    device=d['device']
    if device=='auto':device='cuda' if torch.cuda.is_available() else 'cpu'
    config=dict(top_k=30,mem_every=5,deep_update_every=-1,enable_long_term=True,
                enable_long_term_count_usage=True,num_prototypes=64,min_mid_term_frames=3,
                max_mid_term_frames=8,max_long_term_elements=5000,hidden_dim=64,key_dim=64,value_dim=512)
    net=XMem(config,str(weight('xmem')),map_location=device).to(device).eval()
    seen=set()
    with torch.inference_mode():
        for order in directions(frames,marks):
            tracker=InferenceCore(net,config=config)
            tracker.set_all_labels([1])
            for i in order:
                with Image.open(frames[i]) as image:
                    image=image.convert('RGB')
                    size=image.size
                    image.thumbnail((640,640))
                inp=normalize(to_tensor(image),[.485,.456,.406],[.229,.224,.225]).to(device)
                mask=None
                if i in marks and any(p[3] for p in marks[i]):
                    if any(len(p)==5 and p[3] for p in marks[i]):
                        m=engine.shape_mask(size,samples(marks[i])).resize(image.size,Image.Resampling.NEAREST)
                    else:
                        pts=[[p[0],int(p[1]*image.width/size[0]),int(p[2]*image.height/size[1]),p[3]] for p in samples(marks[i])]
                        m=Image.fromarray(region(np.asarray(image),pts,None,[],d['threshold'],None)[0].astype('uint8')*255)
                    mask=to_tensor(m).to(device)
                scores=tracker.step(inp,mask,[1] if mask is not None else None)
                if i in seen:continue
                seen.add(i)
                result=Image.fromarray((scores[1].detach().cpu().numpy()*255).clip(0,255).astype('uint8'))
                result.resize(size,Image.Resampling.BILINEAR).save(folder/f'{i:06}.png')
                report(100*len(seen)/len(frames),f'XMem · {device} · {len(seen)}/{len(frames)}')

def run(frames,marks,folder,d,cancel,report,reuse=False):
    if d["mode"]!="SAM 2":folder.mkdir(exist_ok=True,parents=True)
    if reuse:return
    if not any(p[3] for points in marks.values() for p in points):raise ValueError('Marca el objeto con clic izquierdo.')
    mode=d['mode']
    if not d.get('track',True) and len(frames)>1:
        keys=sorted(i for i,group in marks.items() if group)
        if any(not any(p[3] for p in marks[i]) for i in keys):raise ValueError('Incluye una marca positiva en cada cuadro guía.')
        folder.mkdir(exist_ok=True,parents=True)
        with tempfile.TemporaryDirectory() as tmp:
            for j,k in enumerate(keys):
                target=Path(tmp)/str(k)
                run([frames[k]],{0:marks[k]},target,dict(d,track=True),cancel,report)
                for i in range(k if j else 0,keys[j+1] if j+1<len(keys) else len(frames)):
                    engine.check(cancel)
                    shutil.copyfile(target/'000000.png',folder/f'{i:06}.png')
                report(100*(j+1)/len(keys),'Cuadro guía '+str(k+1))
        return
    if mode=='Ligero':
        try:return light(frames,marks,folder,d,cancel,report)
        except Exception as exc:
            if d['device']!='auto' or type(exc).__module__!='cv2':raise
            report(0,'OpenCL no disponible. Reintentando en CPU…')
            return light(frames,marks,folder,dict(d,device='cpu'),cancel,report)
    prepared={i:samples(ps) for i,ps in marks.items()}
    if mode=='SAM 2':
        return engine.sam_masks(frames,prepared,folder,d['model'],d['device'],cancel,report)
    if mode not in ('XMem','EdgeTAM'):raise ValueError('Motor inválido')
    key='edge' if mode=='EdgeTAM' else 'xmem'
    if not ready(key):install(key,cancel,report)
    with tempfile.TemporaryDirectory() as temp:
        spec=Path(temp)/'input.json'
        spec.write_text(json.dumps([list(map(str,frames)),marks,str(folder),d]),'utf8')
        log=Path(temp)/'worker.log'
        with log.open('wb') as out:
            p=subprocess.Popen([sys.executable,'-u',str(Path(__file__).resolve()),str(spec)],stdout=out,stderr=out,
                creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),env=dict(os.environ,PYTHONIOENCODING='utf-8'))
            with log.open('rb') as reader:
                while p.poll() is None:
                    if cancel.wait(.2):
                        p.terminate()
                        p.wait()
                        engine.check(cancel)
                    for line in reader:
                        if line.startswith(b'FFPROG '):
                            try:report(*json.loads(line[7:]))
                            except ValueError:pass
        if p.returncode:
            detail=log.read_text('utf8',errors='replace')[-1900:]
            raise RuntimeError(mode+' no pudo ejecutar el seguimiento. Usa Rápido.\n'+detail)

if __name__=='__main__':
    frames,marks,folder,d=json.loads(Path(sys.argv[1]).read_text('utf8'))
    marks={int(k):v for k,v in marks.items()}
    folder=Path(folder)
    def report(n,msg):print('FFPROG '+json.dumps([n,msg]),flush=True)
    if d['mode']=='EdgeTAM':
        sys.path.insert(0,str(STORE/'edge'))
        engine.sam_masks(frames,{i:samples(ps) for i,ps in marks.items()},folder,'edge',d['device'],threading.Event(),report)
    else:
        sys.path.insert(0,str(STORE/'xmem'))
        xmem(frames,marks,folder,d,threading.Event(),report)
