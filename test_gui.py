import os
os.environ['QT_QPA_PLATFORM']='offscreen'
from app import *
app=application()
win=Editor(False)
win.show()
app.processEvents()
def wait():
    now=time.time()
    while win.busy and time.time()-now<12:
        app.processEvents()
        time.sleep(.03)
    assert not win.busy
errors=[]
win.error=lambda err: errors.append(str(err))
path=win.base/'clip'
path.mkdir()
files=[]
for i in range(5):
    f=path/f'{i:06}.png'
    im=Image.new('RGB',(320,180))
    im.paste('red',(60+i,35,220,150))
    im.save(f)
    files.append(f)
win.clips=[studio.Clip(path,studio.fresh('muerte',20,'Color'),files)]
win.select(0)
win.set_view(2)
wait()
assert win.clip.preview and not errors, errors
for v in range(4):
    win.set_view(v)
    assert win.views[v].isChecked()
for i in [1,2,0]:win.tab(i)
win.process()
wait()
assert len(win.clip.result)==5 and not errors,errors
win.seek(3)
win.resize(1100,680)
app.processEvents()
assert not win.grab().isNull()
print('UI',win.size(),win.canvas.size())
win.seek(len(files)-1)
win.advance()
assert win.clip.index==len(files)-1
win.loop.setChecked(True)
win.advance()
assert win.clip.index==0
win.clip.data.update(mode='Lazo fijo')
win.invalidate()
win.tab(0)
win.mark(70,50,1,[[70,50],[120,50],[120,90],[70,90]])
win.mark(80,60,0,[[80,60],[84,60],[84,64],[80,64]])
win.preview()
wait()
assert win.clip.preview[1].getpixel((82,62))[3]==0 and win.clip.preview[1].getpixel((72,52))[3]==255
win.process()
wait()
assert len(win.clip.result)==5
win.clip.data.update(mode='Color',action='Conservar')
win.invalidate()
win.tab(1)
win.mark(100,100,1)
wait()
assert win.clip.data['palette']==[['Conservar',[255,0,0]]]
assert win.clip.preview[1].getpixel((72,52))[3]==255
win.flip_color(0)
wait()
assert win.clip.preview[1].getpixel((72,52))[3]==0
win.remove_color(0)
wait()
win.tab(2)
win.fullscreen()
assert win.clip.data['scale']==100 and not errors,errors
win.modified=False
win.close()
from unittest.mock import patch
with patch.object(updater,'check',return_value=dict(available=True,latest='2.3.0',notes='Prueba de notas')),patch.object(updater,'save_skip') as skip,patch.object(updater,'should_notify',return_value=True):
    win=Editor(True)
    win.show()
    def dismiss():
        dlg=app.activeModalWidget()
        if not dlg:return
        labels={b.text():b for b in dlg.findChildren(QPushButton)}
        if 'Saltar actualización' in labels and len(labels)==3 and dlg.findChild(QTextEdit).toPlainText()=='Prueba de notas':
            labels['Saltar actualización'].click()
        else:dlg.reject()
    t=QTimer()
    t.timeout.connect(dismiss)
    t.start(100)
    end=time.time()+4
    while not skip.called and time.time()<end:
        app.processEvents()
        time.sleep(.02)
    skip.assert_called_once_with('2.3.0')
    t.stop()
    win.close()
    print('Startup notification and notes OK')

# Test the model picker, guide, export dialog and automatic CPU tracking.
win=Editor(False)
win.show()
app.processEvents()
folder=win.base/'seq'
folder.mkdir()
frames=[]
for i in range(5):
    im=Image.new('RGB',(320,180))
    im.paste('red',(60+i,35,220,150))
    frames.append(folder/f'{i:06}.png')
    im.save(frames[-1])
win.clips=[studio.Clip(folder,studio.fresh('demo',24,'Auto'),frames)]
win.select(0)
win.error=lambda err:errors.append(str(err))
win.mark(88,55,True,[(88,55),(100,56),(110,65)])
win.preview()
wait()
assert win.clip.preview and not errors,errors
win.process()
wait()
assert len(win.clip.result)==5 and not errors,errors
seen=[]
def visit():
    dlg=app.activeModalWidget()
    try:
        if dlg.windowTitle()=='Exportar':
            fmt,scope,quality,limit=dlg.findChildren(QComboBox)
            fmt.setCurrentIndex(4)
            for i in [1,2,3,0]:
                quality.setCurrentIndex(i)
                app.processEvents()
                assert not dlg.grab().isNull()
        seen.append(dlg.windowTitle())
    finally:dlg.reject()
for method in (win.guide,win.models,win.export):
    QTimer.singleShot(60,visit)
    method()
assert len(seen)==3,seen
win.modified=False
win.close()
print('Guide, model picker, Auto tracking, four export settings OK')
