from __future__ import annotations
import sys, os
from pathlib import Path
import tempfile
LOG=Path(os.getenv("LOCALAPPDATA") or tempfile.gettempdir())/"FrameForge"/"diagnostico.log"
try:
    LOG.parent.mkdir(parents=True,exist_ok=True)
    if LOG.exists() and LOG.stat().st_size>3000000: LOG.replace(LOG.with_suffix(".old"))
    stream=LOG.open("a",encoding="utf8",buffering=1)
except OSError:
    stream=open(os.devnull,"w")
if sys.stdout is None: sys.stdout=stream
if sys.stderr is None: sys.stderr=stream
import json,threading,queue,traceback,shutil,importlib.util,re,time
from PIL import Image
import engine,studio,updater,motors
try:
    from PySide6.QtCore import *
    from PySide6.QtGui import *
    from PySide6.QtWidgets import *
except ImportError:
    from PySide2.QtCore import *
    from PySide2.QtGui import *
    from PySide2.QtWidgets import *
ROOT=Path(__file__).parent
import language
T=language.translate
STYLE="""
* {color:#e5e9f5;font-family:"Segoe UI","DejaVu Sans";font-size:13px;}
QMainWindow,QDialog,QMessageBox,QInputDialog {background:#0e1017}
QFrame#panel,QScrollArea,QScrollArea>QWidget>QWidget {background:#171a24;border-radius:12px;}
QLabel {background:transparent}
QScrollArea QPushButton,QScrollArea QComboBox,QScrollArea QLineEdit,QScrollArea QSpinBox,QScrollArea QDoubleSpinBox {min-height:18px;}
QSpinBox::up-button,QDoubleSpinBox::up-button,QSpinBox::down-button,QDoubleSpinBox::down-button {width:18px;background:#394257;border-radius:3px;}
QLabel#dim,QCheckBox {color:#a5adc4;font-size:12px}
QLabel#cap {color:#939db8;font-size:11px;font-weight:700;letter-spacing:1.4px}
QLabel#title {font-size:18px;font-weight:700}
QLabel#mint {color:#62e8ce;font-size:12px;font-weight:600}
QPushButton,QToolButton,QComboBox,QSpinBox,QDoubleSpinBox,QLineEdit {background:#242938;border:1px solid #31374a;border-radius:7px; padding:7px 10px;}
QPushButton:hover,QComboBox:hover,QLineEdit:focus,QSpinBox:focus {background:#30374a;border-color:#596783}
QPushButton:disabled,QComboBox:disabled {color:#757f9a;background:#1c202c}
QPushButton#primary {background:#60e8c3;color:#082a25;font-weight:bold;border-color:#60e8c3;padding:8px 15px}
QPushButton#primary:hover {background:#9dffe2}
QPushButton#plain {background:transparent;border:0;color:#b5bed2;padding:7px}
QPushButton#plain:hover {background:#2c3244;color:white}
QPushButton#plain:checked,QPushButton:checked {background:#253c40;color:#71f2cf;border-color:#39645f}
QPushButton#purple {background:#7864e9;color:white;border-color:#8771f7;font-weight:bold}
QPushButton#purple:hover {background:#917ffd}
QListWidget,QTextEdit {background:#171a24;border:0;outline:none}
QListWidget::item {padding:8px 5px;border-radius:7px;margin:3px 0}
QListWidget::item:selected {background:#263d41;color:#78efcf}
QListWidget::item:hover {background:#303849}
QAbstractItemView {background:#242938;selection-background-color:#355153}
QScrollBar:vertical {background:transparent;width:6px}
QScrollBar::handle:vertical {background:#49516a;border-radius:3px;min-height:26px}
QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical {height:0}
QSlider::groove:horizontal {height:4px;background:#363c50;border-radius:2px}
QSlider::sub-page:horizontal {background:#5adbb9}
QSlider::handle:horizontal {width:12px;background:#76ffda;margin:-4px 0;border-radius:6px}
QProgressBar {background:#252a3a;border:0;border-radius:3px;max-height:6px}
QProgressBar::chunk {background:#64e7c4;border-radius:3px}
QToolTip {background:#242938;color:white;border:1px solid #39405a}
"""
def layout(parent=None,row=False,pad=0,gap=8):
    box=(QHBoxLayout if row else QVBoxLayout)(parent)
    box.setContentsMargins(pad,pad,pad,pad)
    box.setSpacing(gap)
    return box
def panel(box,width=0,row=False,pad=13):
    frame=QFrame()
    frame.setObjectName('panel')
    if width:frame.setFixedWidth(width)
    box.addWidget(frame)
    return layout(frame,row,pad)
def label(box,text,style='',wrap=False):
    l=QLabel(T(text))
    l.setProperty('sourceLabel',text)
    l.setTextFormat(Qt.PlainText)
    l.setObjectName(style)
    l.setWordWrap(wrap)
    box.addWidget(l)
    return l
def row(box,gap=6):
    r=layout(row=True,gap=gap)
    box.addLayout(r)
    return r
def button(box,text,callback,style='',key=''):
    b=QPushButton(T(text))
    b.setProperty('sourceLabel',text)
    b.setObjectName(style)
    b.setCursor(Qt.PointingHandCursor)
    b.clicked.connect(lambda checked=False:callback())
    b.setAutoDefault(False)
    if key:b.setShortcut(QKeySequence(key))
    box.addWidget(b)
    return b
def combo(box,labels):
    c=QComboBox()
    c.addItems([T(v) for v in labels])
    box.addWidget(c)
    return c
def pix(im):
    im=im.convert('RGBA')
    data=im.tobytes()
    return QPixmap.fromImage(QImage(data,im.width,im.height,im.width*4,QImage.Format_RGBA8888).copy())
def thumb(file,size):
    with Image.open(file) as im:
        im.thumbnail(size)
        return pix(im)
def show_dialog(d):
    return d.exec() if hasattr(d,'exec') else d.exec_()

