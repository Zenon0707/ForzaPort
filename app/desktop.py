"""ForzaPort desktop preview and existing package install/undo controls."""
import json,subprocess,sys,threading,queue
from pathlib import Path
import tkinter as tk
from tkinter import ttk,filedialog,messagebox
from roster_plan import cars,plan,locate,MODES

class App:
 def __init__(self,root):
  self.root=root;root.title('ForzaPort — roster workshop');root.geometry('1040x760');self.events=queue.Queue();self.preview=None;self.busy=False
  self.game=tk.StringVar();self.source=tk.StringVar();self.mode=tk.StringVar(value='add');self.filter=tk.StringVar();self.allcars=[]
  frame=ttk.Frame(root,padding=16);frame.pack(fill='both',expand=True)
  ttk.Label(frame,text='ForzaPort',font=('Segoe UI',22,'bold')).pack(anchor='w')
  ttk.Label(frame,text='Plan your roster, review a package, and undo recorded installations.').pack(anchor='w',pady=(0,12))
  for title,var,kind in [('FH2 folder',self.game,'folder'),('Decrypted FH6 database',self.source,'file')]:
   row=ttk.Frame(frame);row.pack(fill='x',pady=3);ttk.Label(row,text=title,width=25).pack(side='left');ttk.Entry(row,textvariable=var).pack(side='left',fill='x',expand=True);ttk.Button(row,text='Browse',command=lambda v=var,k=kind:self.browse(v,k)).pack(side='left')
  row=ttk.Frame(frame);row.pack(fill='x',pady=10)
  for key,label in MODES.items():ttk.Radiobutton(row,text=label,variable=self.mode,value=key).pack(side='left',padx=8)
  ttk.Label(frame,text='Merge and replace are planning previews. Bulk installation is not yet supported.').pack(anchor='w')
  row=ttk.Frame(frame);row.pack(fill='x',pady=8);ttk.Button(row,text='Scan source cars',command=self.scan).pack(side='left');ttk.Entry(row,textvariable=self.filter).pack(side='left',fill='x',expand=True,padx=8);ttk.Button(row,text='Select all shown',command=lambda:self.list.selection_set(0,'end')).pack(side='left')
  self.list=tk.Listbox(frame,selectmode='extended',exportselection=False,height=12);self.list.pack(fill='both',expand=True);self.filter.trace_add('write',lambda *_:self.refresh())
  row=ttk.Frame(frame);row.pack(fill='x',pady=8)
  for text,fn in [('Preview roster',self.preview_roster),('Export preview',self.export),('Verify package',lambda:self.package('verify')),('Install package',lambda:self.package('install')),('Undo installation',self.undo)]:ttk.Button(row,text=text,command=fn).pack(side='left',padx=3)
  self.log=tk.Text(frame,height=10,wrap='word');self.log.pack(fill='both',expand=True);self.root.after(100,self.poll)
 def browse(self,var,kind):
  v=filedialog.askdirectory() if kind=='folder' else filedialog.askopenfilename()
  if v:var.set(v)
 def write(self,text):self.log.insert('end',text+'\n');self.log.see('end')
 def guard(self,fn):
  try:return fn()
  except Exception as e:messagebox.showerror('ForzaPort',str(e))
 def scan(self):
  def run():self.allcars=cars(self.source.get());self.refresh();self.write(f'{len(self.allcars)} database cars found. Conversion support is checked separately.')
  self.guard(run)
 def refresh(self):
  self.shown=[r for r in self.allcars if self.filter.get().casefold() in r['media'].casefold()];self.list.delete(0,'end')
  for r in self.shown:self.list.insert('end',f"{r['year']}  {r['media']}")
 def preview_roster(self):
  self.preview=None
  def run():
   self.preview=plan(self.game.get(),self.source.get(),[self.shown[i]['media'] for i in self.list.curselection()],self.mode.get());self.write(json.dumps({k:v for k,v in self.preview.items() if k!='operations'},indent=2))
  self.guard(run)
 def export(self):
  self.preview_roster()
  if not self.preview:return
  p=filedialog.asksaveasfilename(defaultextension='.json',initialfile='roster-preview.json')
  if p:Path(p).write_text(json.dumps(self.preview,indent=2),encoding='utf-8')
 def launch(self,args):
  if self.busy:raise ValueError('Wait for the current operation to finish')
  self.busy=True
  def run():
   try:
    import tempfile
    log=None
    if getattr(sys,'frozen',False):
     fd,name=tempfile.mkstemp(prefix='forzaport-worker-',suffix='.log');__import__('os').close(fd);log=Path(name);args=[*args,'--worker-log',str(log)]
    r=subprocess.run(([sys.executable,'--installer',*args] if getattr(sys,'frozen',False) else [sys.executable,str(Path(__file__).with_name('install_package.py')),*args]),capture_output=True,text=True)
    text=r.stdout+'\n'+r.stderr
    if log is not None:
     text=log.read_text(encoding='utf-8');log.unlink()
    self.events.put((r.returncode,text))
   except Exception as e:self.events.put((1,str(e)))
  threading.Thread(target=run,daemon=True).start()
 def package(self,mode):
  def run():
   game=locate(self.game.get());package=filedialog.askdirectory(title='Choose a sealed package folder')
   if not package:return
   if mode=='install' and not messagebox.askyesno('Install package?',f'Install this package into:\n{game}\n\nClose the game first. A backup receipt will be created.'):return
   self.launch([mode,'--package',package,'--test-root',str(game)])
  self.guard(run)
 def undo(self):
  def run():
   game=locate(self.game.get());receipt=filedialog.askopenfilename(title='Choose installation receipt',initialdir=str(game/'_forzaport-backups'),filetypes=[('Receipt','*.json')])
   if not receipt:return
   if messagebox.askyesno('Undo installation?',f'Restore the files recorded in this receipt?\n{receipt}\n\nLater file changes will block undo.'):
    self.launch(['rollback','--test-root',str(game),'--receipt',receipt])
  self.guard(run)
 def poll(self):
  try:
   while True:
    code,text=self.events.get_nowait();self.busy=False;self.write(('Completed' if code==0 else 'Failed — see details')+'\n'+text)
  except queue.Empty:pass
  self.root.after(100,self.poll)
if __name__=='__main__':
 if '--installer' in sys.argv:
  import contextlib,io,traceback
  import install_package
  sys.argv.remove('--installer')
  # Windowed executables have no stdout; send worker output to an explicit file.
  marker=sys.argv.index('--worker-log');log=Path(sys.argv[marker+1]);del sys.argv[marker:marker+2]
  with log.open('w',encoding='utf-8') as stream,contextlib.redirect_stdout(stream),contextlib.redirect_stderr(stream):
   try:install_package.main()
   except Exception:traceback.print_exc();raise SystemExit(1)
 elif '--smoke-test' in sys.argv:
  root=tk.Tk();root.withdraw();App(root);root.update();root.destroy()
  Path(sys.argv[sys.argv.index('--smoke-test')+1]).write_text('UI_STARTED_AND_CLOSED',encoding='utf-8')
 else:
  root=tk.Tk();App(root);root.mainloop()
