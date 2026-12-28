"""FrameForge release checking and validated package installation."""
from __future__ import annotations
import hashlib, json, os, re, shutil, stat, subprocess, tempfile, urllib.request, zipfile
from pathlib import Path, PurePosixPath
from urllib.parse import urlparse

ROOT=Path(__file__).resolve().parent
VERSION="2.0.0"
MANIFEST="https://raw.githubusercontent.com/JosueTwT/FrameForge-Studio/main/update-manifest.json"
RELEASES="https://github.com/JosueTwT/FrameForge-Studio/releases"
PREFIX=RELEASES+"/download/"
MAX_BYTES=100*1024*1024

def _parts(v):
    if not re.fullmatch(r"\d+\.\d+\.\d+",v): raise ValueError("Versión inválida.")
    return tuple(map(int,v.split(".")))

def check():
    cfg=ROOT/"updates.json"
    if cfg.exists() and json.loads(cfg.read_text(encoding="utf-8-sig")).get("manifest_url")!=MANIFEST:
        raise ValueError("La configuración del canal oficial no coincide.")
    req=urllib.request.Request(MANIFEST,headers={"User-Agent":"FrameForge/"+VERSION,"Cache-Control":"no-cache"})
    with urllib.request.urlopen(req,timeout=8) as r:
        data=json.loads(r.read(65536))
    latest=str(data.get("version",""))
    available=_parts(latest)>_parts(VERSION)
    url=data.get("package_url","")
    digest=data.get("sha256","")
    if available and (not url.startswith(PREFIX+"v"+latest+"/") or not url.endswith(".zip") or not re.fullmatch(r"[0-9a-fA-F]{64}",digest)):
        raise ValueError("El manifiesto de la actualización no es válido.")
    return {"configured":True,"current":VERSION,"latest":latest,"available":available,"url":url,"sha256":digest,"notes":str(data.get("notes","Nueva versión disponible."))}

def extract_validated(archive,destination):
    with zipfile.ZipFile(archive) as z:
        total=0
        for info in z.infolist():
            p=PurePosixPath(info.filename)
            if not p.parts or p.is_absolute() or ".." in p.parts or any(":" in a or "\\" in a for a in p.parts):
                raise ValueError("Ruta no válida en el paquete.")
            if p.parts[0]!="FrameForge" or stat.S_ISLNK(info.external_attr>>16):
                raise ValueError("Contenido no permitido en el paquete.")
            total+=info.file_size
            if total>MAX_BYTES: raise ValueError("Paquete demasiado grande.")
        z.extractall(destination)
    source=destination/"FrameForge"
    for required in ("app.py","engine.py","updater.py","Instalador/install.ps1","Instalador/install-core.ps1"):
        if not (source/required).is_file(): raise ValueError("Falta un archivo del programa.")
    return source

def prepare(info):
    url=info["url"]
    if not url.startswith(PREFIX+"v"+info["latest"]+"/") or not re.fullmatch(r"[0-9a-fA-F]{64}",info.get("sha256","")):
        raise ValueError("La actualización no es del canal oficial.")
    tmp=Path(tempfile.mkdtemp(prefix="FrameForge_Update_"))
    try:
        archive=tmp/"update.zip"; digest=hashlib.sha256(); count=0
        with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"FrameForge/"+VERSION}),timeout=60) as r, archive.open("wb") as f:
            while chunk:=r.read(1024*1024):
                count+=len(chunk)
                if count>MAX_BYTES: raise ValueError("Paquete demasiado grande.")
                digest.update(chunk);f.write(chunk)
        if digest.hexdigest()!=info["sha256"].lower(): raise ValueError("El SHA-256 del paquete no coincide.")
        return extract_validated(archive,tmp/"package")
    except Exception:
        shutil.rmtree(tmp,ignore_errors=True);raise

def launch(source,change=False):
    script=source/"Instalador"/"install.ps1"
    args=["powershell.exe","-NoProfile","-ExecutionPolicy","Bypass","-STA","-File",str(script),"-TargetDir",str(ROOT),"-WaitForPid",str(os.getpid())]
    args+=["-ChangeMode"] if change else ["-QuietUpdate"]
    subprocess.Popen(args,cwd=str(source),creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))

PREFS=Path(os.environ.get("LOCALAPPDATA") or tempfile.gettempdir())/"FrameForge"/"updates-user.json"

def should_notify(info, automatic=True):
    if not info["available"]: return False
    if not automatic: return True
    try:
        prefs=json.loads(PREFS.read_text(encoding="utf-8"))
        return not isinstance(prefs,dict) or prefs.get("skip")!=info["latest"]
    except (ValueError,OSError):
        return True

def save_skip(version):
    if version: _parts(version)
    PREFS.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=PREFS.parent,mode="w",encoding="utf-8",delete=False) as f:
        json.dump({"skip":version},f)
    Path(f.name).replace(PREFS)