class Canvas(QWidget):
    def __init__(self,window):
        super().__init__()
        self.win=window
        self.setMinimumSize(260,135)
        self.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Expanding)
        self.image=None
        self.stroke=[]
        self.include=True
        self.rectimg=QRect()
        self.setCursor(Qt.CrossCursor)
        self.tile=QPixmap(28,28)
        self.tile.fill(QColor('#222633'))
        p=QPainter(self.tile)
        for k in [0,14]:p.fillRect(k,k,14,14,QColor('#2d3240'))
        p.end()
    def paintEvent(self,event):
        p=QPainter(self)
        p.fillRect(self.rect(),QColor('#0c0e15'))
        w,h=self.width(),self.height()
        p.setRenderHint(QPainter.Antialiasing)
        if self.image is None:
            p.setPen(QColor('#252837'))
            for x in range(w//2%22,w,22):
                for y in range(h//2%22,h,22):p.drawPoint(x,y)
            p.drawPixmap(w//2-39,h//2-82,78,78,self.win.windowIcon().pixmap(128,128))
            p.setPen(QColor('#ebeffc'))
            p.setFont(QFont('Segoe UI',16,QFont.Bold))
            p.drawText(QRect(0,h//2+6,w,32),Qt.AlignCenter,T('Tu lienzo está listo'))
            p.setFont(QFont('Segoe UI',10))
            p.setPen(QColor('#a2aecb'))
            p.drawText(QRect(0,h//2+42,w,26),Qt.AlignCenter,T('Arrastra un video o una secuencia PNG'))
        else:
            size=self.image.size().scaled(w-12,h-12,Qt.KeepAspectRatio)
            r=QRect(QPoint(),size)
            r.moveCenter(self.rect().center())
            self.rectimg=r
            p.fillRect(r,QBrush(self.tile))
            p.setRenderHint(QPainter.SmoothPixmapTransform,True)
            p.drawPixmap(r,self.image)
            if self.win.clip.data['mode'] in motors.TRACK|{'Lazo fijo','Color'} and (self.win.view==0 or self.win.pending or self.stroke):
                def at(x,y):
                    return QPointF(r.x()+x*r.width()/self.image.width(),r.y()+y*r.height()/self.image.height())
                def polygon(points,positive):
                    ink=QColor('#66ffd6' if positive else '#ff6580')
                    p.setPen(QPen(ink,2))
                    ink.setAlpha(48)
                    p.setBrush(ink)
                    p.drawPolygon(QPolygonF([at(x,y) for x,y in points]))
                def line(points,positive):
                    p.setPen(QPen(QColor('#59ffd5' if positive else '#ff6088'),4))
                    p.drawPolyline(QPolygonF([at(x,y) for x,y in points]))
                for mark in (self.win.clip.data['marks'].get(self.win.clip.index,[]) if self.win.clip.data['mode']!='Color' else []):
                    obj,x,y,pos=mark[:4]
                    if len(mark)>5:line(mark[4],pos);continue
                    if len(mark)>4:polygon(mark[4],pos);continue
                    center=at(x,y)
                    p.setPen(QPen(QColor('#0b1017'),2))
                    p.setBrush(QColor('#64ffd3' if pos else '#ff557d'))
                    p.drawEllipse(center,7,7)
                    p.drawText(QRectF(center.x()-8,center.y()-8,16,16),Qt.AlignCenter,str(obj))
                if self.stroke and not self.win.paint_mode:(polygon if self.win.clip.data['tool']=='Lazo' else line)(self.stroke,self.include)
            if self.stroke and self.win.paint_mode:
                pen=QPen(QColor('#aa54ffd0' if self.win.paint_mode==1 else '#aaff497e'))
                pen.setCapStyle(Qt.RoundCap)
                pen.setWidthF(max(1,self.win.width_control.value()*r.width()/self.image.width()))
                p.setPen(pen)
                pts=QPolygonF([QPointF(r.x()+x*r.width()/self.image.width(),r.y()+y*r.height()/self.image.height()) for x,y in self.stroke])
                p.drawPolyline(pts)
                p.drawPoint(pts[0])
        p.end()
    def coords(self,e):
        at=e.position().toPoint() if hasattr(e,'position') else e.pos()
        r=self.rectimg
        if not r.contains(at) and not self.stroke:return None
        return [min(n-1,max(0,int(v*n/max(1,span)))) for v,n,span in (
            (at.x()-r.x(),self.image.width(),r.width()),(at.y()-r.y(),self.image.height(),r.height()))]
    def mousePressEvent(self,e):
        if self.image is None:return self.win.add()
        self.win.pause()
        pt=self.coords(e)
        if pt is None:return
        c=self.win.clip
        self.include=int(e.button()!=Qt.RightButton)
        if self.win.paint_mode:
            if self.win.view==0:self.win.set_view(2)
            if self.win.busy:return
            self.stroke=[pt]
            self.update()
            return
        if not self.win.picking and c.data['mode'] in motors.TRACK|{'Lazo fijo','Color'} and c.data['tool']!='Puntos':
            self.stroke=[pt]
            self.update()
        else:self.win.mark(*pt,self.include)
    def mouseMoveEvent(self,e):
        if self.stroke:
            pt=self.coords(e)
            if pt!=self.stroke[-1]:
                self.stroke.append(pt)
                self.update()
    def mouseReleaseEvent(self,e):
        if not self.stroke:return
        self.mouseMoveEvent(e)
        points=self.stroke
        self.stroke=[]
        if self.win.paint_mode:
            self.win.paint_at(points)
            self.update()
            return
        self.win.mark(*points[0],self.include,points if len(points)>=(3 if self.win.clip.data['tool']=='Lazo' else 2) else None)
        self.update()

class Strip(QWidget):
    def __init__(self,win):
        super().__init__()
        self.win=win
        self.setFixedHeight(66)
        self.setCursor(Qt.PointingHandCursor)
        self.key=None
    def paintEvent(self,event):
        c=self.win.clip
        if not c:return
        w=self.width()
        n=min(max(1,w//78),16,len(c.frames))
        key=(c.path,n,bool(c.result))
        if self.key!=key:
            self.key=key
            self.ids=[round(i*(len(c.frames)-1)/max(1,n-1)) for i in range(n)]
            self.images=[thumb((c.result or c.frames)[i],(82,46)) for i in self.ids]
        p=QPainter(self)
        for i,(idx,pm) in enumerate(zip(self.ids,self.images)):
            x=int(i*w/n)
            r=QRect(x,13,int(w/n)-3,51)
            p.fillRect(r,QColor('#0e111b'))
            p.drawPixmap(r.center().x()-pm.width()//2,15+(46-pm.height())//2,pm)
            p.setPen(QColor('#778099'))
            p.setFont(QFont('Segoe UI',8))
            p.drawText(x+3,10,str(idx+1))
            if idx in c.data['marks']:p.fillRect(x,61,r.width(),3,QColor('#a290ff'))
        for frame in set(c.data['marks'])|set(c.data['paint']):
            p.fillRect(round((w-4)*frame/max(1,len(c.frames)-1)),1,4,8,QColor('#ffc76d' if frame in c.data['paint'] else '#b891ff'))
        x=round((w-4)*c.index/max(1,len(c.frames)-1))
        p.fillRect(x,1,2,65,QColor('#68f4ce'))
        p.fillRect(x-3,0,8,6,QColor('#68f4ce'))
        p.end()
    def mousePressEvent(self,e):
        if self.win.clip:
            x=e.position().x() if hasattr(e,'position') else e.x()
            self.win.seek(round((len(self.win.clip.frames)-1)*x/max(1,self.width()-4)))
    mouseMoveEvent=mousePressEvent

def picker(parent=None):
    dlg=QDialog(parent)
    dlg.setWindowTitle(T('FrameForge  ·  Modelos opcionales'))
    dlg.setMinimumWidth(455)
    box=layout(dlg,pad=22,gap=12)
    label(box,'Modelos de seguimiento','mint')
    label(box,'Rápido y Color ya funcionan sin descargas. Puedes elegir varios modelos ahora o volver después. Tiny es el más ligero de SAM 2.1.','dim',True)
    checks={}
    for key,title in motors.NAMES.items():
        done=motors.ready(key)
        w=QCheckBox(title+('    ·    Instalado' if done else ''))
        w.setEnabled(not done)
        checks[key]=w
        box.addWidget(w)
    label(box,'Las opciones Beta descargan y ejecutan código externo de los repositorios de EdgeTAM y XMem. Para usar IA instala el perfil CPU o NVIDIA.','dim',True)
    if parent:button(box,'Cambiar instalación',lambda:dlg.done(2),'plain')
    bar=row(box)
    button(bar,'Más tarde',dlg.reject,'plain')
    button(bar,'Descargar selección',dlg.accept,'mint')
    answer=show_dialog(dlg)
    if answer==2:return 'switch'
    return [k for k,w in checks.items() if w.isChecked()] if answer else []

def prepare_models(app):
    app.setQuitOnLastWindowClosed(False)
    keys=picker()
    if not keys:return
    progress=QProgressDialog('Preparando modelos…','Cancelar',0,100)
    progress.setMinimumWidth(440)
    progress.setAutoClose(False)
    progress.setAutoReset(False)
    stop=threading.Event()
    progress.canceled.connect(stop.set)
    def report(n,msg):
        progress.setLabelText(msg)
        progress.setValue(int(n))
        app.processEvents()
        engine.check(stop)
    progress.show()
    try:
        for k in keys:
            report(0,motors.NAMES[k])
            motors.install(k,stop,report)
    except Exception as exc:
        if not stop.is_set():QMessageBox.warning(None,'Descarga opcional',str(exc))
    finally:progress.close()

class Editor(QMainWindow):
    def change_language(self,index):
        if getattr(self,'tour',None):self.end_tour()
        language.english=bool(index)
        try:language.save()
        except OSError as e:self.error(e)
        for w in self.findChildren(QWidget):
            source=w.property('sourceLabel')
            if source and isinstance(w,(QLabel,QPushButton)) and w not in (self.project,self.status):
                shortcut=w.shortcut() if isinstance(w,QPushButton) else None
                w.setText(T(source))
                if shortcut:w.setShortcut(shortcut)
        self.loop.setText(T('Bucle'))
        self.pause()
        self.memory()
        self.tab(self.page)
        self.draw()
        self.refresh()
        self.status.setText(T('Listo'))
    def memory(self):
        free=motors.available_mb()
        info=[]
        try:
            import psutil
            info.append(f'CPU {psutil.cpu_percent():.0f} %')
        except Exception:pass
        if free:info.append(f'{free/1024:.1f} GB '+T('libres'))
        self.resources.setText('   ·   '.join(info))

    def audio_dialog(self):
        c=self.clip
        if not c:return self.error('Importa una animación primero.')
        self.pause()
        dlg=QDialog(self)
        dlg.setWindowTitle(T('Audio de la animación'))
        dlg.setMinimumWidth(430)
        box=layout(dlg,pad=20,gap=12)
        label(box,c.data['name'],'title')
        path=c.path/'sound.wav'
        label(box,'Audio incluido en el proyecto' if path.exists() else 'Sin audio','mint')
        label(box,'Importa un sonido o extrae el audio de un video. Se reproducirá una vez por activación.','dim',True)
        def load():
            file=QFileDialog.getOpenFileName(dlg,T('Importar sonido'),'', 'Audio / Video (*.wav *.ogg *.flac *.mp3 *.aac *.m4a *.mp4 *.webm *.mkv *.mov)')[0]
            if not file:return
            self.stop_audio()
            dlg.accept()
            def done(_):
                self.dirty()
                self.audio_dialog()
            self.job(lambda:studio.import_sound(c,file,self.cancel),done)
        button(box,'Cambiar sonido' if path.exists() else 'Importar sonido',load,'purple')
        if path.exists():
            for key,title,hi in [('volume','Volumen (%)',100),('delay','Retraso (ms)',60000)]:
                line=row(box)
                label(line,title)
                w=QSpinBox()
                w.setRange(0,hi)
                w.setValue(c.data[key])
                line.addWidget(w)
                def update(value,key=key):
                    self.stop_audio()
                    c.data[key]=value
                    self.dirty()
                w.valueChanged.connect(update)
            bar=row(box)
            button(bar,'Escuchar',lambda:self.start_audio(0))
            button(bar,'Detener',self.stop_audio)
            def remove():
                self.stop_audio()
                path.unlink(missing_ok=True)
                self.dirty()
                dlg.accept()
            button(box,'Quitar sonido',remove,'plain')
        button(box,'Listo',dlg.accept,'primary')
        show_dialog(dlg)
        self.stop_audio()
    def stop_audio(self):
        self.audio_id=getattr(self,'audio_id',0)+1
        if getattr(self,'audio_open',False):
            import ctypes
            ctypes.windll.winmm.mciSendStringW('close ffclip',None,0,0)
            self.audio_open=False
    def start_audio(self,ms):
        self.stop_audio()
        c=self.clip
        if not c or not (c.path/'sound.wav').exists():return
        ticket=self.audio_id
        def play():
            if self.audio_id!=ticket:return
            if sys.platform!='win32':
                self.status.setText(T('La escucha requiere Windows.'))
                return
            import ctypes
            send=ctypes.windll.winmm.mciSendStringW
            path=c.path/'sound.wav'
            if send(f'open "{path}" type waveaudio alias ffclip',None,0,0):
                self.status.setText(T('No se pudo abrir el audio.'))
                return
            self.audio_open=True
            send('set ffclip time format milliseconds',None,0,0)
            send('setaudio ffclip volume to '+str(c.data['volume']*10),None,0,0)
            send('play ffclip from '+str(max(0,ms-c.data['delay'])),None,0,0)
        QTimer.singleShot(max(0,c.data['delay']-ms),play)
    def retouch(self,kind):
        if not self.clip:return
        self.pause()
        self.paint_mode=kind
        self.picking=False
        for i,b in enumerate(self.paint_buttons):b.setChecked(i==kind)
        self.width_control.setEnabled(bool(kind))
        self.canvas.stroke=[]
        if kind and self.clip:self.set_view(2)
        else:self.draw()
    def paint_at(self,points):
        c=self.clip
        if self.busy:return
        if self.pending:
            self.note.setText(T('Pulsa F5 o procesa primero para retocar la máscara.'))
            return
        c.data['paint'].setdefault(c.index,[]).append([self.paint_mode==1,self.width_control.value(),points])
        self.dirty()
        self.draw()
    def undo_paint(self):
        c=self.clip
        if not c:return
        edits=c.data['paint'].get(c.index,[])
        if edits:
            edits.pop()
            if not edits:c.data['paint'].pop(c.index)
            self.dirty()
            self.draw()
    def anchors(self):
        c=self.clip
        if not c:return
        self.pause()
        if c.data['mode'] not in motors.TRACK|{'Lazo fijo'}:return self.error('Elige Rápido, IA o Lazo fijo para usar cuadros guía. Color usa una paleta global.')
        self.retouch(0)
        dlg=QDialog(self)
        dlg.setMinimumSize(430,380)
        dlg.setWindowTitle(T('Cuadros guía'))
        box=layout(dlg,pad=18)
        label(box,'Selecciona varios cuadros con Ctrl o Mayús. Copia tus marcas si el objeto sigue en el mismo lugar, o abre cada cuadro y corrígelas.','dim',True)
        items=QListWidget()
        items.setSelectionMode(QAbstractItemView.ExtendedSelection)
        box.addWidget(items)
        for i in range(len(c.frames)):
            marks=c.data['marks'].get(i,[])
            items.addItem(f'{i+1:04d}     {i/c.data["fps"]:.2f} s'+('     ◆ '+T('Marcas')+f'  {len(marks)}' if marks else ''))
        items.setCurrentRow(c.index)
        def accept():
            dlg.accept()
            self.seek(items.currentRow())
            self.set_view(0)
        items.itemDoubleClicked.connect(lambda *_:accept())
        def copy_marks():
            import copy
            marks=c.data['marks'].get(c.index)
            if not marks:return self.error('Marca el objeto en el cuadro actual primero.')
            ids=[items.row(x) for x in items.selectedItems() if items.row(x)!=c.index]
            if not ids:return self.error('Selecciona uno o más cuadros de destino.')
            if any(c.data['marks'].get(i) for i in ids) and not self.ask('¿Reemplazar las marcas existentes en los cuadros seleccionados?'):return
            for i in ids:c.data['marks'][i]=copy.deepcopy(marks)
            c.mask=False
            self.invalidate()
            dlg.accept()
        button(box,'Copiar marcas actuales a la selección',copy_marks,'purple')
        button(box,'Ir al cuadro',accept,'primary')
        show_dialog(dlg)
    def guide(self):
        if getattr(self,'tour',None):self.end_tour()
        self.pause()
        self.steps=[
        (self.import_button,'Importa tu video aquí. También puedes abrir una secuencia de PNG con el botón de abajo.'),
        (self.tabs[0],'En Recorte elige Color para quitar tonos, Original para conservar el PNG o Rápido para marcar una región. El seguimiento es opcional.'),
        (self.canvas,'Con Seleccionar activo, arrastra dentro del objeto. El botón derecho excluye. En Color, el trazo recoge tonos de la imagen.'),
        (self.anchor_button,'Marca el mismo objeto en diferentes momentos. Aquí puedes copiar las marcas a varios cuadros y volver a cada uno para corregirlas.'),
        (self.preview_button,'Prueba solo este cuadro con F5. Revisa Transparencia y Máscara antes de procesar todo.'),
        (self.processbtn,'Procesa la animación. Con seguimiento apagado, la selección queda fija hasta el próximo cuadro guía.'),
        (self.paint_buttons[1],'El pincel restaura píxeles originales. El borrador los oculta solo en este cuadro. Cambia el diámetro a la derecha.'),
        (self.audio_button,'Añade un sonido y ajusta su retraso. Escúchalo con la animación usando la barra espaciadora.'),
        (self.tabs[2],'Configura el tamaño y el activador del HUD. Cada animación debe tener un nombre distinto.'),
        (self.export_button,'Para imagen y sonido elige Bedrock y marca Crear complemento. Activa ambos paquetes y ejecuta la función de funciones.txt desde el chat.')]
        self.tour=QFrame(self)
        self.tour.setStyleSheet('QFrame#walk{background:#191e30;border:2px solid #63edcf;border-radius:12px}')
        self.tour.setObjectName('walk')
        self.tour.setFixedWidth(365)
        box=layout(self.tour,pad=16,gap=10)
        self.count_step=label(box,'','mint')
        self.step_text=label(box,'','',True)
        bar=row(box)
        button(bar,'Salir',self.end_tour,'plain')
        self.backbtn=button(bar,'Atrás',lambda:self.show_step(self.step-1))
        self.nextbtn=button(bar,'Siguiente',lambda:self.show_step(self.step+1),'primary')
        self.focus_ring=QFrame(self)
        self.focus_ring.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.focus_ring.setStyleSheet('background:transparent;border:3px solid #60edca;border-radius:7px')
        self.show_step(0)
    def end_tour(self):
        for w in (self.tour,self.focus_ring):
            w.hide()
            w.deleteLater()
        self.tour=None
    def show_step(self,i):
        if i>=len(self.steps):return self.end_tour()
        self.step=i
        target,txt=self.steps[i]
        self.count_step.setText(T('Guía')+f'    {i+1} / {len(self.steps)}')
        self.step_text.setText(T(txt))
        self.backbtn.setEnabled(i>0)
        self.nextbtn.setText(T('Finalizar' if i+1==len(self.steps) else 'Siguiente'))
        self.tour.show()
        self.tour.adjustSize()
        rect=QRect(target.mapTo(self,QPoint()),target.size()).adjusted(-3,-3,3,3)
        self.focus_ring.setGeometry(rect)
        self.focus_ring.show()
        self.focus_ring.raise_()
        x=max(6,min(self.width()-371,rect.center().x()-182))
        y=rect.bottom()+10
        if y+self.tour.height()>self.height():y=rect.top()-self.tour.height()-10
        self.tour.move(x,max(5,y))
        self.tour.raise_()
    def resizeEvent(self,event):
        super().resizeEvent(event)
        if getattr(self,'tour',None):self.show_step(self.step)
    def models(self):
        keys=picker(self)
        if keys=='switch':return self.switch()
        if not keys:return
        if not importlib.util.find_spec('sam2'):return self.switch()
        self.job(lambda:[motors.install(k,self.cancel,self.report) for k in keys],lambda _:self.status.setText(T('Modelos preparados')))

    def resolve(self,c,preview):
        d=dict(c.data,mode=motors.choose(c.data,self.profile,len(c.frames)))
        key={'SAM 2':'sam-'+d['model'],'EdgeTAM':'edge','XMem':'xmem'}.get(d['mode'])
        if key:
            if d['device']=='opencl':d['device']='cpu'
            if not importlib.util.find_spec('sam2'):
                self.error('Selecciona Rápido o abre Motores y descargas → Cambiar instalación y elige CPU o NVIDIA.')
                return
            if not motors.ready(key) and not self.ask('Se descargará '+motors.NAMES[key]+('. Incluye código externo del proyecto.' if key in ('edge','xmem') else '.')+' ¿Continuar?'):return
            warn=motors.warnings_for(d,1 if preview else len(c.frames))
            if warn and not self.ask(warn):return
        return d

    def __init__(self,startup=True):
        super().__init__()
        self.setWindowTitle('FrameForge Studio  •  '+updater.VERSION)
        self.setWindowIcon(QIcon(str(ROOT/'FrameForge.ico')))
        self.setAcceptDrops(True)
        self.resize(1380,860)
        self.work=tempfile.TemporaryDirectory(prefix='FrameForge_')
        self.base=Path(self.work.name)
        self.clips=[]
        self.clip=None
        self.path=None
        self.modified=False
        self.paint_mode=0
        self.view=0
        self.pending=False
        self.busy=False
        self.checking=False
        self.picking=False
        self.cancel=threading.Event()
        self.queue=queue.Queue()
        self.timer=QTimer(self)
        self.timer.timeout.connect(self.advance)
        self.pulse=QTimer(self)
        self.pulse.timeout.connect(self.poll)
        self.pulse.start(50)
        self.profile='CPU'
        try:self.profile=json.loads((ROOT/'install-profile.json').read_text('utf-8-sig'))['mode']
        except Exception:pass
        body=QWidget()
        self.setCentralWidget(body)
        outer=layout(body,pad=12,gap=10)
        self.workspace=QWidget()
        outer.addWidget(self.workspace,1)
        shell=layout(self.workspace,gap=10)
        head=row(shell,10)
        brand=label(head,'')
        brand.setPixmap(self.windowIcon().pixmap(37,37))
        label(head,'FrameForge','title')
        label(head,'STUDIO   /   2.3','mint')
        head.addSpacing(15)
        button(head,'Nuevo',self.new,'plain','Ctrl+N')
        button(head,'Abrir',self.open_project,'plain','Ctrl+O')
        button(head,'Guardar',self.save,'plain','Ctrl+S')
        button(head,'Guardar como…',lambda:self.save(True),'plain','Ctrl+Shift+S')
        head.addStretch()
        self.locale=combo(head,['Español','English'])
        self.locale.setFixedWidth(102)
        self.locale.setCurrentIndex(int(language.english))
        self.locale.currentIndexChanged.connect(self.change_language)
        button(head,'Guía  F1',self.guide,'plain','F1')
        self.updatebutton=button(head,'Actualizaciones',self.check,'plain')
        self.export_button=button(head,'Exportar  ↗',self.export,'primary','Ctrl+E')
        middle=row(shell,10)
        shell.setStretch(1,1)
        left=panel(middle,223)
        label(left,'PROYECTO','cap')
        self.project=label(left,'Sin guardar','title')
        self.import_button=button(left,'＋   Importar video',self.add,'purple','Ctrl+I')
        button(left,'Secuencia PNG',lambda:self.add(True))
        button(left,'Abrir .mcpack',self.import_pack,'plain')
        left.addSpacing(5)
        self.total=label(left,'ANIMACIONES   /   0','cap')
        self.items=QListWidget()
        self.items.setIconSize(QSize(50,40))
        self.items.currentRowChanged.connect(self.select)
        left.addWidget(self.items,1)
        self.audio_button=button(left,'♫   Audio',self.audio_dialog)
        button(left,'Quitar animación',self.remove,'plain')
        button(left,'Motores y descargas',self.models,'purple')
        center=layout(gap=6)
        middle.addLayout(center,1)
        toolbar=panel(center,row=True,pad=5)
        self.views=[]
        for i,t in enumerate(['Original','Selección','Transparencia','Máscara']):
            b=button(toolbar,t,lambda i=i:self.set_view(i),'plain')
            b.setCheckable(True)
            self.views.append(b)
        self.views[0].setChecked(True)
        tools=row(center,4)
        self.paint_buttons=[]
        for k,t in enumerate(['Seleccionar','Pincel','Borrador']):
            b=button(tools,t,lambda k=k:self.retouch(k),'plain')
            b.setCheckable(True)
            self.paint_buttons.append(b)
        self.paint_buttons[0].setChecked(True)
        self.width_control=QSpinBox()
        self.width_control.setRange(1,512)
        self.width_control.setValue(24)
        self.width_control.setSuffix(' px')
        self.width_control.setEnabled(False)
        tools.addWidget(self.width_control)
        button(tools,'↶',self.undo_paint,'plain','Ctrl+Z').setToolTip(T('Deshacer retoque'))
        self.canvas=Canvas(self)
        center.addWidget(self.canvas,1)
        self.note=label(center,'Importa un clip para comenzar.','mint')
        self.note.setMinimumWidth(0)
        self.note.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Preferred)
        acts=row(center)
        self.preview_button=button(acts,'Vista previa   F5',self.preview,'','F5')
        self.processbtn=button(acts,'Procesar video',self.process,'primary','Ctrl+Return')
        right=panel(middle,296,pad=10)
        label(right,'INSPECTOR','cap')
        self.tabrow=row(right,2)
        self.tabs=[]
        for i,t in enumerate(['Recorte','Colores','Bedrock']):
            b=button(self.tabrow,t,lambda i=i:self.tab(i),'plain')
            b.setCheckable(True)
            self.tabs.append(b)
        self.scroll=QScrollArea()
        self.scroll.setFrameShape(QFrame.NoFrame)
        self.scroll.setWidgetResizable(True)
        right.addWidget(self.scroll,1)
        self.page=0
        self.tab(0)
        foot=panel(shell,pad=10)
        bar=row(foot)
        self.clock=label(bar,'00:00.000','mint')
        button(bar,'−1',lambda:self.seek(self.clip.index-1) if self.clip else None,'plain')
        self.play=button(bar,'▶   Reproducir',self.toggle,'','Space')
        button(bar,'+1',lambda:self.seek(self.clip.index+1) if self.clip else None,'plain')
        self.anchor_button=button(bar,'◆  Cuadros guía',self.anchors,'plain')
        self.loop=QCheckBox(T('Bucle'))
        bar.addWidget(self.loop)
        self.slider=QSlider(Qt.Horizontal)
        self.slider.valueChanged.connect(self.seek)
        bar.addWidget(self.slider,1)
        self.indexlabel=label(bar,'0 / 0','dim')
        self.strip=Strip(self)
        foot.addWidget(self.strip)
        bottom=row(outer)
        self.status=label(bottom,'Listo   ·   Ctrl+I para importar   /   Ctrl+S para guardar','dim')
        self.status.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Preferred)
        bottom.setStretch(0,1)
        self.resources=label(bottom,'','dim')
        self.monitor=QTimer(self)
        self.monitor.timeout.connect(self.memory)
        self.monitor.start(3000)
        self.memory()
        self.progress=QProgressBar()
        self.progress.setTextVisible(False)
        self.progress.setFixedWidth(180)
        bottom.addWidget(self.progress)
        self.stop=button(bottom,'Cancelar',self.cancel.set,'plain')
        self.stop.hide()
        if startup:QTimer.singleShot(350,lambda:self.check(True))
    def tab(self,i):
        self.page=i
        self.picking=False
        for n,b in enumerate(self.tabs):b.setChecked(i==n)
        area=QWidget()
        box=layout(area,pad=4,gap=9)
        box.setSizeConstraint(QLayout.SetMinimumSize)
        self.scroll.setWidget(area)
        c=self.clip
        if not c:
            label(box,['Elige una animación para configurar el recorte.','Ajusta el borde y conserva los destellos por color.','Cada animación puede tener su propia textura, posición y comando.'][i],'dim',True)
            box.addStretch()
            return
        d=c.data
        c.last_name=d['name']
        self.processbtn.setText(T(('Seguir objeto' if d['track'] else 'Aplicar cuadros guía') if d['mode'] in motors.TRACK else 'Ver original' if d['mode']=='Original' else 'Aplicar recorte'))
        def change(key,value):
            if self.clip is not c or value==d[key]:return
            d[key]=value
            self.dirty()
            if key=='name':
                if d['token']==getattr(c,'last_name',''):
                    try:d['token']=studio.slug(value)
                    except ValueError:pass
                c.last_name=value
                self.refresh()
            if key=='fps':
                self.pause()
                self.draw()
            if key=='track':
                c.mask=False
                self.invalidate()
                QTimer.singleShot(0,lambda:self.tab(0))
            if key in ['mode','device','model','analysis','threshold']:c.mask=False
            if key in ('mode','tool') and self.paint_mode:self.retouch(0)
            if key=='mode':
                d['device']='auto'
                d['tool']='Lazo' if value=='Lazo fijo' else 'Trazo'
            if key in ['analysis','mode','color','model','device','grow','feather','particles','threshold','softness','radius']:
                self.invalidate()
            if key=='mode':
                self.canvas.stroke=[]
                QTimer.singleShot(0,lambda:self.tab(self.page))
            if i==2 and hasattr(self,'bedinfo'):self.bed_info()
        def field(key,text):
            label(box,text,'dim')
            ed=QLineEdit(d[key])
            ed.setMaxLength(64)
            ed.textEdited.connect(lambda v:change(key,v))
            box.addWidget(ed)
        def number(key,title,lo,hi,decimal=False):
            r=row(box)
            label(r,title,'dim')
            r.addStretch()
            spin=QDoubleSpinBox() if decimal else QSpinBox()
            spin.setRange(lo,hi)
            spin.setValue(d[key])
            spin.setFixedWidth(68)
            spin.setButtonSymbols(QAbstractSpinBox.NoButtons)
            spin.valueChanged.connect(lambda v:change(key,v))
            button(r,'−',spin.stepDown,'plain').setFixedWidth(24)
            r.addWidget(spin)
            button(r,'+',spin.stepUp,'plain').setFixedWidth(24)
        def options(key,title,values):
            label(box,title,'dim')
            if d[key] not in values:d[key]=next(iter(values))
            w=combo(box,list(values.values()))
            w.setCurrentIndex(list(values).index(d[key]))
            w.currentIndexChanged.connect(lambda idx:change(key,list(values)[idx]))
        if i==0:
            field('name','Nombre de animación')
            number('fps','FPS de salida',0.1,240,True)
            options('mode','Motor de recorte',motors.MODES)
            if d['mode'] in motors.TRACK:
                options('track','Movimiento',{True:'Seguir objeto',False:'Fijo entre cuadros guía'})
            elif d['mode']=='Color':
                label(box,'Sin seguimiento · La paleta se aplica a todo el clip.','mint',True)
            if d['mode']=='Auto':
                active=motors.choose(d,self.profile,len(c.frames))
                label(box,T('Selección automática')+'  ·  '+(T('Rápido') if active=='Ligero' else active),'mint',True)
            if d['mode'] in motors.TRACK|{'Lazo fijo','Color'}:
                choices={'Trazo':'Trazo interior','Puntos':'Puntos','Lazo':'Contorno cerrado'}
                if d['mode']=='Lazo fijo':choices.pop('Trazo')
                if d['mode'] in ('Color','Ligero','Auto'):choices.pop('Lazo')
                if d['tool'] not in choices:d['tool']=next(iter(choices))
                options('tool','Herramienta',choices)
                if d['mode']!='Color':
                    label(box,'Traza dentro del objeto o marca puntos. El botón derecho resta.' if d['mode']!='Lazo fijo' else 'El recorte permanece fijo hasta otra marca.','dim',True)
                    rr=row(box)
                    button(rr,'Deshacer',lambda:self.undo(False))
                    button(rr,'Limpiar cuadro',lambda:self.undo(True),'plain')
            if d['mode'] in ('Ligero','Auto'):
                number('threshold','Tolerancia',0,255)
                options('analysis','Lado de análisis · Rápido',{384:'384 px · Ahorro',512:'512 px · Equilibrado',768:'768 px · Detalle',0:'Original'})
                if d['mode']=='Ligero':options('device','Aceleración',{'auto':'Automática','cpu':'CPU','opencl':'GPU OpenCL · Prueba'})
                label(box,'Rápido busca zonas conectadas parecidas al trazo. Para objetos complejos usa IA.','dim',True)
            if d['mode'] in ('SAM 2','EdgeTAM','XMem'):
                if d['mode']=='SAM 2':options('model','Modelo',engine.LABELS)
                options('device','Procesador',{'auto':'Automático','cpu':'CPU','cuda':'NVIDIA · CUDA'})
                if d['mode']=='XMem':label(box,'Para iniciar con precisión, dibuja un contorno cerrado.','dim',True)
            if d['mode'] in ('SAM 2','EdgeTAM'):
                r=row(box)
                label(r,'Objeto activo','dim')
                self.obj=QSpinBox()
                self.obj.setRange(1,32)
                self.obj.setValue(getattr(c,'obj',1))
                self.obj.valueChanged.connect(lambda v:setattr(c,'obj',v))
                r.addWidget(self.obj)
                label(box,'Marca el mismo objeto en uno o más cuadros. F5 prueba el cuadro actual.','dim',True)

            elif d['mode']=='Color':
                options('action','Acción',{'Quitar':'Quitar tonos','Conservar':'Conservar tonos'})
                label(box,'Un clic toma un tono. Arrastra para muestrear varios. En Colores puedes revisar las muestras.','dim',True)
                button(box,'Editar paleta',lambda:self.tab(1),'purple')
            elif d['mode']=='Original':label(box,'Exporta directamente los fotogramas con su transparencia original.','dim',True)
        elif i==1:
            if d['mode'] in motors.TRACK:
                options('particles','Recuperar destellos',{'No':'Desactivado','Cerca':'Cerca del objeto','Global':'Toda la escena'})
                number('radius','Radio (px)',0,30)
            label(box,'PALETA DE COLOR','cap')
            if d['mode']=='Original':
                label(box,'Cambia a Color para aplicar la paleta.','dim',True)
                button(box,'Usar método Color',lambda:change('mode','Color'))
            else:
                options('action','Para la próxima muestra',{'Quitar':'Quitar color','Conservar':'Conservar color'})
                buttons=row(box)
                button(buttons,'Cuentagotas',self.sample,'purple')
                button(buttons,'＋ Manual',self.choose_color)
                if not d['palette']:
                    label(box,'Sin muestras. En Color se quita el fondo de referencia.','dim',True)
                for j,(action,rgb) in enumerate(d['palette']):
                    r=row(box,3)
                    hexval='#%02X%02X%02X'%tuple(rgb)
                    chip=button(r,'',lambda j=j:self.choose_color(j))
                    chip.setFixedSize(26,26)
                    chip.setStyleSheet('background:'+hexval+';border:1px solid #7f879d;')
                    label(r,hexval,'dim')
                    button(r,action,lambda j=j:self.flip_color(j),'plain')
                    button(r,'×',lambda j=j:self.remove_color(j),'plain')
                if d['palette']:
                    label(box,'Pulsa el color para editarlo o su acción para invertirla. La última regla tiene prioridad.','dim',True)
                if d['mode']=='Color':
                    label(box,'Solo Conservar aísla los tonos elegidos. Si añades Quitar se parte del original.','dim',True)
                button(box,T('Fondo base')+'  ·  #%02X%02X%02X'%tuple(d['color']),lambda:self.choose_color(-1),'plain')
            number('threshold','Umbral',0,255)
            number('softness','Suavidad',0,255)
            number('grow','Expandir (px)',-15,15)
            number('feather','Difuminar',0,10,True)
            label(box,'Si ya procesaste con SAM 2, puedes aplicar los cambios de borde sin repetir el seguimiento.','dim',True)
            button(box,'Recomponer',lambda:self.process(True))
        else:
            button(box,'Restablecer HUD  ·  100 %',self.fullscreen,'purple')
            options('fit','Encuadre',{False:'Llenar toda la pantalla',True:'Mantener proporción'})
            field('token','Activador del título')
            cb=QCheckBox(T('Prefijo del HUD original'))
            cb.setChecked(d['legacy'])
            cb.toggled.connect(lambda state:change('legacy',state))
            box.addWidget(cb)
            button(box,'Copiar comando',self.copy_command)
            def copy_fn():
                try:key=studio.slug(c.data['name'])
                except ValueError as exc:return self.error(exc)
                QApplication.clipboard().setText('/function ff/'+key)
                self.status.setText(T('Función copiada. Requiere activar el complemento.'))
            button(box,'Copiar función con audio',copy_fn,'plain')
            number('edge','Lado máx.¹',0,4096)
            number('columns','Columnas',1,128)
            number('scale','Escala (%)',1,300)
            number('offset_x','Posición X',-4096,4096)
            number('offset_y','Posición Y',-4096,4096)
            number('layer','Capa',0,500)
            number('cycles','Ciclos totales',1,100)
            self.bedinfo=label(box,'','mint',True)
            self.bed_info()
            label(box,'¹ 0 usa la mayor resolución que cabe, hasta la original. Un ciclo reproduce el clip una sola vez.','dim',True)
        box.addStretch()
    def fullscreen(self):
        self.clip.data.update(scale=100,offset_x=0,offset_y=0,fit=False,edge=0,cycles=1)
        self.dirty()
        self.tab(2)
    def bed_info(self):
        try:
            info,smaller=studio.resolution(self.clip,8192)
            self.bedinfo.setText('Límite 8192 · '+('Reducido' if smaller else 'Original')+'\n'+info)
        except ValueError as exc:self.bedinfo.setText(str(exc))
    def copy_command(self):
        try:QApplication.clipboard().setText(studio.command(self.clip.data))
        except ValueError as e:return self.error(e)
        self.status.setText(T('Comando copiado con el espaciado exacto.'))
    def dirty(self):
        self.modified=True
        self.project.setText((self.path.stem[:17] if self.path else 'Sin guardar')+'  •')
    def refresh(self):
        self.items.blockSignals(True)
        self.items.clear()
        for c in self.clips:
            if not hasattr(c,'icon'):c.icon=QIcon(thumb(c.frames[len(c.frames)//2],(60,50)))
            entry=QListWidgetItem(c.icon,c.data['name']+'\n'+str(len(c.frames))+(' frames' if language.english else ' cuadros'))
            entry.setToolTip(c.data['name'])
            self.items.addItem(entry)
        self.items.setCurrentRow(self.clips.index(self.clip) if self.clip else -1)
        self.items.blockSignals(False)
        self.total.setText(('ANIMATIONS   /   ' if language.english else 'ANIMACIONES   /   ')+str(len(self.clips)))
    def select(self,index):
        self.pause()
        self.paint_mode=0
        self.width_control.setEnabled(False)
        for n,b in enumerate(self.paint_buttons):b.setChecked(n==0)
        self.picking=False
        self.canvas.stroke=[]
        self.clip=self.clips[index] if 0<=index<len(self.clips) else None
        self.refresh()
        self.tab(self.page)
        self.slider.blockSignals(True)
        self.slider.setRange(0,len(self.clip.frames)-1 if self.clip else 0)
        self.slider.setValue(self.clip.index if self.clip else 0)
        self.slider.blockSignals(False)
        self.set_view(2 if self.clip and self.clip.result else 0)
    def remove(self):
        if self.clip and self.ask('¿Quitar esta animación del proyecto?'):
            c=self.clip
            self.clips.remove(c)
            self.select(0)
            shutil.rmtree(c.path,ignore_errors=True)
            self.dirty()
    def ask(self,msg):return QMessageBox.question(self,'FrameForge Studio',T(msg),QMessageBox.Yes|QMessageBox.No,QMessageBox.No)==QMessageBox.Yes
    def error(self,e):
        self.status.setText(T('Revisa los ajustes y vuelve a intentarlo.'))
        QMessageBox.warning(self,'FrameForge Studio',T(str(e))[:900])
    def discard(self):return not self.modified or self.ask('Hay cambios sin guardar. ¿Continuar y descartarlos?')
    def new(self):
        if self.discard():self.replace([],None)
    def replace(self,clips,path):
        for c in self.clips:shutil.rmtree(c.path,ignore_errors=True)
        self.clips=clips
        self.path=path
        self.modified=False
        self.project.setText(path.stem[:17] if path else 'Sin guardar')
        self.select(0)
    def import_pack(self):
        file=QFileDialog.getOpenFileName(self,T('Importar HUD de FrameForge'),'','Resource pack (*.mcpack)')[0]
        if not file:return
        def done(clips):
            start=len(self.clips)
            self.clips.extend(clips)
            self.select(start)
            self.tab(2)
            self.dirty()
        self.job(lambda:studio.import_pack(file,self.base,self.cancel,self.report),done)
    def open_project(self):
        file=QFileDialog.getOpenFileName(self,T('Abrir proyecto'),'','FrameForge (*.ffproj)')[0]
        if file and self.discard():self.job(lambda:studio.load(file,self.base,self.cancel,self.report),lambda result:self.replace(result,Path(file)))
    def save(self,as_new=False):
        if not self.clips:return self.error('Importa una animación primero.')
        path=self.path
        if as_new or not path:
            file=QFileDialog.getSaveFileName(self,T('Guardar proyecto'),'Proyecto.ffproj','FrameForge (*.ffproj)')[0]
            if not file:return
            path=Path(file)
            if path.suffix.lower()!='.ffproj':path=Path(file+'.ffproj')
        def done(_):
            self.path=path
            self.modified=False
            self.project.setText(path.stem[:17])
            self.status.setText('Guardado en '+str(path))
        try:
            for c in self.clips:studio.slug(c.data['name'])
        except ValueError as e:return self.error(e)
        self.job(lambda:studio.save(path,self.clips,self.cancel,self.report),done)
    def dragEnterEvent(self,e):
        if not self.busy and e.mimeData().hasUrls():e.acceptProposedAction()
    def dropEvent(self,e):
        files=[u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()]
        if files and not self.busy:self.add(files[0].lower().endswith('.png'),files)
    def add(self,png=False,files=None):
        if self.busy:return
        if not files:
            files=QFileDialog.getOpenFileNames(self,T('Secuencia PNG' if png else 'Importar video'),'','PNG (*.png)' if png else 'Videos (*.mp4 *.mkv *.mov *.webm *.avi *.m4v *.gif)')[0]
        if not files:return
        if not png and len(files)>1:return self.error('Importa un video a la vez. Para una secuencia selecciona solo PNG.')
        if png:files=sorted(files,key=lambda s:[int(a) if a.isdigit() else a.lower() for a in re.split(r'(\d+)',s)])
        dialog=QDialog(self)
        dialog.setWindowTitle(T('Nueva animación'))
        dialog.setMinimumWidth(375)
        box=layout(dialog,pad=20)
        label(box,'Importar animación','title')
        label(box,Path(files[0]).name[:45],'dim')
        label(box,'Nombre')
        try:stem=studio.slug(Path(files[0]).stem[:48])
        except ValueError:stem='animacion'
        existing={item.data['name'] for item in self.clips}
        suggested=stem
        k=2
        while suggested in existing:
            suggested=f'{stem}_{k}'
            k+=1
        name=QLineEdit(suggested)
        box.addWidget(name)
        label(box,'Fotogramas por segundo')
        fps=combo(box,([] if png else ['Original'])+['20','10','15','24','30','60'])
        label(box,'Ancho máximo')
        width=combo(box,['Original','256','512','720','1080','1920'])
        label(box,'Las secuencias PNG se ordenan por número. Para clips largos, reduce el ancho y los FPS.','dim',True)
        button(box,'Importar',dialog.accept,'primary')
        if not show_dialog(dialog):return
        try:key=studio.slug(name.text())
        except Exception as e:return self.error(e)
        rate=fps.currentText()
        size=0 if width.currentIndex()==0 else int(width.currentText())
        def work():
            path=Path(tempfile.mkdtemp(dir=self.base))
            src=path/'src'
            f=engine.probe(files[0]) if rate=='Original' else float(rate)
            if png:
                src.mkdir()
                frames=[]
                for j,file in enumerate(files):
                    engine.check(self.cancel)
                    with Image.open(file) as im:
                        if j==0:dims=im.size
                        if dims!=im.size:raise ValueError('Todos los PNG deben tener las mismas dimensiones.')
                        image=im.convert('RGBA')
                        if 0<size<im.width:image=image.resize((size,max(1,round(size*im.height/im.width))),Image.Resampling.LANCZOS)
                        frames.append(src/f'{j:06}.png')
                        image.save(frames[-1])
                    self.report((j+1)*100/len(files),'Importando secuencia')
            else:frames=engine.extract(files[0],src,f,size,self.cancel,self.report)
            mode='Original' if png else 'Auto'
            d=studio.fresh(key,f,mode)

            return studio.Clip(path,d,frames)
        def done(c):
            self.clips.append(c)
            self.page=0
            self.select(len(self.clips)-1)
            self.dirty()
        self.job(work,done)
    def pause(self):
        self.stop_audio()
        self.timer.stop()
        self.play.setText(T('▶   Reproducir'))
    def toggle(self):
        if not self.clip:return
        if self.timer.isActive():self.pause()
        else:
            if self.clip.index==len(self.clip.frames)-1:self.seek(0)
            self.play.setText(T('Ⅱ   Pausar'))
            self.start_audio(round(self.clip.index*1000/self.clip.data['fps']))
            self.timer.start(max(1,round(1000/self.clip.data['fps'])))
    def advance(self):
        if self.clip.index+1>=len(self.clip.frames) and not self.loop.isChecked():return self.pause()
        self.seek((self.clip.index+1)%len(self.clip.frames),True)
    def seek(self,pos,playing=False):
        if not self.clip:return
        self.canvas.stroke=[]
        self.clip.index=min(len(self.clip.frames)-1,max(0,pos))
        self.slider.blockSignals(True)
        if self.timer.isActive() and (not playing or self.clip.index==0):self.start_audio(round(self.clip.index*1000/self.clip.data['fps']))
        self.slider.setValue(self.clip.index)
        self.slider.blockSignals(False)
        self.draw()
    def set_view(self,i):
        self.view=i
        for j,b in enumerate(self.views):b.setChecked(i==j)
        self.draw()
        c=self.clip
        if c and self.pending and (c.data['mode']=='Color' or c.mask or ((c.data['mode']=='Lazo fijo' or not c.data['track']) and c.data['marks']) or c.data['marks'].get(c.index)):self.preview()
    def draw(self):
        c=self.clip
        self.strip.update()
        if not c:
            self.canvas.image=None
            self.canvas.update()
            self.note.setText(T('Importa un clip para comenzar.'))
            self.clock.setText(T('00:00.000'))
            self.indexlabel.setText(T('0 / 0'))
            return
        idx=c.index
        sec=idx/c.data['fps']
        self.clock.setText(f'{int(sec//60):02}:{sec%60:06.3f}')
        self.indexlabel.setText(f'{idx+1} / {len(c.frames)}   ·   {c.data["fps"]:g} FPS')
        cache=getattr(self,'original',None)
        if not cache or cache[0]!=c.frames[idx]:
            with Image.open(c.frames[idx]) as file:self.original=(c.frames[idx],file.convert('RGBA'))
        orig=self.original[1]
        ready=c.data['mode']=='Original' or bool(c.result)
        sample=c.preview is not None and c.preview[0]==idx
        self.pending=self.view!=0 and not (ready or sample)
        im=orig
        if self.view and not self.pending:
            if c.result:
                with Image.open(c.result[idx]) as file:im=file.convert('RGBA')
            elif sample:im=c.preview[1]
            im=studio.corrected(c,idx,im)
            if self.view==1:im=Image.composite(Image.blend(orig,Image.new('RGBA',im.size,'#04ffb3'),.48),orig,im.getchannel('A'))
            if self.view==3:im=im.getchannel('A').convert('RGBA')
        msg='Mostrando original · Marca el objeto y pulsa F5' if self.pending else 'Listo para exportar' if ready else 'Prueba de un cuadro' if sample else 'Clic para añadir un tono' if c.data['mode']=='Color' else 'Arrastra para incluir  ·  Derecho para excluir'
        if self.paint_mode and not self.pending:msg='Retoque local · Solo este cuadro · Ctrl+Z para deshacer'
        self.note.setText(f'  {im.width} × {im.height}   /   '+T(msg))
        self.canvas.image=pix(im)
        self.canvas.update()
    def invalidate(self):
        if self.clip.result:
            folder=self.clip.result[0].parent
            if folder.parent==self.clip.path and folder!=self.clip.frames[0].parent:shutil.rmtree(folder,ignore_errors=True)
        self.clip.result=[]
        self.clip.preview=None
        self.dirty()
        self.draw()
    def sample(self):
        self.retouch(0)
        self.pause()
        self.picking=True
        self.set_view(0)
        self.note.setText('Cuentagotas  ·  '+self.clip.data['action']+'  ·  Selecciona un píxel')
    def change_palette(self):
        self.invalidate()
        self.tab(1)
        if self.clip.data['mode']=='Color':self.set_view(2)
    def flip_color(self,j):
        rule=self.clip.data['palette'][j]
        rule[0]='Quitar' if rule[0]=='Conservar' else 'Conservar'
        self.change_palette()
    def remove_color(self,j):
        self.clip.data['palette'].pop(j)
        self.change_palette()
    def choose_color(self,j=None):
        d=self.clip.data
        initial=d['palette'][j][1] if j is not None and j>=0 else d['color']
        color=QColorDialog.getColor(QColor(*initial),self)
        if color.isValid():
            rgb=list(color.getRgb()[:3])
            if j is None:d['palette'].append([d['action'],rgb])
            elif j==-1:d['color']=rgb
            else:d['palette'][j][1]=rgb
            self.change_palette()
    def mark(self,x,y,pos,polygon=None):
        self.pause()
        c=self.clip
        if self.picking or c.data['mode']=='Color':
            colors=motors.swatches(c.frames[c.index],polygon or [(x,y)],c.data['threshold'])
            self.picking=False
            for rgb in colors:
                rule=[c.data['action'],rgb]
                if rule not in c.data['palette']:c.data['palette'].append(rule)
            self.change_palette()
        elif c.data['mode'] in motors.TRACK|{'Lazo fijo'}:
            mark=[getattr(c,'obj',1),x,y,pos]
            if polygon:
                mark.append(polygon)
                if c.data['tool']=='Trazo' and c.data['mode']!='Lazo fijo':mark.append('stroke')
            c.data['marks'].setdefault(c.index,[]).append(mark)
            c.mask=False
            self.invalidate()
    def undo(self,allmarks):
        c=self.clip
        points=c.data['marks'].get(c.index)
        if points:
            points.pop()
            if allmarks or not points:c.data['marks'].pop(c.index)
            c.mask=False
            self.invalidate()
    def preview(self):
        c=self.clip
        if not c:return self.add()
        d=c.data
        if c.result or d['mode']=='Original':return self.set_view(self.view or 2)
        marks=d['marks'].get(c.index,[])
        if d['mode'] in motors.TRACK and c.mask and (c.path/'masks'/f'{c.index:06d}.png').is_file():
            index=c.index
            def render_cached():
                with tempfile.TemporaryDirectory() as folder:
                    root=Path(folder)
                    shutil.copyfile(c.path/'masks'/f'{index:06d}.png',root/'000000.png')
                    engine.render([c.frames[index]],root,root/'out',d,self.cancel,self.report)
                    with Image.open(root/'out'/'000000.png') as image:return image.convert('RGBA')
            def cached_ready(image):
                c.preview=(index,image)
                self.set_view(self.view or 1)
            return self.job(render_cached,cached_ready)
        if d['mode'] in motors.TRACK and not d['track'] and not marks and d['marks']:
            anchor=max((i for i in d['marks'] if i<=c.index),default=min(d['marks']))
            settings=self.resolve(c,True)
            if settings is None:return
            index=c.index
            def held():
                with tempfile.TemporaryDirectory() as temp:
                    root=Path(temp)
                    motors.run([c.frames[anchor]],{0:d['marks'][anchor]},root/'m',settings,self.cancel,self.report)
                    engine.render([c.frames[index]],root/'m',root/'out',settings,self.cancel,self.report)
                    with Image.open(root/'out'/'000000.png') as im:return im.convert('RGBA')
            def held_done(image):
                c.preview=(index,image)
                self.set_view(self.view or 1)
            return self.job(held,held_done)
        if d['mode']=='Lazo fijo' and not marks and d['marks']:
            keys=sorted(d['marks'])
            marks=d['marks'][max((i for i in keys if i<=c.index),default=keys[0])]
        if d['mode'] in motors.TRACK|{'Lazo fijo'} and not any(p[3] for p in marks):return self.error('Marca primero el objeto en este cuadro con clic izquierdo.')
        def done(im):
            c.preview=(c.index,im)
            self.set_view(self.view or 1)
            if not im.getchannel('A').getbbox():self.note.setText(T('Selección vacía. Revisa los puntos o el umbral.'))
        d=self.resolve(c,True)
        if d is None:return
        self.job(lambda:engine.preview_frame(c.frames[c.index],marks,d,d['model'],d['device'],self.cancel,self.report),done)
    def process(self,reuse=False):
        c=self.clip
        if not c:return self.add()
        d=c.data
        if d['mode']=='Original':return self.set_view(2)
        if d['mode'] in motors.TRACK:
            marks=[p for ps in d['marks'].values() for p in ps]
            if not marks or {p[0] for p in marks}!={p[0] for p in marks if p[3]}:return self.error('Pon al menos una marca positiva por objeto.')
            if reuse and not c.mask:return self.error('Primero procesa el seguimiento en esta sesión.')
        if reuse and d['mode']=='Auto':d=dict(d,mode=motors.choose(d,self.profile,len(c.frames)))
        if not reuse:
            d=self.resolve(c,False)
            if d is None:return
        def work():
            masks=c.path/'masks'
            if d['mode']=='Lazo fijo':engine.manual_masks(c.frames,d['marks'],masks,self.cancel,self.report)
            if d['mode'] in motors.TRACK and not reuse:
                c.mask=False
                motors.run(c.frames,d['marks'],masks,d,self.cancel,self.report)
                c.mask=True
            dest=Path(tempfile.mkdtemp(dir=c.path))
            engine.render(c.frames,masks,dest,d,self.cancel,self.report)
            return sorted(dest.glob('*.png'))
        def done(files):
            if c.result and c.result[0].parent!=files[0].parent:shutil.rmtree(c.result[0].parent,ignore_errors=True)
            c.result=files
            c.preview=None
            self.strip.key=None
            self.set_view(2)
            self.dirty()
        self.job(work,done)
    def export(self):
        if not self.clip:return self.error('Importa una animación primero.')
        self.pause()
        dlg=QDialog(self)
        dlg.setWindowTitle(T('Exportar'))
        dlg.setMinimumWidth(486)
        box=layout(dlg,pad=20,gap=10)
        label(box,'Exportar animación','title')
        label(box,'Nombre de salida','dim')
        name=QLineEdit(self.clip.data['name'])
        box.addWidget(name)
        label(box,'Formato','dim')
        formats=['Bedrock','PNG','GIF','WebM','Spritesheet','Minecraft']
        fmt=combo(box,['Minecraft Bedrock  ·  HUD + .mcpack','PNG  ·  Secuencia','GIF  ·  Animación','WebM  ·  VP9 alfa','Spritesheet  ·  PNG + JSON','Minecraft Java  ·  PNG + .mcmeta'])
        scope=combo(box,['Animación seleccionada','Todas las animaciones','Solo muerte · HUD antiguo'])
        audio=QCheckBox()
        box.addWidget(audio)
        qlabel=label(box,'Calidad del spritesheet','cap')
        quality=combo(box,['Ajustar al límite · un PNG','Original 100 % · un PNG automático','Original 100 % · usar mis columnas','Original 100 % · dividir en páginas'])
        qualities=['fit','native','fixed','pages']
        llabel=label(box,'Máximo por lado (px)','dim')
        limit=combo(box,['2048','4096','8192','16384'])
        limit.setCurrentIndex(2)
        columns=QSpinBox()
        columns.setRange(1,128)
        columns.setPrefix(T('Columnas')+'   ')
        columns.setValue(self.clip.data['columns'])
        box.addWidget(columns)
        def configured(c):
            return studio.Clip(c.path,dict(c.data,columns=columns.value()),c.frames,c.result)
        hint=label(box,'','mint',True)
        tip=label(box,'','dim',True)
        def info(*_):
            i=fmt.currentIndex()
            grid=i in (0,4)
            audio.setVisible(i==0 or (i==3 and (self.clip.path/'sound.wav').exists()))
            audio.setText(T('Crear complemento con funciones y audio' if i==0 else 'Incluir sonido en WebM'))
            scope.setVisible(i==0)
            qlabel.setVisible(grid)
            quality.setVisible(grid)
            quality.model().item(3).setEnabled(i==4)
            if i==0 and quality.currentIndex()==3:quality.setCurrentIndex(0)
            q=qualities[quality.currentIndex()]
            columns.setVisible(grid and q in ('fixed','pages'))
            limit.setVisible(grid or i==5)
            llabel.setVisible(grid or i==5)
            cap=int(limit.currentText())
            tip.setText(T(''))
            if grid:
                chosen=self.clips if i==0 and scope.currentIndex()==1 else [self.clip]
                if q=='pages':
                    with Image.open(self.clip.frames[0]) as im:w,h=im.size
                    n=len(self.clip.frames)
                    x=min(columns.value(),cap//w,n)
                    y=cap//h
                    if x*y:
                        hint.setText(f'{(n+x*y-1)//(x*y)} PNG · hasta {x*w} × {min(y,(n+x-1)//x)*h} px · cuadros de {w} × {h} px')
                        tip.setText(T('El archivo JSON indica la página y la posición de cada cuadro.'))
                    else:hint.setText(T('Un solo cuadro supera el límite. Sube el máximo o usa Ajustar.'))
                    return
                try:
                    reports=[studio.resolution(configured(c) if q=='fixed' else c,cap,q) for c in chosen]
                    details='\n'.join(t for t,_ in reports[:3])
                    if len(reports)>3:details+=f'\n+ {len(reports)-3} más'
                    hint.setText(details)
                    if q=='fit':tip.setText(T('Se reducirá la resolución. Usa Original para evitarlo.' if any(r for _,r in reports) else 'Cabe sin reducir. PNG conserva todos los píxeles.'))
                    else:tip.setText(T('El límite sirve de referencia. El PNG puede superarlo. Algunas GPU o juegos no podrán abrir texturas muy grandes.'))
                except ValueError as e:hint.setText(str(e))
            else:hint.setText(T(['','Un PNG por cuadro, numerado en orden.','GIF utiliza transparencia binaria.','Video con transparencia y sonido opcional.','','Textura vertical. Minecraft admite hasta 20 cuadros por segundo.'][i]))
        columns.valueChanged.connect(info)
        for ctrl in [scope,limit,fmt,quality]:ctrl.currentIndexChanged.connect(info)
        info()
        button(box,'Elegir carpeta y exportar…',dlg.accept,'primary')
        if not show_dialog(dlg):return
        kind=formats[fmt.currentIndex()]
        clips=[self.clip]
        q=qualities[quality.currentIndex()] if kind in ('Bedrock','Spritesheet') else 'pages'
        if kind=='Bedrock':
            if scope.currentIndex()==2:
                c=self.clip
                clips=[studio.Clip(c.path,dict(c.data,name='muerte',token='muerte',legacy=True),c.frames,c.result)]
            elif scope.currentIndex()==1:clips=list(self.clips)
        if kind in ('Bedrock','Spritesheet') and q in ('fixed','pages'):clips=[configured(c) for c in clips]
        cap=int(limit.currentText())
        try:
            for c in clips:c.output
            if kind in ('Bedrock','Spritesheet') and q!='pages':
                warnings=[]
                for c in clips:
                    text,reduced=studio.resolution(c,cap,q)
                    w,h,x,y=studio.grid(c,cap,q)
                    if reduced:warnings.append(text+' · Resolución reducida')
                    elif max(w*x,h*y)>cap or w*h*x*y>67108864:
                        warnings.append(text+f' · En memoria ocupa ~{w*h*x*y*4/1048576:.0f} MiB sin comprimir.')
                if warnings and not self.ask('Revisa el tamaño. Una textura grande puede no abrir en el juego o en tu GPU.\n\n'+'\n'.join(warnings[:4])+'\n¿Continuar?'):return
        except ValueError as e:return self.error(e)
        if kind=='Minecraft' and self.clip.data['fps']>20 and not self.ask('Se reproducirá más lento a 20 FPS. ¿Continuar?'):return
        parent=QFileDialog.getExistingDirectory(self,T('Destino'))
        if not parent:return
        text=name.text()
        cap=int(limit.currentText())
        def done(path):
            self.status.setText(T('Exportado en')+' '+str(path))
            if self.ask('Exportación terminada. ¿Abrir la carpeta?'):QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))
        use_audio=audio.isChecked() and kind in ('WebM','Bedrock')
        if use_audio and kind=='Bedrock' and not any((c.path/'sound.wav').exists() for c in clips):
            if not self.ask('No hay audio. ¿Crear el complemento solo con funciones visuales?'):return
        self.job(lambda:studio.export(clips,parent,text,kind,cap,self.cancel,self.report,q,use_audio),done)
    def report(self,n,msg):self.queue.put(('progress',n,msg))
    def job(self,fn,done,canstop=True):
        if self.busy:return
        self.pause()
        self.busy=True
        self.cancel.clear()
        if getattr(self,'tour',None):self.end_tour()
        self.workspace.setEnabled(False)
        self.status.setText(T('Preparando…'))
        self.progress.setValue(0)
        self.stop.setVisible(canstop)
        def worker():
            try:self.queue.put(('done',done,fn()))
            except Exception as e:
                traceback.print_exc(file=stream)
                self.queue.put(('error',None,e))
        threading.Thread(target=worker,daemon=True).start()
    def poll(self):
        for _ in range(100):
            try:event,a,b=self.queue.get_nowait()
            except queue.Empty:return
            if event=='progress':
                self.status.setText(b)
                self.progress.setValue(int(a))
            elif event=='check':
                if self.busy or QApplication.activeModalWidget() or self.timer.isActive():
                    QTimer.singleShot(650,lambda a=a,b=b:self.queue.put(('check',a,b)))
                else:self.checked(a,b)
            else:
                self.workspace.setEnabled(True)
                self.stop.hide()
                self.busy=False
                self.progress.setValue(100 if event=='done' else 0)
                if event=='done':
                    self.status.setText(T('Listo'))
                    a(b)
                elif isinstance(b,engine.Cancelled):self.status.setText(T('Operación cancelada.'))
                else:self.error(b)
    def check(self,auto=False):
        if self.checking:return
        self.checking=True
        self.updatebutton.setText(T('Buscando…'))
        def worker():
            try:result=updater.check()
            except Exception as e:result=e
            self.queue.put(('check',auto,result))
        threading.Thread(target=worker,daemon=True).start()
    def checked(self,auto,info):
        self.checking=False
        self.updatebutton.setText(T('Actualizaciones'))
        if isinstance(info,Exception):
            self.updatebutton.setText(T('Reintentar búsqueda'))
            if not auto:self.error(info)
            return
        if auto and not updater.should_notify(info):return
        available=info['available']
        dlg=QDialog(self)
        dlg.setWindowTitle(T('Actualizaciones'))
        dlg.resize(510,440)
        box=layout(dlg,pad=22)
        label(box,'FRAMEFORGE STUDIO   /   '+updater.VERSION,'mint')
        label(box,T('Disponible')+' '+info['latest'] if available else 'Estás al día','title')
        notes=QTextEdit()
        notes.setReadOnly(True)
        notes.setPlainText(info['notes'] if available else (ROOT/'NOTES.txt').read_text('utf-8'))
        box.addWidget(notes)
        if available:
            button(box,'Instalar ahora',dlg.accept,'primary')
            r=row(box)
            button(r,'Recordar más tarde',lambda:dlg.done(2))
            button(r,'Saltar actualización',lambda:dlg.done(3),'plain')
        else:button(box,'Cerrar',dlg.reject)
        action=show_dialog(dlg)
        if not available:return
        if action==1 and self.discard():self.job(lambda:updater.prepare(info),lambda path:self.launch(path,False),False)
        elif action in (2,3):
            try:updater.save_skip(info['latest'] if action==3 else '')
            except OSError as e:self.error(e)
    def switch(self):
        if self.ask('El editor se cerrará para cambiar el motor. ¿Continuar?') and self.discard():self.launch(ROOT,True)
    def launch(self,path,change):
        try:updater.launch(path,change)
        except Exception as e:return self.error(e)
        self.modified=False
        self.close()
    def closeEvent(self,e):
        self.stop_audio()
        if self.busy:
            self.status.setText(T('Espera a que termine la operación o pulsa Cancelar.'))
            e.ignore()
        elif not self.discard():e.ignore()
        else:
            self.pause()
            self.pulse.stop()
            self.work.cleanup()
            e.accept()

def application():
    if sys.platform=='win32':
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('JosueTwT.FrameForge.Studio')
    app=QApplication.instance() or QApplication(sys.argv)
    app.setStyle('Fusion')
    app.setStyleSheet(STYLE)
    app.setWindowIcon(QIcon(str(ROOT/'FrameForge.ico')))
    return app

if __name__=='__main__':
    app=application()
    if '--models' in sys.argv:
        prepare_models(app)
        sys.exit(0)
    win=Editor()
    win.showMaximized()
    sys.exit(show_dialog(app))
