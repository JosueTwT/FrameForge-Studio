"""Video processing and export; independent of the desktop interface."""
from __future__ import annotations
import json, math, re, shutil, subprocess, time, urllib.request
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter, ImageDraw, ImageChops

ROOT = Path(__file__).resolve().parent
LABELS = {"tiny":"Tiny (rápido)", "small":"Small", "base+":"Base+", "large":"Large"}
def model_id(label):
    key=str(label).strip().lower().partition(" ")[0]
    if key not in LABELS:
        raise ValueError("Elige un modelo SAM 2 válido en Objeto.")
    return key

MODELS = {
    "tiny": ("sam2.1_hiera_tiny.pt", "configs/sam2.1/sam2.1_hiera_t.yaml"),
    "small": ("sam2.1_hiera_small.pt", "configs/sam2.1/sam2.1_hiera_s.yaml"),
    "base+": ("sam2.1_hiera_base_plus.pt", "configs/sam2.1/sam2.1_hiera_b+.yaml"),
    "large": ("sam2.1_hiera_large.pt", "configs/sam2.1/sam2.1_hiera_l.yaml"),
}
class Cancelled(Exception): pass

def check(cancel):
    if cancel.is_set(): raise Cancelled("Operación cancelada.")

def ffmpeg():
    local = ROOT / "ffmpeg.exe"
    if local.exists(): return str(local)
    p = shutil.which("ffmpeg")
    if p: return p
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()

