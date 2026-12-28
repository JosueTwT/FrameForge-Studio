from __future__ import annotations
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
    def __init__(self, root):
        self.root=root; root.title("FrameForge Studio • Video a transparencia"); root.geometry("1280x860"); root.minsize(980,700)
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
        self.work=tempfile.TemporaryDirectory(prefix="FrameForge_"); self.base=Path(self.work.name)
        self.frames=[]; self.result=[]; self.prompts={}; self.index=0; self.fps=30.; self.busy=False
        self.mask_valid=False; self.use_color_picker=False; self.bgcolor=(0,0,0); self.playing=False; self.cancel=threading.Event(); self.q=queue.Queue()
        self.display=None; self.image_box=None
        self.fpsvar=tk.StringVar(value="Original"); self.widthvar=tk.StringVar(value="0"); self.mode=tk.StringVar(value="SAM 2" if importlib.util.find_spec("sam2") else "Color")
        self.model=tk.StringVar(value="Tiny (rápido)"); self.device=tk.StringVar(value="Automático"); self.obj=tk.IntVar(value=1)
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
        tk.Label(brand,text="  STUDIO  ·  VIDEO A TRANSPARENCIA",font=("Segoe UI",9,"bold"),bg=BG,fg=MUTED).pack(side="left",padx=(10,0),pady=(9,0))
        self.update_button=ttk.Button(header,text="↻  Buscar actualizaciones",command=self.check_updates)
        self.update_button.pack(side="right",ipadx=8,ipady=4)
        tk.Label(header,text="v"+updater.VERSION,font=("Segoe UI",9),bg=BG,fg=MUTED).pack(side="right",padx=12)
        body=tk.Frame(root,bg=BG); body.pack(fill="both",expand=True,padx=16,pady=(0,8))
        sidebar=tk.Frame(body,bg=PANEL,width=320); sidebar.pack(side="left",fill="y",padx=(0,12)); sidebar.pack_propagate(False)
        sc=tk.Canvas(sidebar,bg=PANEL,highlightthickness=0); scroll=ttk.Scrollbar(sidebar,orient="vertical",command=sc.yview)
        scroll.pack(side="right",fill="y"); sc.pack(side="left",fill="both",expand=True); sc.configure(yscrollcommand=scroll.set)
        controls=ttk.Frame(sc,padding=12); window=sc.create_window(0,0,window=controls,anchor="nw")
        controls.bind("<Configure>",lambda e:sc.configure(scrollregion=sc.bbox("all"))); sc.bind("<Configure>",lambda e:sc.itemconfigure(window,width=e.width))
        def section(s):
            ttk.Label(controls,text=s,font=("Segoe UI",12,"bold"),foreground=ACCENT).pack(anchor="w",pady=(12,5))
        def combo(label,var,values):
            ttk.Label(controls,text=label).pack(anchor="w")
            c=ttk.Combobox(controls,textvariable=var,values=values,state="readonly"); c.pack(fill="x",pady=(2,7)); return c
        def spin(label,var,lo,hi,inc=1):
            row=ttk.Frame(controls); row.pack(fill="x",pady=3); ttk.Label(row,text=label).pack(side="left")
            ttk.Spinbox(row,from_=lo,to=hi,increment=inc,textvariable=var,width=7).pack(side="right")
        def btn(label,cmd,accent=False):
            b=ttk.Button(controls,text=label,command=cmd,style="Accent.TButton" if accent else "TButton"); b.pack(fill="x",pady=3); self.buttons.append(b); return b
        section("1  Importación")
        combo("Fotogramas por segundo",self.fpsvar,["Original","10","15","20","24","30","60"])
        combo("Ancho máximo (0 = original)",self.widthvar,["0","256","512","720","1080","1920"])
        btn("Abrir video…",self.open_video,True)
        ttk.Label(controls,textvariable=self.filename,wraplength=265,foreground=MUTED).pack(anchor="w",pady=3)
        section("2  Selección")
        combo("Método",self.mode,["SAM 2","Color"])
        combo("Modelo SAM 2",self.model,list(engine.MODELS))
        combo("Dispositivo",self.device,["Automático","NVIDIA (CUDA)","CPU (sin CUDA)"])
        btn("Instalar / cambiar motor…",self.change_engine)
        ttk.Label(controls,text="CPU: SAM 2 sin NVIDIA.\nColor: sin IA, ideal para fondos planos.",foreground=MUTED,wraplength=265).pack(anchor="w",pady=3)
        spin("ID de objeto",self.obj,1,32)
        ttk.Label(controls,text="Clic izquierdo: conservar\nClic derecho: excluir\nCambia de ID para otro objeto.",foreground=MUTED).pack(anchor="w",pady=4)
        ttk.Label(controls,textvariable=self.prompt_label).pack(anchor="w")
        btn("Deshacer marca del fotograma",self.undo)
        btn("Borrar todas las marcas",self.clear_prompts)
        section("3  Máscara y efectos")
        combo("Añadir partículas por color",self.particles,["No","Cerca","Global"])
        btn("Elegir color de fondo…",self.pick_color)
        btn("Tomar color del video",self.sample_color)
        self.colorlabel=ttk.Label(controls,text="Fondo: #000000"); self.colorlabel.pack(anchor="w")
        spin("Umbral de color",self.threshold,0,255)
        spin("Suavidad de color",self.softness,0,255)
        spin("Radio cercano (px)",self.radius,0,30)
        spin("Expandir / erosionar (px)",self.grow,-15,15)
        spin("Suavizado de borde",self.feather,0,10,.5)
        btn("Procesar animación",self.process,True)
        btn("Recomponer sin repetir SAM 2",self.recompose)
        section("4  Exportación")
        combo("Formato",self.kind,["PNG","GIF","WebM","Spritesheet","Minecraft"])
        spin("Columnas del atlas",self.cols,1,32)
        combo("Límite de textura (px)",self.limit,[2048,4096,8192,16384])
        btn("Exportar…",self.export,True)
        main=tk.Frame(body,bg=BG); main.pack(side="left",fill="both",expand=True)
        toolbar=ttk.Frame(main,padding=8); toolbar.pack(fill="x")
        ttk.Label(toolbar,text="Vista:").pack(side="left",padx=(0,6))
        v=ttk.Combobox(toolbar,textvariable=self.view,values=["Original","Transparencia","Máscara"],state="readonly",width=16); v.pack(side="left"); v.bind("<<ComboboxSelected>>",lambda e:self.draw())
        ttk.Label(toolbar,textvariable=self.frame_label).pack(side="right")
        self.canvas=tk.Canvas(main,bg="#0b0f17",highlightthickness=0); self.canvas.pack(fill="both",expand=True)
        self.canvas.bind("<Configure>",lambda e:self.draw()); self.canvas.bind("<Button-1>",lambda e:self.mark(e,1)); self.canvas.bind("<Button-3>",lambda e:self.mark(e,0))
        timeline=ttk.Frame(main,padding=8); timeline.pack(fill="x")
        self.playbtn=ttk.Button(timeline,text="▶",width=4,command=self.toggle_play); self.playbtn.pack(side="left")
        ttk.Button(timeline,text="◀",width=3,command=lambda:self.go(self.index-1)).pack(side="left")
        ttk.Button(timeline,text="▶|",width=3,command=lambda:self.go(self.index+1)).pack(side="left")
        self.slider=ttk.Scale(timeline,from_=0,to=1,command=self.scrub); self.slider.pack(side="left",fill="x",expand=True,padx=8)
        footer=ttk.Frame(root,padding=8); footer.pack(fill="x",padx=16,pady=(0,10))
        ttk.Label(footer,textvariable=self.status,wraplength=680).pack(side="left",fill="x",expand=True)
        self.progress=ttk.Progressbar(footer,length=155,maximum=100); self.progress.pack(side="left",padx=10)
        self.cancelbtn=ttk.Button(footer,text="Cancelar",command=self.cancel.set,state="disabled"); self.cancelbtn.pack(side="right")
        root.protocol("WM_DELETE_WINDOW",self.close); root.after(80,self.poll); self.draw()
    def change_engine(self):
        if self.busy or getattr(self,"updating",False): return
        if messagebox.askyesno("Motores de procesamiento","Se cerrará FrameForge para cambiar sus dependencias. Exporta primero cualquier trabajo que quieras guardar. ¿Continuar?"):
            try:
                updater.launch(updater.ROOT,change=True)
                self.close()
            except OSError as exc: messagebox.showerror("Configuración",str(exc))
    def check_updates(self):
        if self.busy or getattr(self,"updating",False): return
        self.update_button.configure(state="disabled", text="Comprobando…")
        def worker():
            try:
                info=updater.check()
                self.root.after(0, lambda: self._update_result(info))
            except Exception as exc:
                self.root.after(0, lambda msg=str(exc): self._update_error(msg))
        threading.Thread(target=worker,daemon=True).start()
    def _update_error(self, message):
        self.updating=False
        for b in self.buttons: b.configure(state="normal" if not self.busy else "disabled")
        self.update_button.configure(state="normal",text="↻  Buscar actualizaciones")
        messagebox.showerror("Actualizaciones", "No se pudo comprobar si hay actualizaciones.\n\n"+message)
    def _update_result(self, info):
        self.update_button.configure(state="normal",text="↻  Buscar actualizaciones")
        if not info.get("available"):
            messagebox.showinfo("FrameForge actualizado", f"Ya tienes la versión {info['current']}.")
            return
        if self.busy: return
        if messagebox.askyesno(f"FrameForge {info['latest']} disponible", info["notes"]+"\n\nExporta tus proyectos antes de actualizar. ¿Descargar e instalar?"):
            self.updating=True
            for b in self.buttons: b.configure(state="disabled")
            self.update_button.configure(state="disabled",text="Descargando…")
            def worker():
                try:
                    source=updater.prepare(info)
                    self.root.after(0,lambda: self._update_ready(source))
                except Exception as exc:
                    self.root.after(0,lambda msg=str(exc): self._update_error(msg))
            threading.Thread(target=worker,daemon=True).start()
    def _update_ready(self, source):
        try:
            updater.launch(source)
            self.updating=False
            self.close()
        except Exception as exc:
            self._update_error(str(exc))
    def close(self):
        if getattr(self,"updating",False):
            messagebox.showinfo("Actualización","Espera a que termine la descarga."); return
        if self.busy:
            self.cancel.set(); messagebox.showinfo("Proceso activo","Se solicitó cancelar. Cierra cuando termine."); return
        self.work.cleanup(); self.root.destroy()
    def report(self,n,msg): self.q.put(("progress",n,msg))
    def job(self,fn,done):
        if self.busy or getattr(self,"updating",False):return
        self.playing=False; self.playbtn.configure(text="▶"); self.busy=True; self.cancel.clear()
        for b in self.buttons:b.configure(state="disabled")
        self.cancelbtn.configure(state="normal"); self.progress["value"]=0
        def worker():
            try: self.q.put(("done",done,fn()))
            except engine.Cancelled as e:self.q.put(("error",str(e),False))
            except Exception as e:
                traceback.print_exc(); self.q.put(("error",str(e),True))
        threading.Thread(target=worker,daemon=True).start()
    def poll(self):
        try:
            while True:
                event=self.q.get_nowait()
                if event[0]=="progress": self.progress["value"]=max(0,min(100,event[1])); self.status.set(event[2]); continue
                self.busy=False
                for b in self.buttons:b.configure(state="normal")
                self.cancelbtn.configure(state="disabled")
                if event[0]=="done": event[1](event[2])
                else:
                    self.status.set(event[1])
                    if event[2]: messagebox.showerror("Error",event[1])
        except queue.Empty: pass
        self.root.after(80,self.poll)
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
            self.clip,self.frames,self.fps=data; self.result=[]; self.prompts={}; self.mask_valid=False
            self.filename.set(Path(path).name); self.slider.configure(to=max(0,len(self.frames)-1)); self.view.set("Original")
            self.go(0); self.count(); self.status.set(f"{len(self.frames)} fotogramas · {self.fps:g} FPS")
        self.job(fn,done)
    def go(self,i):
        if not self.frames:return
        self.index=max(0,min(len(self.frames)-1,int(i))); self.slider.set(self.index); self.count(); self.draw()
    def scrub(self,v):
        if self.frames:
            i=min(len(self.frames)-1,max(0,round(float(v))))
            if i!=self.index:self.index=i; self.count(); self.draw()
    def toggle_play(self):
        if not self.frames:return
        self.playing=not self.playing; self.playbtn.configure(text="Ⅱ" if self.playing else "▶")
        if self.playing:self.tick()
    def tick(self):
        if not self.playing:return
        start=time.monotonic(); self.go((self.index+1)%len(self.frames))
        self.root.after(max(1,round(1000/self.fps-(time.monotonic()-start)*1000)),self.tick)
    def draw(self):
        c=self.canvas;c.delete("all"); cw=max(c.winfo_width(),2); ch=max(c.winfo_height(),2)
        if not self.frames:
            c.create_text(cw/2,ch/2,text="Abre un video para empezar",fill=MUTED,font=("Segoe UI",16));return
        path=self.frames[self.index]; view=self.view.get()
        if self.result and view!="Original":path=self.result[self.index]
        with Image.open(path) as a: im=a.convert("RGBA")
        w,h=im.size; scale=min(cw/w,ch/h); dw,dh=max(1,int(w*scale)),max(1,int(h*scale)); x=(cw-dw)//2;y=(ch-dh)//2
        self.image_box=(x,y,dw,dh,w,h)
        im=im.resize((dw,dh),Image.Resampling.LANCZOS)
        if view=="Máscara" and self.result: im=im.getchannel("A").convert("RGBA")
        elif view=="Transparencia" and self.result:
            backdrop=Image.new("RGBA",(dw,dh),"#333944"); draw=ImageDraw.Draw(backdrop)
            for yy in range(0,dh,16):
                for xx in range(0,dw,16):
                    if (xx//16+yy//16)%2:draw.rectangle((xx,yy,xx+15,yy+15),fill="#515968")
            backdrop.alpha_composite(im); im=backdrop
        self.display=ImageTk.PhotoImage(im);c.create_image(x,y,image=self.display,anchor="nw")
        if view=="Original":
            for obj,px,py,label in self.prompts.get(self.index,[]):
                sx=x+px*dw/w;sy=y+py*dh/h; color="#3dff98" if label else "#ff526b"
                c.create_oval(sx-6,sy-6,sx+6,sy+6,fill=color,outline="black",width=2)
                c.create_text(sx+13,sy-10,text=str(obj),fill=color,font=("Segoe UI",10,"bold"))
        self.frame_label.set(f"{self.index+1}/{len(self.frames)}  ·  {self.index/self.fps:.2f}s  ·  {w}×{h}")
    def count(self):self.prompt_label.set(f"{len(self.prompts.get(self.index,[]))} marcas aquí · {sum(map(len,self.prompts.values()))} total")
    def mark(self,e,label):
        if self.busy or not self.frames or not self.image_box:return
        if self.view.get()!="Original":return
        x,y,dw,dh,w,h=self.image_box
        if not (x<=e.x<x+dw and y<=e.y<y+dh):return
        px=min(w-1,int((e.x-x)*w/dw));py=min(h-1,int((e.y-y)*h/dh))
        if self.use_color_picker:
            with Image.open(self.frames[self.index]) as im:self.bgcolor=im.convert("RGB").getpixel((px,py))
            self.use_color_picker=False;self.update_color();return
        try: obj=self.obj.get()
        except tk.TclError:return
        if obj<1 or obj>32:return
        self.prompts.setdefault(self.index,[]).append((obj,px,py,label));self.mask_valid=False;self.count();self.draw();self.status.set("Marca añadida. Procesa de nuevo para actualizar el recorte.")
    def undo(self):
        pts=self.prompts.get(self.index,[])
        if pts:
            pts.pop()
            if not pts:self.prompts.pop(self.index)
            self.mask_valid=False;self.count();self.draw()
    def clear_prompts(self):
        self.prompts={};self.mask_valid=False;self.count();self.draw()
    def update_color(self):self.colorlabel.configure(text="Fondo: #%02X%02X%02X"%self.bgcolor);self.status.set("Color de fondo actualizado.")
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
        if not self.frames:return
        try:s=self.settings()
        except Exception as e:messagebox.showerror("Ajustes",str(e));return
        model,device=self.model.get(),{"NVIDIA (CUDA)":"cuda","CPU (sin CUDA)":"cpu"}.get(self.device.get(),self.device.get())
        if s["mode"]=="SAM 2":
            if not reuse:
                if not self.prompts or not all(any(p[3] and p[0]==obj for g in self.prompts.values() for p in g) for obj in {p[0] for g in self.prompts.values() for p in g}):
                    messagebox.showwarning("Selección","Añade al menos un punto verde por cada objeto.");return
            elif not self.mask_valid:
                messagebox.showwarning("Sin máscara","Procesa con SAM 2 primero; las marcas nuevas necesitan seguimiento.");return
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
            self.result=data
            if newmask:self.mask_valid=True
            if old and old!=out:shutil.rmtree(old,ignore_errors=True)
            self.view.set("Transparencia");self.draw();self.status.set("Listo. Revisa la animación y exporta.")
        self.job(fn,done)
    def export(self):
        if not self.result:messagebox.showinfo("Sin resultado","Procesa primero.");return
        if self.mode.get()=="SAM 2" and not self.mask_valid:
            if not messagebox.askyesno("Resultado anterior","Hay marcas o ajustes sin procesar. ¿Exportar el resultado anterior?"):return
        root=filedialog.askdirectory(title="Carpeta de exportación")
        if not root:return
        try:
            cols=self.cols.get();limit=self.limit.get();kind=self.kind.get()
            if not 1<=cols<=32 or not 1<=limit<=16384:raise ValueError("Ajustes de atlas inválidos.")
        except Exception as e:messagebox.showerror("Error",str(e));return
        dest=Path(root)/("FrameForge_"+kind+"_"+time.strftime("%Y%m%d_%H%M%S"));dest.mkdir()
        frames=list(self.result);fps=self.fps
        def fn():engine.export_frames(frames,dest,kind,fps,cols,limit,self.cancel,self.report);return dest
        def done(p):self.status.set(f"Exportado: {p}");messagebox.showinfo("Exportación lista",str(p))
        self.job(fn,done)

if __name__=="__main__":
    root=tk.Tk(); App(root); root.mainloop()
