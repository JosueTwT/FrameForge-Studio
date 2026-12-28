import tempfile,zipfile
from pathlib import Path
import updater
assert updater._parts("1.3.0")>updater._parts("1.1.0")
with tempfile.TemporaryDirectory() as tmp:
    tmp=Path(tmp)
    valid=tmp/"good.zip"
    with zipfile.ZipFile(valid,"w") as z:
        for name in ("app.py","engine.py","updater.py","Instalador/install.ps1","Instalador/install-core.ps1"):
            z.writestr("FrameForge/"+name,"test")
    assert updater.extract_validated(valid,tmp/"good").is_dir()
    for filename in ("../outside","FrameForge/../../outside","FrameForge/C:/bad","FrameForge/..\\outside"):
        p=tmp/"bad.zip"
        with zipfile.ZipFile(p,"w") as z:z.writestr(filename,"bad")
        try:updater.extract_validated(p,tmp/"bad")
        except ValueError:pass
        else:raise AssertionError(filename)
print("Update package path validation passed.")
