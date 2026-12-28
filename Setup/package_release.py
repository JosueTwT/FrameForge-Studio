import hashlib,json,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
DIST=ROOT/"dist"
DIST.mkdir(exist_ok=True)
VERSION="1.4.0"
name=f"FrameForge-Studio-{VERSION}-Windows.zip"
asset=DIST/name
files=["app.py","engine.py","updater.py","updates.json","FrameForge.ico","LEEME.txt","Instalar.bat","Iniciar.bat",
       "Instalador/install.ps1","Instalador/install-core.ps1"]
for f in files+["Setup/FrameForge.iss",".github/workflows/windows-release.yml"]:
    if f.endswith((".py",".ps1",".txt",".json",".iss",".yml")):
        content=(ROOT/f).read_text(encoding="utf-8-sig")
        if any(c in content for c in ("\u00c3","\u00c2","\ufffd","\u00e2\u20ac")):
            raise ValueError(f"Texto dañado en {f}")
for f in ("updater.py","Setup/FrameForge.iss","Instalador/install.ps1",".github/workflows/windows-release.yml"):
    assert VERSION in (ROOT/f).read_text(encoding="utf-8-sig"),f
with zipfile.ZipFile(asset,"w",zipfile.ZIP_DEFLATED) as z:
    for f in files:
        z.write(ROOT/f,"FrameForge/"+f)
with zipfile.ZipFile(asset) as z:
    assert z.testzip() is None
prefix=f"https://github.com/JosueTwT/FrameForge-Studio/releases/download/v{VERSION}/"
manifest={"version":VERSION,"package_url":prefix+name,"sha256":hashlib.sha256(asset.read_bytes()).hexdigest(),
          "setup_url":prefix+f"FrameForge-Studio-{VERSION}-Setup.exe",
          "notes":"Vista previa interactiva, mejoras de exportación, corrección de SAM 2 y avisos de actualización al iniciar."}
(DIST/"update-manifest.json").write_text(json.dumps(manifest,ensure_ascii=True,indent=2)+"\n",encoding="utf-8")
print(asset)
