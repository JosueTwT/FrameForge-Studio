"""Lightweight update checker for FrameForge release manifests."""
from __future__ import annotations
import json, os, re, subprocess, tempfile, urllib.request, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VERSION = "1.1.0"
CONFIG = ROOT / "updates.json"

def _parts(v: str):
    return tuple(int(x) for x in re.findall(r"\d+", v)[:4])

def check():
    cfg = json.loads(CONFIG.read_text(encoding="utf-8")) if CONFIG.exists() else {}
    url = (cfg.get("manifest_url") or "").strip()
    if not url or "TU_USUARIO" in url or "TU_REPOSITORIO" in url:
        return {"configured": False, "current": VERSION}
    req = urllib.request.Request(url, headers={"User-Agent": "FrameForge-Updater/1.1"})
    with urllib.request.urlopen(req, timeout=15) as r:
        data = json.loads(r.read().decode("utf-8"))
    latest = str(data.get("version", ""))
    if not latest:
        raise ValueError("El manifiesto no contiene el campo 'version'.")
    return {"configured": True, "current": VERSION, "latest": latest,
            "available": _parts(latest) > _parts(VERSION),
            "url": data.get("package_url", ""), "notes": data.get("notes", "Nueva versión disponible.")}

def download_and_launch(info):
    url = info.get("url")
    if not url:
        raise ValueError("La actualización no incluye package_url.")
    tmp = Path(tempfile.mkdtemp(prefix="FrameForge_Update_"))
    archive = tmp / "FrameForge-Update.zip"
    req = urllib.request.Request(url, headers={"User-Agent": "FrameForge-Updater/1.1"})
    with urllib.request.urlopen(req, timeout=60) as r, archive.open("wb") as f:
        while True:
            chunk = r.read(1024 * 1024)
            if not chunk: break
            f.write(chunk)
    with zipfile.ZipFile(archive) as z:
        z.extractall(tmp / "package")
    source = tmp / "package" / "FrameForge"
    if not source.is_dir():
        # Also accept archives that contain the application folder at root.
        source = tmp / "package"
    script = source / "Instalador" / "install.ps1"
    if not script.exists():
        script = source / "install.ps1"
    if not script.exists():
        raise ValueError("El paquete descargado no contiene el instalador de FrameForge.")
    target = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "Programs" / "FrameForge"
    cmd = ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-STA", "-File", str(script),
           "-SourcePath", str(source), "-TargetDir", str(target), "-QuietUpdate"]
    subprocess.Popen(cmd, cwd=str(tmp), creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
