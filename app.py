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
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, colorchooser
from pathlib import Path
import tempfile, threading, queue, traceback, time, shutil
from PIL import Image, ImageTk, ImageDraw
import engine
import importlib.util, json
import updater

BG="#0c111b"; PANEL="#151e2c"; FG="#edf2fb"; MUTED="#91a0b8"; ACCENT="#70e0c2"

class App:
    def __init__(self, root, startup=True):
        self.root=root; root.title("FrameForge Studio • Video a transparencia"); root.geometry(f"{min(1280,root.winfo_screenwidth()-30)}x{min(860,root.winfo_screenheight()-90)}"); root.minsize(900,580)
        root.configure(bg=BG)
        icon_path=Path(__file__).resolve().parent/"FrameForge.ico"
        if icon_path.exists():
            try: root.iconbitmap(str(icon_path))
            except Exception: pass
        self.style=ttk.Style(root); self.style.theme_use("clam")
        self.style.configure(".",background=PANEL,foreground=FG,fieldbackground="#252e40",bordercolor="#354052",font=("Segoe UI",10))
        self.style.configure("TButton",padding=6); self.style.map("TButton",background=[("active","#35465d"),("disabled","#202735")])
        self.style.configure("Accent.TButton",background="#167e70",foreground="white",padding=8)
        self.style.configure("TProgressbar",background=ACCENT,troughcolor=BG)
        self.style.configure("TCombobox",selectbackground="#252e40",selectforeground=FG)
        self.checking=False
        self.updating=False
        self.style.configure("TButton",borderwidth=0,background="#263349",padding=(9,8))
        self.style.configure("Accent.TButton",background=ACCENT,foreground="#092323",font=("Segoe UI",10,"bold"))
        self.style.map("Accent.TButton",background=[("disabled","#273446"),("active","#a1f5db")],foreground=[("disabled",MUTED)])
        self.style.configure("View.TButton",width=0,background=PANEL,foreground=MUTED,padding=(4,7))
        self.style.map("View.TButton",background=[("selected","#164d48"),("active","#253448")],foreground=[("selected",ACCENT),("active",FG)])
        self.style.map("TCombobox",fieldbackground=[("readonly","#243046")],foreground=[("readonly",FG)])
        root.option_add("*TCombobox*Listbox.background","#243046")
        root.option_add("*TCombobox*Listbox.foreground",FG)
        root.option_add("*TCombobox*Listbox.selectBackground","#176659")
        self.work=tempfile.TemporaryDirectory(prefix="FrameForge_"); self.base=Path(self.work.name)
        self.frames=[]; self.result=[]; self.prompts={}; self.index=0; self.fps=30.; self.busy=False
        self.mask_valid=False; self.use_color_picker=False; self.bgcolor=(0,0,0); self.playing=False; self.cancel=threading.Event(); self.q=queue.Queue()
        self.preview=None; self.rev=0; self.render_rev=-1; self.display=None; self.image_box=None
        self.fpsvar=tk.StringVar(value="Original"); self.widthvar=tk.StringVar(value="0"); self.mode=tk.StringVar(value="SAM 2" if importlib.util.find_spec("sam2") else "Color")
        self.model=tk.StringVar(value=engine.LABELS["tiny"]); self.device=tk.StringVar(value="Automático"); self.obj=tk.IntVar(value=1)
        try:
            profile=json.loads((updater.ROOT/"install-profile.json").read_text(encoding="utf-8-sig"))["mode"]
            if profile=="CPU": self.device.set("CPU (sin CUDA)")
            if profile=="GPU": self.device.set("NVIDIA (CUDA)")
            if profile=="Color": self.mode.set("Color")
        except (OSError,ValueError,KeyError): pass
        self.view=tk.StringVar(value="Original"); self.particles=tk.StringVar(value="No"); self.threshold=tk.IntVar(value=22); self.softness=tk.IntVar(value=24)
        self.radius=tk.IntVar(value=10); self.grow=tk.IntVar(value=0); self.feather=tk.DoubleVar(value=0)
        self.kind=tk.StringVar(value="PNG"); self.cols=tk.IntVar(value=8); self.limit=tk.IntVar(value=4096)
        self.status=tk.StringVar(value="Importa un video para comenzar."); self.filename=tk.StringVar(value="Sin video")
        self.frame_label=tk.StringVar(value="—"); self.prompt_label=tk.StringVar(value="0 marcas"); self.buttons=[]
        header=tk.Frame(root,bg=BG); header.pack(fill="x",padx=22,pady=(16,12))
        brand=tk.Frame(header,bg=BG); brand.pack(side="left")
        mark=tk.Canvas(brand,width=38,height=38,bg=BG,highlightthickness=0); mark.pack(side="left",padx=(0,10))
        mark.create_oval(2,2,36,36,fill="#173c3b",outline="#70e0c2",width=2)
        mark.create_text(19,19,text="F",fill="#a9ffea",font=("Segoe UI",19,"bold"))
        tk.Label(brand,text="FrameForge",font=("Segoe UI",23,"bold"),bg=BG,fg=FG).pack(side="left")
        tk.Label(brand,text="  STUDIO",font=("Segoe UI",9,"bold"),bg=BG,fg=MUTED).pack(side="left",padx=(10,0),pady=(9,0))
        self.update_button=ttk.Button(header,text="Buscar actualizaciones",command=self.check_updates)
        self.update_button.pack(side="right",ipadx=8,ipady=4)
        tk.Label(header,text="v"+updater.VERSION,font=("Segoe UI",9),bg=BG,fg=MUTED).pack(side="right",padx=12)
        body=tk.Frame(root,bg=BG); body.pack(fill="both",expand=True,padx=16,pady=(0,8))
        sidebar=tk.Frame(body,bg=PANEL,width=max(310,min(410,round(root.winfo_fpixels("1i")*3.28)))); sidebar.pack(side="left",fill="y",padx=(0,12)); sidebar.pack_propagate(False)
        sc=tk.Canvas(sidebar,bg=PANEL,highlightthickness=0); scroll=ttk.Scrollbar(sidebar,orient="vertical",command=sc.yview)
        scroll.pack(side="right",fill="y"); sc.pack(side="left",fill="both",expand=True); sc.configure(yscrollcommand=scroll.set)
        controls=ttk.Frame(sc,padding=12); window=sc.create_window(0,0,window=controls,anchor="nw")
        controls.bind("<Configure>",lambda e:sc.configure(scrollregion=sc.bbox("all"))); sc.bind("<Configure>",lambda e:sc.itemconfigure(window,width=e.width))
        tabs=ttk.Notebook(controls); tabs.pack(fill="both",expand=True)
        self.style.configure("TNotebook.Tab",padding=(5,8))
        self.style.map("TNotebook.Tab",background=[("selected","#176659")],foreground=[("selected","white")])
        self.style.map("TRadiobutton",background=[("selected","#176659")],foreground=[("selected","white")])
        def section(s):
            nonlocal controls
            controls=ttk.Frame(tabs,padding=(8,14))
            tabs.add(controls,text=s)

        def combo(label,var,values):
            ttk.Label(controls,text=label).pack(anchor="w")
            c=ttk.Combobox(controls,textvariable=var,values=values,state="readonly"); c.pack(fill="x",pady=(2,7)); return c
        def spin(label,var,lo,hi,inc=1):
            row=ttk.Frame(controls); row.pack(fill="x",pady=3); ttk.Label(row,text=label).pack(side="left")
            ttk.Spinbox(row,from_=lo,to=hi,increment=inc,textvariable=var,width=7).pack(side="right")
        def btn(label,cmd,accent=False):
            b=ttk.Button(controls,text=label,command=cmd,style="Accent.TButton" if accent else "TButton"); b.pack(fill="x",pady=3); self.buttons.append(b); return b
        section("Video")
        combo("Fotogramas por segundo",self.fpsvar,["Original","10","15","20","24","30","60"])
        combo("Ancho máximo (0 = original)",self.widthvar,["0","256","512","720","1080","1920"])
        btn("Abrir video…",self.open_video,True)
        ttk.Label(controls,textvariable=self.filename,wraplength=265,foreground=MUTED).pack(anchor="w",pady=3)
        ttk.Label(controls,text="Elige los FPS y el ancho antes de abrir el video. Usa 0 para conservar el ancho original.",wraplength=245,foreground=MUTED).pack(pady=10)
        section("Objeto")
        self.object_tab=controls; self.tabs=tabs
        combo("Método",self.mode,["SAM 2","Color"])
        model_combo=combo("Modelo SAM 2",self.model,list(engine.LABELS.values()))
        device_combo=combo("Dispositivo",self.device,["Automático","NVIDIA (CUDA)","CPU (sin CUDA)"])
        btn("Cambiar motor…",self.change_engine)
        self.guide=tk.StringVar()
        ttk.Label(controls,textvariable=self.guide,foreground=ACCENT,wraplength=245).pack(anchor="w",pady=8)
        def guide(*args):
            self.use_color_picker=False
            for widget in (model_combo,device_combo):
                widget.configure(state="readonly" if self.mode.get()=="SAM 2" else "disabled")
            self.guide.set("Haz clic en el fondo para quitar ese color. Ajusta el umbral en Bordes." if self.mode.get()=="Color" else "Marca lo que quieres conservar y pulsa F5. CPU funciona sin NVIDIA.")
        object_parent=controls
        controls=ttk.Frame(object_parent)
        sam_controls=controls
        spin("ID de objeto",self.obj,1,32)
        ttk.Label(controls,text="Clic izquierdo: conservar\nClic derecho: excluir\nCambia de ID para otro objeto.",foreground=MUTED).pack(anchor="w",pady=4)
        ttk.Label(controls,textvariable=self.prompt_label).pack(anchor="w")
        btn("Deshacer marca del fotograma",self.undo)
        btn("Borrar todas las marcas",self.clear_prompts)
        def show_method(*args):
            guide()
            if self.mode.get()=="Color":sam_controls.pack_forget()
            else:sam_controls.pack(fill="x")
        show_method()
        self.mode.trace_add("write",show_method)
        section("Bordes")
        combo("Añadir partículas por color",self.particles,["No","Cerca","Global"])
        btn("Elegir color de fondo…",self.pick_color)
        btn("Tomar color del video",self.sample_color)
        self.colorlabel=ttk.Label(controls,text="Fondo: #000000"); self.colorlabel.pack(anchor="w")
        spin("Umbral de color",self.threshold,0,255)
        spin("Suavidad de color",self.softness,0,255)
        spin("Radio cercano (px)",self.radius,0,30)
        spin("Expandir / erosionar (px)",self.grow,-15,15)
        spin("Suavizado de borde",self.feather,0,10,.5)

        btn("Recomponer sin repetir SAM 2",self.recompose)
        section("Salida")
        self.output_tab=controls
        combo("Formato",self.kind,["PNG","GIF","WebM","Spritesheet","Minecraft"])
        spin("Columnas del atlas",self.cols,1,32)
        combo("Límite de textura (px)",self.limit,[2048,4096,8192,16384])
        btn("Exportar…",self.export,True)
        hints={"PNG":"Un PNG transparente por fotograma.","GIF":"Animación en bucle con transparencia binaria.","WebM":"Video VP9 con canal alfa, sin audio.","Spritesheet":"Atlas por páginas y posiciones en JSON.","Minecraft":"Textura vertical con .mcmeta. Se añade margen transparente hasta formar cuadros. Usa hasta 20 FPS para conservar el ritmo."}
        hint=tk.StringVar(value=hints["PNG"])
        self.kind.trace_add("write",lambda *_:hint.set(hints[self.kind.get()]))
        ttk.Label(controls,textvariable=hint,foreground=MUTED,wraplength=235).pack(anchor="w",pady=10)
        main=tk.Frame(body,bg=BG); main.pack(side="left",fill="both",expand=True)
        toolbar=ttk.Frame(main,padding=8); toolbar.pack(fill="x")
        self.views={}
        for label in ("Original","Selección","Transparencia","Máscara"):
            b=ttk.Button(toolbar,text=label,style="View.TButton",command=lambda v=label:self.choose_view(v))
            b.pack(side="left",expand=True,fill="x",padx=2)
            self.views[label]=b
        actions=ttk.Frame(main,padding=7);actions.pack(fill="x")
        for label,callback in [("Ver selección  ·  F5",self.preview_frame),("Procesar video",self.process),("Exportar…",self.open_output)]:
            b=ttk.Button(actions,text=label,command=callback,style="Accent.TButton" if callback==self.preview_frame else "TButton")
            b.pack(side="left",padx=3);self.buttons.append(b)
        self.indicator=tk.StringVar(value="Sin recorte")
        
        root.bind("<F5>",lambda e:self.preview_frame())
        tabs.bind("<<NotebookTabChanged>>",lambda e:sc.yview_moveto(0))
        root.bind("<MouseWheel>",lambda e:sc.yview_scroll(-int(e.delta/120),"units") if e.x_root<sidebar.winfo_rootx()+sidebar.winfo_width() else None)
        info=ttk.Frame(main,padding=(10,5))
        info.pack(fill="x")
        ttk.Label(info,textvariable=self.indicator,foreground=ACCENT).pack(side="left")
        ttk.Label(info,textvariable=self.frame_label,foreground=MUTED).pack(side="right")
        self.canvas=tk.Canvas(main,bg="#0b0f17",highlightthickness=0); self.canvas.pack(fill="both",expand=True)
        self.canvas.bind("<Configure>",lambda e:self.draw()); self.canvas.bind("<Button-1>",lambda e:self.mark(e,1)); self.canvas.bind("<Button-3>",lambda e:self.mark(e,0))
        self.strip=tk.Canvas(main,height=52,bg=BG,highlightthickness=0,cursor="hand2")
        self.strip.pack(side="bottom",fill="x",pady=(4,0))
        self.strip.bind("<Configure>",lambda e:self.filmstrip())
        self.strip.bind("<Button-1>",self.seek_thumb)
        self.thumb_key=None
        timeline=ttk.Frame(main,padding=8); timeline.pack(fill="x",side="bottom")
        self.playbtn=ttk.Button(timeline,text="Ver",width=5,command=self.toggle_play); self.playbtn.pack(side="left")
        ttk.Button(timeline,text="-1",width=3,command=lambda:self.go(self.index-1)).pack(side="left")
        ttk.Button(timeline,text="+1",width=3,command=lambda:self.go(self.index+1)).pack(side="left")
        self.slider=ttk.Scale(timeline,from_=0,to=1,command=self.scrub); self.slider.pack(side="left",fill="x",expand=True,padx=8)
        footer=ttk.Frame(root,padding=8); footer.pack(fill="x",padx=16,pady=(0,10))
        ttk.Label(footer,textvariable=self.status,wraplength=680).pack(side="left",fill="x",expand=True)
        self.progress=ttk.Progressbar(footer,length=155,maximum=100); self.progress.pack(side="left",padx=10)
        self.cancelbtn=ttk.Button(footer,text="Cancelar",command=self.cancel.set,state="disabled"); self.cancelbtn.pack(side="right")
        for var in (self.mode,self.device,self.model,self.grow,self.feather,self.threshold,self.softness,self.radius,self.particles):
            var.trace_add("write",lambda *a:self.dirty())
        for var in (self.device,self.model):
            var.trace_add("write",lambda *a:setattr(self,"mask_valid",False))
        root.protocol("WM_DELETE_WINDOW",self.close); self.poll_id=root.after(80,self.poll); self.draw()
        if startup: root.after(400,lambda:self.check_updates(True))

    def filmstrip(self):
        if not self.frames:return
        c=self.strip
        w=max(1,c.winfo_width())
        count=min(12,len(self.frames),max(1,w//80))
        key=(self.frames[0],w,count)
        step=w/count
        if key!=self.thumb_key:
            c.delete("all")
            self.thumbs=[]
            self.indices=[round(i*(len(self.frames)-1)/max(1,count-1)) for i in range(count)]
            for i,idx in enumerate(self.indices):
                with Image.open(self.frames[idx]) as im:
                    im.thumbnail((max(1,int(step)-6),46))
                    photo=ImageTk.PhotoImage(im)
                self.thumbs.append(photo)
                c.create_image(step*(i+.5),26,image=photo)
            self.thumb_key=key
        c.delete("position")
        x=min(range(count),key=lambda i:abs(self.indices[i]-self.index))*step
        c.create_rectangle(x+2,1,x+step-2,50,outline=ACCENT,width=2,tags="position")

    def seek_thumb(self,e):
        if self.frames and not self.busy:
            self.go(self.indices[min(len(self.indices)-1,int(e.x*len(self.indices)/max(1,self.strip.winfo_width())))])

    def choose_view(self,name):
        self.view.set(name)
        self.draw()
        if name=="Original" or not self.frames or self.busy:return
        if self.result and self.render_rev==self.rev:return
        if self.preview and self.preview[0]==self.index:return
        if self.mode.get()=="SAM 2" and not self.prompts.get(self.index):
            self.status.set("Marca el objeto con clic izquierdo y pulsa F5 para ver el recorte.")
            return
        self.preview_frame()

    def parameters(self):
        device={"NVIDIA (CUDA)":"cuda","CPU (sin CUDA)":"cpu"}.get(self.device.get(),"auto")
        return engine.model_id(self.model.get()),device

    def dirty(self):
        self.rev+=1;self.preview=None
        if self.frames:
            self.draw()
            self.status.set("Cambios pendientes · F5 para revisar este fotograma.")
    def preview_frame(self):
        if self.busy or getattr(self,"updating",False):return
        if not self.frames:
            self.status.set("Abre un video primero.");return
        if self.result and self.render_rev==self.rev:
            if self.view.get()=="Original":self.view.set("Selección")
            self.draw()
            self.status.set("Estás revisando el resultado completo.")
            return
        try: opts=self.settings()
        except Exception as exc:messagebox.showerror("Ajustes",str(exc));return
        idx=self.index;rev=self.rev;frame=self.frames[idx]
        marks=list(self.prompts.get(idx,[]))
        if opts["mode"]=="SAM 2" and (not marks or {m[0] for m in marks}!={m[0] for m in marks if m[3]}):
            self.draw()
            messagebox.showinfo("Selección","En este fotograma, haz clic izquierdo dentro de cada objeto marcado. El clic derecho excluye fondo.");return
        model,device=self.parameters()
        if self.view.get()=="Original": self.view.set("Selección")
        self.draw()
        self.status.set("Calculando la selección de un fotograma…")
        def work():
            return engine.preview_frame(frame,marks,opts,model,device,self.cancel,self.report)
        def done(image):
            if rev!=self.rev:
                self.status.set("Cambiaste los ajustes. Pulsa F5 de nuevo.");return
            self.preview=(idx,image);self.use_color_picker=False
            if self.index!=idx:
                self.status.set(f"Prueba lista en el fotograma {idx+1}.")
                return
            self.draw()
            self.status.set("Prueba lista. Alterna las vistas para revisar los bordes." if image.getchannel("A").getbbox() else "Selección vacía. Revisa las marcas o el umbral.")
        self.job(work,done)
    def change_engine(self):
        if self.busy or getattr(self,"updating",False): return
        if messagebox.askyesno("Motores de procesamiento","Se cerrará FrameForge para cambiar sus dependencias. Exporta primero cualquier trabajo que quieras guardar. ¿Continuar?"):
            try:
                updater.launch(updater.ROOT,change=True)
                self.close()
            except OSError as exc: messagebox.showerror("Configuración",str(exc))
    def check_updates(self, automatic=False):
        if self.checking or self.updating:return
        self.checking=True
        self.update_button.configure(state="disabled",text="Comprobando…")
        def worker():
            try:
                info=updater.check()
                self.q.put(("update",info,automatic))
            except Exception as exc:
                self.q.put(("network",str(exc),automatic))
        threading.Thread(target=worker,daemon=True).start()

    def _reset_check(self):
        self.checking=False
        self.update_button.configure(state="normal",text="Buscar actualizaciones")

    def _update_result(self,info,automatic):
        if not updater.should_notify(info,automatic):
            self._reset_check()
            if not automatic:
                messagebox.showinfo("FrameForge Studio",f"Ya tienes la versión {info['current']}.")
            return
        if self.busy or self.root.grab_current() is not None or self.playing:
            self.root.after(600,lambda:self._update_result(info,automatic))
            return
        self._reset_check()
        dialog=tk.Toplevel(self.root)
        dialog.title("Actualización disponible")
        dialog.configure(bg=PANEL)
        dialog.transient(self.root)
        dialog.resizable(False,False)
        box=ttk.Frame(dialog,padding=24)
        box.pack(fill="both",expand=True)
        def line(text,size=10,color=FG):
            ttk.Label(box,text=text,font=("Segoe UI",size,"bold" if size>11 else "normal"),
                      foreground=color,wraplength=470,justify="left").pack(anchor="w",pady=5)
        line("FRAMEFORGE STUDIO   /   ACTUALIZACIONES",9,ACCENT)
        line("Versión "+info["latest"]+" disponible",18)
        line(info["notes"][:500])
        line("Versión instalada "+updater.VERSION+" · El programa se reiniciará al instalar.",10,MUTED)
        line("Puedes posponer el aviso hasta el próximo inicio o saltar solo esta versión.",10,MUTED)
        def choose(action):
            if action=="install" and self.frames and not messagebox.askokcancel(
                "Trabajo en curso","Se perderán los cambios sin exportar. ¿Cerrar el proyecto e instalar?",parent=dialog):return
            if action!="install":
                try: updater.save_skip(info["latest"] if action=="skip" else "")
                except OSError as exc:
                    messagebox.showerror("Preferencias",str(exc),parent=dialog)
                    return
            dialog.destroy()
            if action=="install":
                self.status.set("Descargando y verificando la actualización…")
                self.job(lambda:updater.prepare(info),self._update_ready)
                self.updating=True
                self.update_button.configure(state="disabled",text="Descargando…")
                self.cancelbtn.configure(state="disabled")
        for label,action in [("Instalar ahora","install"),("Recordar más tarde","later"),("Saltar actualización","skip")]:
            ttk.Button(box,text=label,style="Accent.TButton" if action=="install" else "TButton",
                       command=lambda a=action:choose(a)).pack(fill="x",pady=4)
        dialog.bind("<Escape>",lambda e:dialog.destroy())
        dialog.update_idletasks()
        x=self.root.winfo_rootx()+(self.root.winfo_width()-dialog.winfo_width())//2
        y=self.root.winfo_rooty()+(self.root.winfo_height()-dialog.winfo_height())//2
        dialog.geometry(f"+{max(0,x)}+{max(0,y)}")
        dialog.grab_set()

    def _update_ready(self,source):
        try: updater.launch(source)
        except OSError as exc:
            self.status.set("No se pudo iniciar el instalador.")
            messagebox.showerror("Actualización",str(exc))
            return
        self.close()
    def close(self):
        if getattr(self,"updating",False):
            messagebox.showinfo("Actualización","Espera a que termine la descarga."); return
        if self.busy:
            self.cancel.set(); messagebox.showinfo("Proceso activo","Se solicitó cancelar. Cierra cuando termine."); return
        self.closed=True
        if hasattr(self,"poll_id"):self.root.after_cancel(self.poll_id)
        self.work.cleanup()
        self.root.destroy()
    def report(self,n,msg): self.q.put(("progress",n,msg))
    def job(self,fn,done):
        if self.busy or getattr(self,"updating",False):return
        self.playing=False; self.playbtn.configure(text="Ver"); self.busy=True; self.cancel.clear()
        for b in self.buttons:b.configure(state="disabled")
        self.cancelbtn.configure(state="normal"); self.progress["value"]=0
        def worker():
            try: self.q.put(("done",done,fn()))
            except engine.Cancelled as e:self.q.put(("error",str(e),False))
            except Exception as e:
                traceback.print_exc(file=stream);stream.flush();self.q.put(("error",str(e)+"\n\nRegistro: "+str(LOG),True))
        threading.Thread(target=worker,daemon=True).start()
    def poll(self):
        try:
            while True:
                event=self.q.get_nowait()
                if event[0]=="progress": self.progress["value"]=max(0,min(100,event[1])); self.status.set(event[2]); continue
                if event[0]=="update":
                    self._update_result(event[1],event[2])
                    continue
                if event[0]=="network":
                    self._reset_check()
                    if event[2]:
                        self.update_button.configure(text="Reintentar búsqueda")
                        print(event[1],file=stream)
                    else: messagebox.showerror("No se pudo comprobar la versión",event[1])
                    continue
                if self.updating:
                    self.updating=False
                    self._reset_check()
                self.busy=False
                for b in self.buttons:b.configure(state="normal")
                self.cancelbtn.configure(state="disabled")
                if event[0]=="done": event[1](event[2])
                else:
                    self.status.set(event[1].splitlines()[0][:110] if event[1] else "Error al procesar.")
                    if event[2]: messagebox.showerror("Error",event[1])
        except queue.Empty: pass
        if not getattr(self,"closed",False):self.poll_id=self.root.after(80,self.poll)
    def open_video(self):
        path=filedialog.askopenfilename(filetypes=[("Videos","*.mp4 *.mov *.mkv *.webm *.avi *.m4v"),("Todos","*.*")])
        if not path:return
        requested=self.fpsvar.get(); width=int(self.widthvar.get())
        target=Path(tempfile.mkdtemp(prefix="clip_",dir=self.base))
        def fn():
            fps=engine.probe(path) if requested=="Original" else float(requested)
            frames=engine.extract(path,target/"frames",fps,width,self.cancel,self.report)
            return target,frames,fps
        def done(data):
            if hasattr(self,"clip"):shutil.rmtree(self.clip,ignore_errors=True)
            self.tabs.select(self.object_tab); self.preview=None;self.use_color_picker=False;self.rev+=1;self.clip,self.frames,self.fps=data; self.result=[]; self.prompts={}; self.mask_valid=False
            self.filename.set(Path(path).name); self.slider.configure(to=max(0,len(self.frames)-1)); self.view.set("Original")
            self.go(0); self.count(); self.status.set(f"{len(self.frames)} fotogramas · {self.fps:g} FPS")
        self.status.set("Abriendo video…")
        self.job(fn,done)
    def go(self,i):
        if not self.frames:return
        self.index=max(0,min(len(self.frames)-1,int(i))); self.slider.set(self.index); self.count(); self.draw()
    def scrub(self,v):
        if self.frames:
            i=min(len(self.frames)-1,max(0,round(float(v))))
            if i!=self.index:self.index=i; self.count(); self.draw()
    def toggle_play(self):
        if self.busy or not self.frames:return
        self.playing=not self.playing; self.playbtn.configure(text="Pausa" if self.playing else "Ver")
        if getattr(self,"play_timer",None):self.root.after_cancel(self.play_timer)
        if self.playing:self.tick()
    def tick(self):
        if not self.playing:return
        start=time.monotonic(); self.go((self.index+1)%len(self.frames))
        self.play_timer=self.root.after(max(1,round(1000/self.fps-(time.monotonic()-start)*1000)),self.tick)
    def draw(self):
        c=self.canvas;c.delete("all"); cw=max(c.winfo_width(),2); ch=max(c.winfo_height(),2)
        for label,b in self.views.items(): b.state(["selected" if self.view.get()==label else "!selected"])
        if not self.frames:
            c.create_text(cw/2,ch/2-32,text="Recorta tu primer video",fill=FG,font=("Segoe UI",18,"bold"))
            c.create_text(cw/2,ch/2+3,text="Importa un clip, marca el objeto y comprueba el resultado.",width=max(10,cw-30),justify="center",fill=MUTED,font=("Segoe UI",10))
            c.create_text(cw/2,ch/2+48,text="Abrir video   +",fill=ACCENT,font=("Segoe UI",12,"bold"),tags="open")
            c.tag_bind("open","<Button-1>",lambda e:self.open_video() if not self.busy and not self.updating else None)
            return
        self.filmstrip()
        path=self.frames[self.index]; view=self.view.get()
        sample=self.preview is not None and self.preview[0]==self.index
        full=bool(self.result) and self.render_rev==self.rev
        ready=sample or full
        pending=not ready and view!="Original"
        self.indicator.set("Original · falta calcular (F5)" if pending else "Video listo" if full else "Prueba de un fotograma" if sample else "Sin recorte")
        if view!="Original" and sample: im=self.preview[1].copy()
        else:
            with Image.open(self.result[self.index] if full and view!="Original" else path) as a: im=a.convert("RGBA")
        if view=="Selección" and ready:
            with Image.open(path) as a: base=a.convert("RGB")
            im=Image.composite(Image.blend(base,Image.new("RGB",base.size,"#00f2a2"),.46),base,im.getchannel("A")).convert("RGBA")
        w,h=im.size; scale=min(cw/w,ch/h); dw,dh=max(1,int(w*scale)),max(1,int(h*scale)); x=(cw-dw)//2;y=(ch-dh)//2
        self.image_box=(x,y,dw,dh,w,h)
        im=im.resize((dw,dh),Image.Resampling.LANCZOS)
        if view=="Máscara" and ready: im=im.getchannel("A").convert("RGBA")
        elif view=="Transparencia" and ready:
            backdrop=Image.new("RGBA",(dw,dh),"#333944"); draw=ImageDraw.Draw(backdrop)
            for yy in range(0,dh,16):
                for xx in range(0,dw,16):
                    if (xx//16+yy//16)%2:draw.rectangle((xx,yy,xx+15,yy+15),fill="#515968")
            backdrop.alpha_composite(im); im=backdrop
        self.display=ImageTk.PhotoImage(im);c.create_image(x,y,image=self.display,anchor="nw")
        if pending or view in ("Original","Selección"):
            for obj,px,py,label in self.prompts.get(self.index,[]):
                sx=x+px*dw/w;sy=y+py*dh/h; color="#3dff98" if label else "#ff526b"
                c.create_oval(sx-6,sy-6,sx+6,sy+6,fill=color,outline="black",width=2)
                c.create_text(sx+13,sy-10,text=str(obj),fill=color,font=("Segoe UI",10,"bold"))
        self.frame_label.set(f"{self.index+1}/{len(self.frames)}  ·  {self.index/self.fps:.2f}s  ·  {w}×{h}")
    def count(self):self.prompt_label.set(f"{len(self.prompts.get(self.index,[]))} marcas aquí · {sum(map(len,self.prompts.values()))} total")
    def mark(self,e,label):
        if self.busy or not self.frames or not self.image_box:return
        if self.view.get() not in ("Original","Selección") and ((self.preview and self.preview[0]==self.index) or (self.result and self.render_rev==self.rev)):
            self.status.set("Vuelve a Selección para editar los puntos.")
            return
        if self.mode.get()=="Color" and not self.use_color_picker:self.use_color_picker=True
        x,y,dw,dh,w,h=self.image_box
        if not (x<=e.x<x+dw and y<=e.y<y+dh):return
        px=min(w-1,int((e.x-x)*w/dw));py=min(h-1,int((e.y-y)*h/dh))
        if self.use_color_picker:
            with Image.open(self.frames[self.index]) as im:self.bgcolor=im.convert("RGB").getpixel((px,py))
            self.use_color_picker=False;self.update_color()
            if self.mode.get()=="Color":self.choose_view("Transparencia")
            return
        try: obj=self.obj.get()
        except tk.TclError:return
        if obj<1 or obj>32:return
        self.prompts.setdefault(self.index,[]).append((obj,px,py,label));self.mask_valid=False;self.count();self.dirty();self.status.set("Marca añadida · Pulsa F5 para comprobar el recorte.")
    def undo(self):
        pts=self.prompts.get(self.index,[])
        if pts:
            pts.pop()
            if not pts:self.prompts.pop(self.index)
            self.mask_valid=False;self.count();self.dirty()
    def clear_prompts(self):
        self.prompts={};self.mask_valid=False;self.count();self.dirty()
    def update_color(self):self.dirty();self.colorlabel.configure(text="Fondo: #%02X%02X%02X"%self.bgcolor);self.status.set("Color de fondo actualizado.")
    def pick_color(self):
        rgb,_=colorchooser.askcolor(color="#%02x%02x%02x"%self.bgcolor)
        if rgb:self.bgcolor=tuple(round(x) for x in rgb);self.update_color()
    def sample_color(self):
        if self.frames:self.use_color_picker=True;self.view.set("Original");self.draw();self.status.set("Haz clic sobre el fondo del video.")
    def settings(self):
        s=dict(mode=self.mode.get(),color=self.bgcolor,threshold=self.threshold.get(),softness=self.softness.get(),particles=self.particles.get(),radius=self.radius.get(),grow=self.grow.get(),feather=self.feather.get())
        if not (0<=s["threshold"]<=255 and 0<=s["softness"]<=255 and 0<=s["radius"]<=30 and -15<=s["grow"]<=15 and 0<=s["feather"]<=10):raise ValueError("Ajustes fuera de rango.")
        return s
    def process(self):self.run_process(False)
    def recompose(self):self.run_process(True)
    def run_process(self,reuse):
        if not self.frames:self.status.set("Abre un video primero.");return
        try:s=self.settings()
        except Exception as e:messagebox.showerror("Ajustes",str(e));return
        model,device=self.parameters()
        if s["mode"]=="SAM 2":
            if not reuse:
                if not self.prompts or not all(any(p[3] and p[0]==obj for g in self.prompts.values() for p in g) for obj in {p[0] for g in self.prompts.values() for p in g}):
                    messagebox.showwarning("Selección","Añade al menos un punto verde por cada objeto.");return
            elif not self.mask_valid:
                messagebox.showwarning("Sin máscara","Procesa con SAM 2 primero; las marcas nuevas necesitan seguimiento.");return
        revision=self.rev
        prompts={i:list(p) for i,p in self.prompts.items()}; frames=list(self.frames)
        out=Path(tempfile.mkdtemp(prefix="rgba_",dir=self.clip))
        masks=self.clip/"masks"; newmask=s["mode"]=="SAM 2" and not reuse
        if newmask:self.mask_valid=False
        def fn():
            if newmask:
                shutil.rmtree(masks,ignore_errors=True)
                engine.sam_masks(frames,prompts,masks,model,device,self.cancel,self.report)
            engine.render(frames,masks,out,s,self.cancel,self.report)
            return sorted(out.glob("*.png"))
        def done(data):
            old=self.result[0].parent if self.result else None
            self.result=data;self.render_rev=revision;self.preview=None
            if newmask:self.mask_valid=revision==self.rev
            if old and old!=out:shutil.rmtree(old,ignore_errors=True)
            self.view.set("Transparencia");self.draw();self.status.set("Listo. Revisa la animación y exporta." if revision==self.rev else "Ajustes cambiados. Procesa de nuevo antes de exportar.")
        self.job(fn,done)
    def open_output(self):
        self.tabs.select(self.output_tab)
        self.status.set("Elige el formato en Salida y pulsa Exportar." if self.result else "Primero procesa el video completo.")
    def export(self):
        if not self.result:messagebox.showinfo("Sin resultado","Procesa primero.");return
        if self.render_rev!=self.rev:
            if not messagebox.askyesno("Resultado anterior","Hay marcas o ajustes sin procesar. ¿Exportar el resultado anterior?"):return
        try:
            kind=self.kind.get();cols=self.cols.get() if kind=="Spritesheet" else 1;limit=self.limit.get()
            if not 1<=cols<=32 or not 1<=limit<=16384:raise ValueError("Ajustes de atlas inválidos.")
        except Exception as e:messagebox.showerror("Error",str(e));return
        with Image.open(self.result[0]) as im:
            width,height=im.size
        if kind=="Minecraft":
            side=max(width,height)
            if side*len(self.result)>limit:
                max_side=limit//len(self.result)
                messagebox.showwarning("Tamaño de textura",f"La tira requiere {side*len(self.result)} px de alto. Aumenta el límite, reduce los FPS o usa Spritesheet. Con este límite caben cuadros de hasta {max_side} px.")
                return
            if self.fps>20 and not messagebox.askyesno("Velocidad de Minecraft","Minecraft reproduce hasta 20 FPS. La animación irá más lenta. ¿Continuar?"):return
        if kind=="Spritesheet" and max(width,height)>limit:
            messagebox.showwarning("Tamaño del atlas","Aumenta el límite para que quepa al menos un fotograma.")
            return
        root=filedialog.askdirectory(title="Carpeta de exportación")
        if not root:return
        frames=list(self.result);fps=self.fps
        def fn():
            dest=Path(tempfile.mkdtemp(prefix="FrameForge_"+kind+"_",dir=root))
            try:
                engine.export_frames(frames,dest,kind,fps,cols,limit,self.cancel,self.report)
                return dest
            except Exception:
                shutil.rmtree(dest,ignore_errors=True)
                raise
        def done(p):self.status.set(f"Exportado: {p}");messagebox.showinfo("Exportación lista",str(p))
        self.status.set("Preparando la exportación…")
        self.job(fn,done)

if __name__=="__main__":
    root=tk.Tk(); App(root); root.mainloop()
