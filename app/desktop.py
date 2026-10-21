"""ForzaPort desktop preview and existing package install/undo controls."""
import json,sys,threading,queue,time
from pathlib import Path
import tkinter as tk
from tkinter import ttk,filedialog,messagebox
from roster_plan import cars,plan,locate,MODES

class App:
 def __init__(self,root):
  self.root=root;root.title('ForzaPort');root.geometry('1100x920');self.events=queue.Queue();self.preview=None;self.busy=False;root.protocol('WM_DELETE_WINDOW',self.close)
  self.game=tk.StringVar();self.source=tk.StringVar();self.mode=tk.StringVar(value='add');self.filter=tk.StringVar();self.allcars=[]
  frame=ttk.Frame(root,padding=16);frame.pack(fill='both',expand=True);self.shell=frame;self.last_built=None;self.pending_package=None
  ttk.Label(frame,text='ForzaPort',font=('Segoe UI',22,'bold')).pack(anchor='w')
  self.tabs=ttk.Notebook(frame);self.tabs.pack(fill='both',expand=True);self.buildtab=ttk.Frame(self.tabs,padding=8);roster=ttk.Frame(self.tabs,padding=8);self.tabs.add(self.buildtab,text='Single car');self.tabs.add(roster,text='Roster preview');frame=roster
  for title,var,kind in [('FH2 folder',self.game,'folder'),('Decrypted FH6 database',self.source,'file')]:
   row=ttk.Frame(frame);row.pack(fill='x',pady=3);ttk.Label(row,text=title,width=25).pack(side='left');ttk.Entry(row,textvariable=var).pack(side='left',fill='x',expand=True);ttk.Button(row,text='Browse',command=lambda v=var,k=kind:self.browse(v,k)).pack(side='left')
  row=ttk.Frame(frame);row.pack(fill='x',pady=10)
  for key,label in MODES.items():ttk.Radiobutton(row,text=label,variable=self.mode,value=key).pack(side='left',padx=8)
  ttk.Label(frame,text='Merge and replace are planning previews. Bulk installation is not yet supported.').pack(anchor='w')
  row=ttk.Frame(frame);row.pack(fill='x',pady=8);ttk.Button(row,text='Scan source cars',command=self.scan).pack(side='left');ttk.Entry(row,textvariable=self.filter).pack(side='left',fill='x',expand=True,padx=8);ttk.Button(row,text='Select all shown',command=lambda:self.list.selection_set(0,'end')).pack(side='left')
  self.list=tk.Listbox(frame,selectmode='extended',exportselection=False,height=12);self.list.pack(fill='both',expand=True);self.filter.trace_add('write',lambda *_:self.refresh())
  row=ttk.Frame(frame);row.pack(fill='x',pady=8)
  ttk.Style().configure('Port.TButton',font=('Segoe UI',18,'bold'),padding=(24,14))
  ttk.Button(row,text='Port roster',style='Port.TButton',command=self.port_roster).pack(side='right',padx=8)
  for text,fn in [('Preview roster',self.preview_roster),('Export preview',self.export),('Verify package',lambda:self.package('verify')),('Install package',lambda:self.package('install')),('Undo Car Import',self.undo)]:ttk.Button(row,text=text,command=fn).pack(side='left',padx=3)
  self.activity=ttk.Progressbar(self.shell,mode='indeterminate');self.activity.pack(fill='x',pady=(8,0));self.log=tk.Text(self.shell,height=9,wrap='word');self.log.pack(fill='both',expand=False);self.workshop();self.root.after(100,self.poll)
  self.preferences_path=(Path(sys.executable).parent if getattr(sys,'frozen',False) else Path(__file__).resolve().parent.parent)/'ForzaPort-preferences.json'
  try:self.dark_mode.set(json.loads(self.preferences_path.read_text(encoding='utf-8')).get('darkMode',False) is True)
  except (OSError,ValueError):pass
  self.apply_appearance()
  preset=Path(sys.executable).parent/'ForzaPort-setup.json'
  if getattr(sys,'frozen',False) and preset.is_file():self.load_setup(str(preset))
  if getattr(sys,'frozen',False):
   from bundle_resources import discover
   for key,value in discover(sys.executable).items():
    if not self.buildvars[key].get():self.buildvars[key].set(value)
 def change_appearance(self):
  self.apply_appearance()
  try:self.preferences_path.write_text(json.dumps({'darkMode':self.dark_mode.get()},indent=2),encoding='utf-8')
  except OSError as e:self.write('Could not save appearance preference: '+str(e))
 def apply_appearance(self):
  dark=self.dark_mode.get();bg='#202124' if dark else '#f0f0f0';fg='#eeeeee' if dark else '#202124';field='#303238' if dark else '#ffffff';selected='#325d88'
  style=ttk.Style(self.root);style.theme_use('clam')
  style.configure('.',background=bg,foreground=fg,fieldbackground=field)
  style.configure('TEntry',fieldbackground=field,insertcolor=fg)
  style.configure('TCombobox',fieldbackground=field,arrowcolor=fg)
  style.map('TCombobox',fieldbackground=[('readonly',field)],foreground=[('readonly',fg)])
  for name in ['TButton','TCheckbutton','TRadiobutton','TNotebook.Tab']:
   style.map(name,background=[('selected',field),('active',field)],foreground=[('disabled','#999999'),('active',fg)])
  self.root.configure(background=bg)
  for widget in [self.log,self.list]:widget.configure(background=field,foreground=fg,selectbackground=selected,selectforeground='#ffffff',highlightbackground=bg)
  self.log.configure(insertbackground=fg)
  self.root.option_add('*TCombobox*Listbox.background',field);self.root.option_add('*TCombobox*Listbox.foreground',fg)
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
 def port_roster(self):
  # A roster plan is deliberately not passed to the single-package installer.
  self.preview_roster()
  if not self.preview:return
  messagebox.showinfo('Roster conversion — readiness review',
   str(self.preview['selectedCars'])+' cars selected.\n\n'+
   'Bulk conversion is still being implemented. No cars have been ported or installed. '+
   'Use One car to build a supported package now, or export this roster plan.\n\n'+
   'The bulk pipeline must allocate unique IDs and compose one cumulative database before it can safely install a roster.')
 def export(self):
  self.preview_roster()
  if not self.preview:return
  p=filedialog.asksaveasfilename(defaultextension='.json',initialfile='roster-preview.json')
  if p:Path(p).write_text(json.dumps(self.preview,indent=2),encoding='utf-8')
 def launch(self,args):self.launch_module('install_package',args)
 def launch_module(self,module,args,package=None):
  if self.busy:raise ValueError('Wait for the current operation to finish')
  self.busy=True;self.pending_package=package;self.activity.start(12)
  operation_output=Path(args[args.index('--output')+1]) if '--output' in args else None
  self.operation_module=module;self.operation_output=operation_output;self.progress_seen=set();self.progress_at=0
  self.write('Starting '+module.replace('_',' ')+'. Full details will be saved to a log.')
  def run():
   try:
    from worker_process import run as worker
    from build_feedback import save_feedback
    result=worker(module,args,capture_output=True)
    try:summary=save_feedback(module,result,operation_output)
    except Exception as error:summary='Could not save build summary: '+str(error)+'\n'+(result.stderr or result.stdout or '')[-4000:]
    self.events.put((result.returncode,summary))
   except Exception as e:self.events.put((1,str(e)))
  threading.Thread(target=run,daemon=True).start()
 def workshop(self):
  frame=self.buildtab;self.buildvars={key:tk.StringVar() for key in ['archive','output','name','media','tool','materials','runtime','thumbnails']}
  self.buildvars.update(game=self.game,database=self.source,mode=tk.StringVar(value='build'),sourceGame=tk.StringVar(value='FH6'))
  row=ttk.Frame(frame);row.pack(fill='x',pady=4)
  ttk.Label(row,text='1. Pick a car ZIP',font=('Segoe UI',17,'bold')).pack(side='left')
  ttk.Label(row,text='Source game').pack(side='left',padx=(30,6));ttk.Combobox(row,textvariable=self.buildvars['sourceGame'],values=['FH5','FH6'],state='readonly',width=8).pack(side='left')
  ttk.Label(frame,text='Choose an FH5 or FH6 car archive. Your original cars stay in the game.').pack(anchor='w',pady=4)
  labels=[('Source car ZIP','archive','file'),('Name shown in game','name',None)]
  for label,key,kind in labels:self.build_field(frame,label,key,kind)
  row=ttk.Frame(frame);row.pack(fill='x',pady=4);ttk.Label(row,text='Base car',width=25).pack(side='left');self.donor=tk.StringVar(value='Automatic compatible donor');self.donor_choices={};self.donor_box=ttk.Combobox(row,textvariable=self.donor,state='readonly',postcommand=self.load_donors);self.donor_box['values']=['Automatic compatible donor'];self.donor_box.pack(fill='x',expand=True)
  ttk.Label(frame,text='The base car supplies features we cannot translate yet. Leave it on Automatic unless testing a specific match.',wraplength=900).pack(anchor='w',pady=4)
  advanced=ttk.Frame(self.tabs,padding=12);self.tabs.add(advanced,text='Settings')
  self.dark_mode=tk.BooleanVar(value=False)
  ttk.Checkbutton(advanced,text='Dark mode',variable=self.dark_mode,command=self.change_appearance).pack(anchor='w',pady=6)
  ttk.Label(advanced,text='Set these once, then save your setup.',font=('Segoe UI',13,'bold')).pack(anchor='w',pady=8)
  ttk.Label(advanced,text='Requires Azimuth 0.9.10, .NET 8 and your source resources. Colocated conversion dependencies are detected automatically. Prepare FH2 runtime once before Add Car. Setup checks explain missing files; no game is launched.',wraplength=900).pack(anchor='w',pady=4)
  ttk.Button(advanced,text='Check conversion setup',command=self.check_setup).pack(anchor='w',pady=4)
  ttk.Button(advanced,text='Prepare FH2 runtime',command=self.prepare_game_runtime).pack(anchor='w',pady=4)
  ttk.Button(advanced,text='Undo / recover runtime setup',command=self.undo_game_runtime).pack(anchor='w',pady=4)
  ttk.Label(advanced,text='FH6 uses source data where supported. FH5 builds an experimental body/cabin preview with donor physics.',wraplength=900).pack(anchor='w',pady=6)
  for label,key,kind in [('FH2 game folder','game','folder'),('Readable source database','database','file'),('New car identity (advanced)','media',None),('New build folder','output','new')]:self.build_field(advanced,label,key,kind)
  for label,key,kind in [('ModelProbe tool DLL','tool','file'),('Source materials ZIP','materials','file'),('Texture runtime folder','runtime','folder'),('Source thumbnail ZIP (optional)','thumbnails','file')]:self.build_field(advanced,label,key,kind)
  ttk.Label(frame,text='2. Convert your car',font=('Segoe UI',17,'bold')).pack(anchor='w',pady=(24,8))
  self.result_status=tk.StringVar(value='First time? Set your game and conversion resources in Settings. Then choose a car ZIP and press Build car.')
  ttk.Label(frame,textvariable=self.result_status,wraplength=900).pack(anchor='w',pady=8)
  row=ttk.Frame(frame);row.pack(fill='x',pady=6)
  ttk.Button(row,text='Build car',style='Port.TButton',command=self.build_car).pack(side='left',padx=3)
  ttk.Button(row,text='Inspect only',command=self.inspect_car).pack(side='left',padx=12)
  ttk.Button(row,text='Build multiple ZIPs',command=self.build_many).pack(side='left',padx=6)
  ttk.Label(frame,text='3. Export or add to your game',font=('Segoe UI',17,'bold')).pack(anchor='w',pady=(24,8))
  ttk.Label(frame,text='Export saves a ZIP for later. Install adds the built car to the FH2 folder in Settings; close the game first.',wraplength=900).pack(anchor='w',pady=4)
  row=ttk.Frame(frame);row.pack(fill='x',pady=6)
  self.package_actions=[]
  for label,fn in [('Add package ZIP',self.import_portable),('Export package ZIP',self.export_package),('Verify',lambda:self.built_package('verify')),('Add Car',lambda:self.built_package('install')),('Undo Car Import',self.undo)]:
   button=ttk.Button(row,text=label,command=fn);button.pack(side='left',padx=3)
   if label not in ('Undo Car Import','Add package ZIP'):self.package_actions.append(button)
  self.set_result_actions(False)
  row=ttk.Frame(frame);row.pack(fill='x',pady=3);ttk.Button(row,text='Save setup',command=self.save_setup).pack(side='left',padx=3);ttk.Button(row,text='Load setup',command=self.load_setup).pack(side='left',padx=3);ttk.Button(row,text='Open results folder',command=self.open_results).pack(side='left',padx=3)
  for var in self.buildvars.values():var.trace_add('write',self.invalidate_result)
  self.donor.trace_add('write',self.invalidate_result)
 def set_result_actions(self,ready):
  for button in self.package_actions:button.configure(state='normal' if ready else 'disabled')
 def invalidate_result(self,*_):
  self.last_built=None;self.pending_package=None;self.set_result_actions(False)
  self.result_status.set('Settings changed. Build a fresh package for this car.')
 def close(self):
  if self.busy:messagebox.showinfo('Operation running','Wait for the current operation to finish before closing ForzaPort.');return
  self.root.destroy()
 def open_results(self):
  def run():
   path=getattr(self,'last_output',None)
   if path is None or not path.is_dir():raise ValueError('Run an inspection or build first')
   __import__('os').startfile(path)
  self.guard(run)
 def save_setup(self):
  path=filedialog.asksaveasfilename(title='Save workshop setup',defaultextension='.json',initialfile='ForzaPort-setup.json')
  if path:self.guard(lambda:Path(path).write_text(json.dumps(dict(schemaVersion=1,values={k:v.get()for k,v in self.buildvars.items()},donorId=self.donor_choices.get(self.donor.get())),indent=2),encoding='utf-8'))
 def load_setup(self,path=None):
  path=path or filedialog.askopenfilename(title='Load workshop setup',filetypes=[('Workshop setup','*.json')])
  if not path:return
  def run():
   data=json.loads(Path(path).read_text(encoding='utf-8'));self.last_built=None
   if data.get('schemaVersion')!=1 or not isinstance(data.get('values'),dict):raise ValueError('Unsupported workshop setup')
   for key,value in data['values'].items():
    if key in self.buildvars and isinstance(value,str):self.buildvars[key].set(value)
   output=self.buildvars['output'].get()
   if output and Path(output).exists():
    import datetime
    self.buildvars['output'].set(str(Path(output).with_name(Path(output).name+'-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S'))))
   if data.get('donorId') is not None:
    self.load_donors();label=next((k for k,v in self.donor_choices.items()if v==data['donorId']),None)
    if label:self.donor.set(label)
   self.write('Workshop setup loaded. Review the request before building.')
  self.guard(run)
 def build_field(self,frame,label,key,kind):
  row=ttk.Frame(frame);row.pack(fill='x',pady=2);ttk.Label(row,text=label,width=25).pack(side='left');ttk.Entry(row,textvariable=self.buildvars[key]).pack(side='left',fill='x',expand=True)
  if kind:ttk.Button(row,text='Browse',command=lambda:self.build_browse(key,kind)).pack(side='left',padx=(5,0))
 def build_browse(self,key,kind):
  if kind=='new':
   import datetime
   parent=filedialog.askdirectory(title='Choose where to keep new builds');value=str(Path(parent)/('ForzaPort-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S'))) if parent else ''
  else:value=filedialog.askdirectory() if kind=='folder' else filedialog.askopenfilename()
  if value:
   self.buildvars[key].set(value)
   if key=='archive':
    import re
    self.buildvars['media'].set(('FP_'+re.sub('[^A-Za-z0-9_]','_',Path(value).stem))[:64])
    self.buildvars['name'].set(Path(value).stem.replace('_',' '))
    import datetime
    parent=Path.home()/'Documents'/'Codex'/'ForzaPort Builds';parent.mkdir(parents=True,exist_ok=True)
    self.buildvars['output'].set(str(parent/(Path(value).stem+'-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f'))))
 def load_donors(self):
  if not self.game.get().strip():return
  try:
   from workshop_request import donors
   self.donor_choices={str(r['year'])+' '+r['media']+' ['+str(r['id'])+']':r['id'] for r in donors(self.game.get())};self.donor_box['values']=['Automatic compatible donor',*self.donor_choices]
  except Exception as e:self.write('Choose a valid FH2 folder to list donors: '+str(e))
 def check_setup(self):
  def run():
   from resource_preflight import check_setup
   result=check_setup({k:v.get() for k,v in self.buildvars.items()})
   self.write('Setup ready: supported Azimuth, media-override runtime, source resources, .NET 8, matching helper, steering library and texture runtime checked. Vehicle rendering/gameplay still requires testing.')
  self.guard(run)
 def prepare_game_runtime(self):
  def run():
   from game_runtime import bundled_folder,install,supported
   game=supported(self.buildvars['game'].get())
   try:payload=bundled_folder()
   except ValueError:
    chosen=filedialog.askdirectory(title='Select the supplied Runtime folder')
    if not chosen:return
    payload=Path(chosen)
   if not messagebox.askyesno('Prepare media overrides','Install the verified media-override runtime into '+str(game)+'? Close FH2 first. Existing proxies are never overwritten. A runtime receipt supports undo; no game executable, car or save is changed.'):return
   result=install(game,payload);self.write(json.dumps(result,indent=2))
  self.guard(run)
 def undo_game_runtime(self):
  def run():
   from game_runtime import undo
   chosen=filedialog.askopenfilename(title='Select runtime receipt.json',filetypes=[('Runtime receipt','*.json')])
   if not chosen:return
   if not messagebox.askyesno('Undo runtime','Remove the unchanged runtime files recorded in this receipt? Imported cars must be undone first.'):return
   self.write(json.dumps(undo(self.buildvars['game'].get(),chosen),indent=2))
  self.guard(run)
 def build_request(self):
  from workshop_request import prepare
  values={k:v.get()for k,v in self.buildvars.items()};values['donor']=self.donor_choices.get(self.donor.get());return prepare(values)
 def review_build(self):
  def run():
   request=self.build_request();self.write(request['summary']+'\nOutput: '+request['output'])
  self.guard(run)
 def build_car(self,mode='build'):
  if self.busy:messagebox.showinfo('Operation running','Wait for the current operation to finish.');return
  self.buildvars['mode'].set(mode)
  def run():
   request=self.build_request();self.last_built=None;self.result_status.set('Building in staging — your game files are unchanged.');self.last_output=Path(request['output']);self.write(request['summary']);self.launch_module(request['module'],request['args'],request['package'])
  self.guard(run)
 def build_many(self):
  if self.busy:return
  archives=filedialog.askopenfilenames(title='Choose FH6 car ZIPs for the build queue',filetypes=[('Car archives','*.zip')])
  if not archives:return
  parent=filedialog.askdirectory(title='Choose where to keep the queue builds')
  if not parent:return
  def run():
   import datetime
   values={k:v.get() for k,v in self.buildvars.items()}
   if values['sourceGame']!='FH6':raise ValueError('The build queue currently supports FH6 only')
   stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f');output=Path(parent)/('ForzaPort-Queue-'+stamp)
   request=Path(parent)/('ForzaPort-Queue-'+stamp+'.json')
   request.write_text(json.dumps(dict(values=values,archives=list(archives)),indent=2),encoding='utf-8')
   self.last_built=None;self.set_result_actions(False);self.last_output=output
   self.result_status.set('Building independent packages. Batch install/composition is not yet available.')
   self.launch_module('batch_build',['--request',str(request),'--output',str(output)])
  self.guard(run)
 def inspect_car(self):
  self.buildvars['mode'].set('inspect')
  try:self.build_car('inspect')
  finally:self.buildvars['mode'].set('build')
 def export_package(self):
  def run():
   if not self.last_built:raise ValueError('Build a package successfully first')
   destination=filedialog.asksaveasfilename(title='Export car package',initialfile=Path(self.last_built).parent.name+'.zip',defaultextension='.zip',filetypes=[('Car package ZIP','*.zip')])
   if destination:self.launch_module('export_package',['--package',str(self.last_built),'--destination',destination])
  self.guard(run)
 def built_package(self,mode):
  def run():
   if not self.last_built:raise ValueError('Build a package successfully first. Archive inspection does not create an installable car.')
   game=locate(self.game.get())
   if mode=='install' and not messagebox.askyesno('Install built package?',str(self.last_built)+'\n\nInstall into '+str(game)+'? Close the game first. Rollback backups will be created.'):return
   self.launch([mode,'--package',str(self.last_built),'--test-root',str(game),'--tool',self.buildvars['tool'].get()])
  self.guard(run)
 def import_portable(self):
  def run():
   game=locate(self.game.get());archive=filedialog.askopenfilename(title='Add converted car package',filetypes=[('Portable car ZIP','*.zip')])
   if archive and messagebox.askyesno('Add Car?', 'Add this car alongside the current roster? Close the game first. A rollback receipt will be saved.'):
    self.launch_module('portable_import',['--archive',archive,'--test-root',str(game),'--tool',self.buildvars['tool'].get()])
  self.guard(run)
 def package(self,mode):
  def run():
   game=locate(self.game.get());package=filedialog.askdirectory(title='Choose a sealed package folder')
   if not package:return
   if mode=='install' and not messagebox.askyesno('Install package?',f'Install this package into:\n{game}\n\nClose the game first. A backup receipt will be created.'):return
   self.launch([mode,'--package',package,'--test-root',str(game),'--tool',self.buildvars['tool'].get()])
  self.guard(run)
 def undo(self):
  def run():
   game=locate(self.game.get());receipt=filedialog.askopenfilename(title='Choose installation receipt',initialdir=str(game/'_forzaport-backups'),filetypes=[('Receipt','*.json')])
   if not receipt:return
   if messagebox.askyesno('Undo installation?',f'Restore the files recorded in this receipt?\n{receipt}\n\nLater file changes will block undo.'):
    args=['rollback','--test-root',str(game),'--receipt',receipt]
    operation=json.loads(Path(receipt).read_text())
    if operation.get('status')=='INSTALLING':
     self.launch(['recover','--test-root',str(game),'--receipt',receipt]);return
    if operation.get('format')=='incremental-car-v1':
     if not messagebox.askyesno('Confirm car is unused', 'Confirm this car is not owned or referenced by any save, tune or other mod. ForzaPort cannot prove save safety and will not edit saves. Continue with guarded removal?'):return
     args.append('--confirm-unused-car')
    self.launch(args)
  self.guard(run)
 def poll(self):
  if self.busy and time.monotonic()-getattr(self,'progress_at',0)>1:
   from build_feedback import new_progress
   try:
    for line in new_progress(getattr(self,'operation_output',None),self.progress_seen):self.write(line)
   except OSError:pass
   self.progress_at=time.monotonic()
  try:
   while True:
    code,text=self.events.get_nowait();self.busy=False;self.activity.stop()
    if code==0 and self.pending_package and (Path(self.pending_package)/'package.json').is_file():
     self.last_built=Path(self.pending_package);self.set_result_actions(True);self.result_status.set('Package ready: '+self.last_built.parent.name+'. Export or install separately.')
    if code!=0:self.result_status.set('Operation failed. Details below; a failed build is not installable.')
    if getattr(self,'operation_module',None)=='batch_build':self.result_status.set('Queue finished. Open results for successful packages and per-car failures. Nothing installed.')
    self.pending_package=None;self.write(text)
  except queue.Empty:pass
  self.root.after(100,self.poll)