def run_ff(args, cancel, report=lambda *_: None):
    import tempfile
    with tempfile.TemporaryFile() as log:
        p = subprocess.Popen([ffmpeg(), "-hide_banner", "-nostdin", "-y", *map(str,args)],
                             stdout=subprocess.DEVNULL, stderr=log,
                             creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        try:
            while p.poll() is None:
                check(cancel)
                time.sleep(.15)
        finally:
            if p.poll() is None:
                p.terminate()
                try: p.wait(timeout=3)
                except subprocess.TimeoutExpired: p.kill(); p.wait()
        if p.returncode:
            log.seek(0)
            raise RuntimeError(log.read().decode(errors="replace")[-3000:])

def probe(path):
    p = subprocess.run([ffmpeg(), "-hide_banner", "-i", str(path)], capture_output=True,
                       creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    info = p.stderr.decode(errors="replace")
    stream = next((s for s in info.splitlines() if "Video:" in s), "")
    fps = re.search(r"(\d+(?:\.\d+)?) fps",stream)
    if not stream: raise ValueError("No se encontró una pista de video.")
    return float(fps.group(1)) if fps else 30.

def extract(path, folder, fps, max_width, cancel, report):
    folder.mkdir(parents=True, exist_ok=True)
    filters = [f"fps={fps:.8f}"]
    if max_width: filters.append(f"scale=w='min(iw,{max_width})':h=-1")
    report(0, "Extrayendo fotogramas con FFmpeg…")
    run_ff(["-i",path,"-map","0:v:0","-vf",",".join(filters),"-start_number","0", folder/"%06d.png"],cancel)
    frames = sorted(folder.glob("*.png"))
    if not frames: raise ValueError("El video no produjo fotogramas.")
    return frames

def checkpoint(model, cancel, report):
    filename, config = MODELS[model_id(model)]
    destination = ROOT / "models" / filename
    destination.parent.mkdir(exist_ok=True)
    if not destination.exists():
        partial = destination.with_suffix(".part")
        url = "https://dl.fbaipublicfiles.com/segment_anything_2/092824/" + filename
        try:
            with urllib.request.urlopen(url, timeout=60) as response, partial.open("wb") as f:
                size = int(response.headers.get("Content-Length",0))
                done = 0
                while True:
                    check(cancel)
                    chunk = response.read(1024*1024)
                    if not chunk: break
                    f.write(chunk); done += len(chunk)
                    report(100*done/size if size else 0, f"Descargando modelo: {done//1048576} MB")
                if size and done != size: raise IOError("Descarga incompleta.")
            partial.replace(destination)
        finally:
            partial.unlink(missing_ok=True)
    return destination, config

def shape_mask(size,points):
    area=Image.new('L',size)
    pen=ImageDraw.Draw(area)
    for p in points:
        if len(p)>4:
            pen.polygon([tuple(pair) for pair in p[4]],fill=255 if p[3] else 0)
        else:
            x,y=p[1:3]
            r=max(2,round(min(size)*.008))
            pen.ellipse((x-r,y-r,x+r,y+r),fill=255 if p[3] else 0)
    return area

def seed(predictor,state,idx,obj,points,size):
    if any(len(p)>4 and p[3] for p in points):
        mask=shape_mask(size,points)
        if not mask.getbbox():raise ValueError('El lazo está vacío. Dibuja una zona para incluir.')
        predictor.add_new_mask(inference_state=state,frame_idx=idx,obj_id=obj,mask=np.asarray(mask)>0)
        return
    samples=[]
    for p in points:
        if len(p)==4:samples.append(p)
        else:
            # A negative contour paired with positive point prompts.
            region=shape_mask(size,[[obj,0,0,1,p[4]]])
            yy,xx=np.nonzero(np.asarray(region))
            for j in np.linspace(0,len(xx)-1,min(24,len(xx)),dtype=int):
                samples.append([obj,int(xx[j]),int(yy[j]),0])
    predictor.add_new_points_or_box(inference_state=state,frame_idx=idx,obj_id=obj,
        points=np.array([[p[1],p[2]] for p in samples],np.float32),
        labels=np.array([p[3] for p in samples],np.int32))

def manual_masks(frames,marks,maskdir,cancel,report):
    if not marks:raise ValueError('Dibuja el contorno en un cuadro.')
    maskdir.mkdir(parents=True,exist_ok=True)
    with Image.open(frames[0]) as im:size=im.size
    area=None
    for i in range(len(frames)):
        check(cancel)
        if i in marks or area is None:area=shape_mask(size,marks[i if i in marks else min(marks)])
        area.save(maskdir/f'{i:06d}.png',compress_level=1)
        report(100*(i+1)/len(frames),'Aplicando contorno')

_predictor_cache={}
def sam_masks(frames, prompts, maskdir, model, device, cancel, report):
    try:
        import torch
        from sam2.build_sam import build_sam2_video_predictor
    except ImportError as exc:
        raise RuntimeError("SAM 2 no está instalado. En Motores y descargas, pulsa Cambiar instalación y selecciona CPU o NVIDIA. También puedes usar Color.") from exc
    import contextlib, tempfile
    if not prompts or not any(p[3] for group in prompts.values() for p in group):
        raise ValueError("Marca al menos un punto verde dentro del objeto.")
    if device.lower().startswith("auto"): device = "cuda" if torch.cuda.is_available() else "cpu"
    if device == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA no está disponible. Usa CPU o instala PyTorch con CUDA.")
    if model=='edge':
        ckpt,cfg=ROOT/'models'/'edgetam.pt','configs/edgetam.yaml'
    else:ckpt, cfg = checkpoint(model,cancel,report)
    maskdir.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="sam2_jpg_") as tmp:
        for i,f in enumerate(frames):
            check(cancel)
            with Image.open(f) as im: im.convert("RGB").save(Path(tmp)/f"{i:06d}.jpg", quality=98,subsampling=0)
            if i%20==0: report(0,f"Preparando imágenes SAM 2: {i+1}/{len(frames)}")
        report(0, f"Preparando {model} en {device}…")
        # SAM 2 may otherwise enter BF16 mixed precision on supported GPUs.
        # Some attention/memory paths combine BF16 activations with FP32 weights,
        # which raises: "mat1 and mat2 must have the same dtype". FrameForge
        # prioritizes compatibility and uses FP32 for SAM 2 on every device.
        torch.set_default_dtype(torch.float32)
        autocast = torch.autocast(device_type=device, enabled=False)
        with torch.inference_mode(), autocast:
            key=(cfg,device,str(ckpt))
            if key not in _predictor_cache:
                _predictor_cache.clear()
                _predictor_cache[key]=build_sam2_video_predictor(cfg,str(ckpt),device=device,apply_postprocessing=False)
            predictor=_predictor_cache[key]
            if hasattr(predictor, "model"):
                predictor.model.to(dtype=torch.float32)
            state = predictor.init_state(video_path=tmp,offload_video_to_cpu=True,offload_state_to_cpu=True)
            # Each object ID has independent positive/negative prompts, possibly on many frames.
            for idx, group in sorted(prompts.items()):
                check(cancel)
                for obj in sorted({p[0] for p in group}):
                    points = [p for p in group if p[0]==obj]
                    with Image.open(frames[idx]) as source:
                        seed(predictor,state,idx,obj,points,source.size)
            first = min(prompts)
            seen = set()
            for reverse in ([False,True] if first>0 else [False]):
                for idx, ids, logits in predictor.propagate_in_video(state,start_frame_idx=first,reverse=reverse):
                    check(cancel)
                    if idx in seen: continue
                    # Union across objects; preserve separate selected fragments.
                    mask = (logits > 0).any(dim=0).squeeze().detach().cpu().numpy()
                    Image.fromarray(mask.astype(np.uint8)*255).save(maskdir/f"{idx:06d}.png")
                    seen.add(idx)
                    report(100*len(seen)/len(frames),f"{model} · {device} · {len(seen)}/{len(frames)}")
            if len(seen)!=len(frames): raise RuntimeError("SAM 2 no produjo todas las máscaras.")

def color_alpha(rgb, color, threshold, softness):
    # Euclidean RGB distance (0–441), normalized to 0–255.
    dist = np.sqrt(np.mean((rgb.astype(np.float32)-np.array(color,np.float32))**2,axis=2))
    if softness==0: return (dist>threshold).astype(np.uint8)*255
    return np.uint8(np.clip((dist-threshold)/softness,0,1)*255)

def palette_alpha(rgb,settings,base=None):
    rules=settings.get('palette',[])
    if not rules and base is None:rules=[['Quitar',settings['color']]]
    if not rules:return base
    # Work in small horizontal strips even on 4K frames.
    alpha=np.array(base,copy=True) if base is not None else np.full(rgb.shape[:2],
        255 if any(mode=='Quitar' for mode,_ in rules) else 0,dtype=np.uint8)
    for start in range(0,len(alpha),128):
        target=alpha[start:start+128]
        part=rgb[start:start+128]
        for action,color in rules:
            outside=color_alpha(part,color,settings['threshold'],settings['softness'])
            if action=='Conservar':np.maximum(target,255-outside,out=target)
            else:np.minimum(target,outside,out=target)
    return Image.fromarray(alpha)

def render(frames, masks, out, settings, cancel, report):
    out.mkdir(parents=True,exist_ok=True)
    for i,f in enumerate(frames):
        check(cancel)
        with Image.open(f) as source:
            original=source.convert('RGBA').getchannel('A') if 'A' in source.getbands() or 'transparency' in source.info else None
            im=source.convert("RGB")
        rgb = np.array(im)
        mode = settings["mode"]
        if mode=="Color":
            alpha = palette_alpha(rgb,settings)
        else:
            alpha = Image.open(masks/f"{i:06d}.png").convert("L")
        grow = settings["grow"]
        if grow>0: alpha=alpha.filter(ImageFilter.MaxFilter(2*grow+1))
        elif grow<0: alpha=alpha.filter(ImageFilter.MinFilter(1-2*grow))
        if settings["feather"]: alpha=alpha.filter(ImageFilter.GaussianBlur(settings["feather"]))
        if mode in ("Auto","SAM 2","Ligero","EdgeTAM","XMem") and settings["particles"] != "No":
            extras = color_alpha(rgb,settings["color"],settings["threshold"],settings["softness"])
            if settings["particles"]=="Cerca":
                r=settings["radius"]
                near=np.asarray(alpha.filter(ImageFilter.MaxFilter(2*r+1)))>0 if r else np.asarray(alpha)>0
                extras=np.where(near,extras,0)
            alpha=Image.fromarray(np.maximum(np.asarray(alpha),extras).astype(np.uint8))
        if mode!='Color':alpha=palette_alpha(rgb,settings,alpha)
        if original is not None:alpha=ImageChops.multiply(alpha,original)
        im.putalpha(alpha)
        im.save(out/f"{i:06d}.png",compress_level=2)
        report((i+1)*100/len(frames),f"Componiendo: {i+1}/{len(frames)}")

def export_frames(frames, dest, kind, fps, columns, limit, cancel, report):
    if not frames: raise ValueError("No hay resultados para exportar.")
    dest.mkdir(parents=True,exist_ok=True)
    if kind=="PNG":
        for i,f in enumerate(frames):
            check(cancel); shutil.copy2(f,dest/f"{i:06d}.png")
            report(100*(i+1)/len(frames),f"PNG {i+1}/{len(frames)}")
    elif kind in ("GIF","WebM"):
        pattern=frames[0].parent/"%06d.png"
        args=["-framerate",str(fps),"-start_number","0","-i",pattern]
        if kind=="GIF":
            args += ["-filter_complex","[0:v]split[a][b];[a]palettegen=reserve_transparent=1[p];[b][p]paletteuse=alpha_threshold=128", "-loop","0",dest/"animacion.gif"]
        else:
            args += ["-vf","format=rgba,pad=ceil(iw/2)*2:ceil(ih/2)*2:color=black@0","-c:v","libvpx-vp9","-pix_fmt","yuva420p","-auto-alt-ref","0","-crf","18","-b:v","0",dest/"animacion.webm"]
        report(0,"Codificando "+kind+"…"); run_ff(args,cancel)
    elif kind in ("Spritesheet","Minecraft"):
        with Image.open(frames[0]) as a: w,h=a.size
        if kind=="Minecraft":
            w=h=max(w,h)
            if h*len(frames)>limit or w>limit:
                raise ValueError("La textura vertical supera el límite. Reduce FPS/resolución o usa spritesheets paginadas.")
            sheet=Image.new("RGBA",(w,h*len(frames)))
            timeline=[]
            # Minecraft ticks are 20/s; distribute rounding at <=20 fps.
            for i,f in enumerate(frames):
                check(cancel)
                with Image.open(f) as a: sheet.paste(a,((w-a.width)//2,i*h+(h-a.height)//2))
                duration=max(1,round((i+1)*20/fps)-round(i*20/fps))
                timeline.append({"index":i,"time":duration})
            sheet.save(dest/"textura.png")
            (dest/"textura.png.mcmeta").write_text(json.dumps({"animation":{"interpolate":False,"frames":timeline}},indent=2))
        else:
            cols=min(columns,limit//w,len(frames)); rows=limit//h
            if cols<1 or rows<1: raise ValueError("Los fotogramas superan el tamaño máximo de atlas.")
            per=cols*rows; data=[]
            for page, start in enumerate(range(0,len(frames),per)):
                batch=frames[start:start+per]; usedcols=min(cols,len(batch))
                from studio import write_sheet
                coords=write_sheet(dest/f"atlas_{page:03d}.png",batch,(w,h,usedcols,math.ceil(len(batch)/cols)),cancel,
                    lambda j:report(100*(start+j)/len(frames),"Creando atlas…"))
                data.extend(dict(r,page=page,frame=start+r['frame']) for r in coords)
            (dest/"atlas.json").write_text(json.dumps({"fps":fps,"frame_width":w,"frame_height":h,"frames":data},indent=2))
    (dest/"animacion.json").write_text(json.dumps({"fps":fps,"frames":len(frames),"format":kind},indent=2))
    report(100,"Exportación completa.")

def preview_frame(frame,marks,settings,model,device,cancel,report):
    """Single-frame inference with the same mask and composition pipeline as export."""
    import tempfile
    with tempfile.TemporaryDirectory(prefix='ff-preview-') as folder:
        work=Path(folder)
        if settings["mode"]=="Lazo fijo":
            manual_masks([frame],{0:marks},work/"masks",cancel,report)
        if settings['mode'] in ('SAM 2','Ligero','EdgeTAM','XMem'):
            import motors
            motors.run([frame],{0:marks},work/'masks',dict(settings,model=model,device=device),cancel,report)
        check(cancel)
        render([frame],work/"masks",work/"out",settings,cancel,report)
        with Image.open(work/"out"/"000000.png") as im:
            return im.convert("RGBA")
