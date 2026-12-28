import hashlib,json,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
DIST=ROOT/"dist"
DIST.mkdir(exist_ok=True)
VERSION="1.3.0"
name=f"FrameForge-Studio-{VERSION}-Windows.zip"
asset=DIST/name
files=["app.py","engine.py","updater.py","updates.json","FrameForge.ico","LEEME.txt","Instalar.bat","Iniciar.bat",
       "Instalador/install.ps1","Instalador/install-core.ps1"]
with zipfile.ZipFile(asset,"w",zipfile.ZIP_DEFLATED) as z:
    for f in files:
        z.write(ROOT/f,"FrameForge/"+f)
with zipfile.ZipFile(asset) as z:
    assert z.testzip() is None
prefix=f"https://github.com/JosueTwT/FrameForge-Studio/releases/download/v{VERSION}/"
manifest={"version":VERSION,"package_url":prefix+name,"sha256":hashlib.sha256(asset.read_bytes()).hexdigest(),
          "setup_url":prefix+f"FrameForge-Studio-{VERSION}-Setup.exe",
          "notes":"Instalador renovado, perfiles CPU/NVIDIA/Color, cambio de motor y verificaciÃ³n de actualizaciones."}
(DIST/"update-manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print(asset)