if __name__=='__main__':
 if '--worker' in sys.argv:
  from worker_process import dispatch
  dispatch(sys.argv[sys.argv.index('--worker')+1:])
 elif '--installer' in sys.argv:
  import contextlib,io,traceback
  import install_package
  sys.argv.remove('--installer')
  # Windowed executables have no stdout; send worker output to an explicit file.
  marker=sys.argv.index('--worker-log');log=Path(sys.argv[marker+1]);del sys.argv[marker:marker+2]
  with log.open('w',encoding='utf-8') as stream,contextlib.redirect_stdout(stream),contextlib.redirect_stderr(stream):
   try:install_package.main()
   except Exception:traceback.print_exc();raise SystemExit(1)
 elif '--smoke-test' in sys.argv:
  import tempfile
  from build_feedback import summarise_operation
  root=tk.Tk();root.withdraw();app=App(root)
  with tempfile.TemporaryDirectory(prefix='forzaport-ui-smoke-') as tmp:
   Path(tmp,'conversion-coverage.json').write_text(json.dumps({'features':{'wheels':{'status':'PARTIAL'},'driver':{'status':'UNIMPLEMENTED'}}}),encoding='utf-8')
   app.events.put((0,summarise_operation('convert_car',0,tmp)));app.poll();root.update()
   console=app.log.get('1.0','end')
   if 'Wheels: partly converted' not in console or 'Driver placement: needs work' not in console:raise RuntimeError('Build feedback did not reach the console')
  root.destroy()
  Path(sys.argv[sys.argv.index('--smoke-test')+1]).write_text('UI_STARTED_AND_CLOSED',encoding='utf-8')
 else:
  root=tk.Tk();App(root);root.mainloop()
