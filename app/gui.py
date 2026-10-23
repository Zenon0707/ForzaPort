"""Single-archive desktop. Workers own conversion; this module never launches FH2."""
import datetime
import json
import os
from pathlib import Path
import queue
import re
import sys
import threading
import tkinter as tk
from tkinter import ttk,filedialog,messagebox
import zipfile


class App:
    def __init__(self,root):
        self.root=root;root.title('ForzaPort');root.geometry('920x720');root.minsize(780,600)
        self.busy=False;self.events=queue.Queue();self.last_built=None;self.last_output=None;self.generation=0
        self.home=Path(os.environ.get('LOCALAPPDATA',str(Path.home())))/'ForzaPort'
        self.home.mkdir(parents=True,exist_ok=True);self.settings_file=self.home/'settings.json'
        defaults=dict(archive='',game='',database='',materials='',tool='',runtime='',thumbnails='',sourceGame='FH6',
                      builds=str(Path.home()/'Documents/ForzaPort Builds'),name='',media='',resources='',experimentalSteering='0')
        saved={}
        if self.settings_file.is_file():
            try:
                saved=json.loads(self.settings_file.read_text());defaults.update({k:v for k,v in saved.items() if k in defaults and isinstance(v,str)})
            except (ValueError,OSError):pass
        if getattr(sys,'frozen',False):
            from bundle_resources import discover
            colocated=Path(sys.executable).resolve().parent/'Dependencies'
            moved=saved.get('_bundle')!=str(Path(sys.executable).resolve().parent)
            if (moved or not defaults['resources']) and colocated.is_dir():defaults['resources']=str(colocated)
            for key,value in discover(sys.executable).items():
                if moved or not defaults[key] or not Path(defaults[key]).exists():defaults[key]=value
        self.values={k:tk.StringVar(value=v) for k,v in defaults.items()};self.dark=tk.BooleanVar(value=bool(saved.get('_darkMode',True)))
        shell=ttk.Frame(root,padding=20);shell.pack(fill='both',expand=True)
        ttk.Label(shell,text='ForzaPort',font=('Segoe UI',24,'bold')).pack(anchor='w',pady=(0,12))
        self.tabs=ttk.Notebook(shell);self.tabs.pack(fill='both',expand=True)
        convert=ttk.Frame(self.tabs,padding=18);settings=ttk.Frame(self.tabs,padding=18)
        self.tabs.add(convert,text='Convert');self.tabs.add(settings,text='Settings')
        ttk.Label(convert,text='Choose a car archive',font=('Segoe UI',18,'bold')).pack(anchor='w',pady=(5,14))
        row=ttk.Frame(convert);row.pack(fill='x');ttk.Entry(row,textvariable=self.values['archive']).pack(side='left',fill='x',expand=True)
        ttk.Button(row,text='Choose ZIP',command=self.choose_archive).pack(side='left',padx=(8,0))
        ttk.Label(convert,text='Source archive → converted package. Existing package → add to game.').pack(anchor='w',pady=10)
        style=ttk.Style(root);style.configure('Primary.TButton',font=('Segoe UI',17,'bold'),padding=(20,14))
        self.primary=ttk.Button(convert,text='Convert archive',style='Primary.TButton',command=lambda:self.guard(self.convert))
        self.primary.pack(anchor='w',pady=12)
        self.status=tk.StringVar(value='Set your folders once in Settings, then choose an archive.')
        ttk.Label(convert,textvariable=self.status,wraplength=790).pack(anchor='w',pady=12)
        row=ttk.Frame(convert);row.pack(anchor='w');self.export_button=ttk.Button(row,text='Export ZIP',command=lambda:self.guard(self.export))
        self.export_button.pack(side='left',padx=(0,8));self.add_button=ttk.Button(row,text='Add to game',command=lambda:self.guard(self.add))
        self.add_button.pack(side='left');self.result_buttons(False)
        row=ttk.Frame(convert);row.pack(anchor='w',pady=16)
        ttk.Button(row,text='Undo / recover import',command=lambda:self.guard(self.undo)).pack(side='left',padx=(0,8))
        ttk.Button(row,text='Open results',command=self.open_results).pack(side='left')
        self.field(settings,'FH2 / Azimuth folder','game','folder')
        self.field(settings,'Source resources folder','resources','resources')
        row=ttk.Frame(settings);row.pack(fill='x',pady=4);ttk.Label(row,text='Source game',width=25).pack(side='left')
        ttk.Combobox(row,textvariable=self.values['sourceGame'],values=['FH6','FH5'],state='readonly',width=10).pack(side='left')
        self.field(settings,'Builds folder','builds','folder')
        row=ttk.Frame(settings);row.pack(anchor='w',pady=10)
        ttk.Button(row,text='Check setup',command=lambda:self.guard(self.check_setup)).pack(side='left',padx=(0,8))
        ttk.Button(row,text='Prepare / update runtime',command=lambda:self.guard(self.prepare_runtime)).pack(side='left',padx=(0,8))
        ttk.Button(row,text='Save settings',command=lambda:self.guard(self.save)).pack(side='left')
        ttk.Label(settings,text='Azimuth 0.9.10. Standard runtime: official Extra Options 0.2.98. No game is launched.',wraplength=770).pack(anchor='w',pady=5)
        self.advanced=ttk.Frame(settings);self.advanced_visible=False
        ttk.Button(settings,text='Advanced resource paths',command=self.toggle_advanced).pack(anchor='w',pady=4)
        for title,key in [('Readable source database','database'),('Source Materials.zip','materials'),('ModelProbe.dll','tool'),('Texture runtime folder','runtime'),('Optional thumbnails','thumbnails')]:
            self.field(self.advanced,title,key,'folder' if key=='runtime' else 'file')
        ttk.Checkbutton(settings,text='Dark mode',variable=self.dark,command=self.theme).pack(anchor='w',pady=4)
        ttk.Checkbutton(settings,text='Experimental suspension / steering (requires runtime preparation)',variable=self.values['experimentalSteering'],onvalue='1',offvalue='0').pack(anchor='w',pady=4)
        self.activity=ttk.Progressbar(shell,mode='indeterminate');self.activity.pack(fill='x',pady=(10,4))
        ttk.Label(shell,text='Activity').pack(anchor='w');self.log=tk.Text(shell,height=8,wrap='word',font=('Consolas',9));self.log.pack(fill='both',expand=False)
        for value in self.values.values():value.trace_add('write',self.invalidate)
        root.protocol('WM_DELETE_WINDOW',self.close);self.theme();root.after(100,self.poll)

    def field(self,parent,title,key,kind):
        row=ttk.Frame(parent);row.pack(fill='x',pady=3);ttk.Label(row,text=title,width=25).pack(side='left')
        ttk.Entry(row,textvariable=self.values[key]).pack(side='left',fill='x',expand=True)
        ttk.Button(row,text='Browse',command=lambda:self.browse(key,kind)).pack(side='left',padx=(6,0))

    def browse(self,key,kind):
        if self.busy:return
        selected=filedialog.askdirectory() if kind in ('folder','resources') else filedialog.askopenfilename()
        if not selected:return
        self.values[key].set(selected)
        if kind=='resources':
            from bundle_resources import discover
            root=Path(selected)
            for k,v in discover(root/'App/ForzaPort.exe').items():self.values[k].set(v)
            for k,relative in [('database','gamedbRC.decrypted.sqlite'),('materials','Materials.zip'),('tool','ModelProbe.dll')]:
                if (root/relative).is_file():self.values[k].set(str(root/relative))

    def choose_archive(self):
        if self.busy:return
        selected=filedialog.askopenfilename(title='Choose source car or converted package',filetypes=[('Archives','*.zip')])
        if not selected:return
        self.values['archive'].set(selected)
        self.primary.configure(text='Add package to game' if self.is_package(selected) else 'Convert archive')
        self.status.set(Path(selected).name+' selected.')

    @staticmethod
    def is_package(path):
        with zipfile.ZipFile(path) as archive:return 'registration-delta.json' in archive.namelist() and 'package.json' in archive.namelist()

    def invalidate(self,*_):
        self.generation+=1;self.last_built=None;self.result_buttons(False)

    def result_buttons(self,enabled):
        for button in (self.export_button,self.add_button):button.configure(state='normal' if enabled and not self.busy else 'disabled')

    def save(self):
        data={k:v.get() for k,v in self.values.items() if k not in ('archive','name','media')}
        data['_darkMode']=self.dark.get()
        if getattr(sys,'frozen',False):data['_bundle']=str(Path(sys.executable).resolve().parent)
        self.settings_file.write_text(json.dumps(data,indent=2));self.write('Settings saved for this Windows user.')

    def check_setup(self):
        from resource_preflight import check_setup
        result=check_setup({k:v.get() for k,v in self.values.items()});self.save()
        self.write('Setup verified. '+result['gameRuntime']['profile']+'. Gameplay is tested separately.')

    def prepare_runtime(self):
        from game_runtime import bundled_folder,supported,install
        target=supported(self.values['game'].get())
        experimental=self.values['experimentalSteering'].get()=='1'
        try:payload=bundled_folder(experimental)
        except ValueError:
            chosen=filedialog.askdirectory(title='Choose the supplied Runtime folder')
            if not chosen:return
            payload=Path(chosen)
        label='the experimental ForzaPort steering overlay on Extra Options 0.2.98' if experimental else 'official Extra Options 0.2.98'
        if messagebox.askyesno('Prepare runtime',f'Prepare {label} for {target}? Close FH2 first. Experimental steering is not gameplay-verified and does not add rear steering. Known runtimes have backup/undo; unknown mods are refused. Game executables and saves are preserved.'):
            result=install(target,payload,experimental=experimental);self.write(json.dumps(result,indent=2));return result
        return None

    def ensure_runtime(self):
        from game_runtime import check,PROXY_SHA256,supported,experimental_hash
        game=supported(self.values['game'].get())
        from roster_plan import MOUNT
        from zip_manifest import check_shared_routes
        check_shared_routes(game/MOUNT)
        try:
            result=check(game)
            wanted=experimental_hash() if self.values['experimentalSteering'].get()=='1' else PROXY_SHA256
            if result['proxySHA256']==wanted:return
        except ValueError:pass
        if not self.prepare_runtime():raise ValueError('Runtime preparation was cancelled; no import will start')

    def convert(self):
        if self.busy:return
        archive=self.values['archive'].get()
        if not archive:raise ValueError('Choose a car ZIP first')
        if self.is_package(archive):return self.add_archive(archive)
        from workshop_request import prepare
        values={k:v.get() for k,v in self.values.items()}
        self.ensure_runtime()
        from resource_preflight import check_setup
        check_setup(values)
        parent=Path(values['builds']).expanduser();parent.mkdir(parents=True,exist_ok=True)
        name=Path(archive).stem;values.update(mode='build',media=('FP_'+re.sub('[^A-Za-z0-9_]','_',name))[:64],
            name=name.replace('_',' '),output=str(parent/(name+'-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f'))))
        request=prepare(values);self.save();self.last_output=Path(request['output'])
        self.launch(request['module'],request['args'],request['package'])

    def add_archive(self,archive):
        from roster_plan import locate
        game=locate(self.values['game'].get())
        self.ensure_runtime()
        if messagebox.askyesno('Add package',f'Add this package to {game}? Close FH2 first. A receipt and rollback backup will be saved.'):
            self.launch('portable_import',['--archive',archive,'--test-root',str(game),'--tool',self.values['tool'].get()])

    def add(self):
        if not self.last_built:raise ValueError('Convert an archive first')
        from roster_plan import locate
        game=locate(self.values['game'].get())
        self.ensure_runtime()
        if messagebox.askyesno('Add to game',f'Add the converted package to {game}? Close FH2 first. A receipt supports guarded undo.'):
            self.launch('install_package',['install','--package',str(self.last_built),'--test-root',str(game),'--tool',self.values['tool'].get()])

    def export(self):
        if not self.last_built:raise ValueError('Convert an archive first')
        selected=filedialog.asksaveasfilename(title='Export converted car',defaultextension='.zip',initialfile=self.last_built.parent.name+'.zip')
        if selected:self.launch('export_package',['--package',str(self.last_built),'--destination',selected])

    def choose_undo_receipt(self,game):
        from receipt_history import history
        rows=history(game);choice=[]
        window=tk.Toplevel(self.root);window.configure(background='#202124' if self.dark.get() else '#f0f0f0');window.title('Installed cars and undo history');window.geometry('1000x440');window.transient(self.root)
        ttk.Label(window,text='Select an installed car to undo. Removed cars and Undo records are history only.',padding=12).pack(anchor='w')
        tree=ttk.Treeview(window,columns=('number','date','vehicle','status'),show='headings',selectmode='browse')
        for key,title,width in [('number','Operation #',90),('date','Date / time',205),('vehicle','Vehicle',280),('status','Status',360)]:
            tree.heading(key,text=title);tree.column(key,width=width)
        tree.pack(fill='both',expand=True,padx=12)
        lookup={}
        for index,row in enumerate(rows):
            key=str(index);lookup[key]=row;tree.insert('', 'end',iid=key,values=(f"#{row['number']:04d}",row['date'],row['vehicle'],row['status']))
        buttons=ttk.Frame(window,padding=12);buttons.pack(fill='x')
        def select():
            selected=tree.selection()
            if selected and lookup[selected[0]]['action']:
                choice.append(lookup[selected[0]]['path']);window.destroy()
        button=ttk.Button(buttons,text='Undo selected car',command=select,state='disabled');button.pack(side='left')
        def changed(event=None):
            selected=tree.selection();row=lookup[selected[0]] if selected else None
            button.configure(state='normal' if row and row['action'] else 'disabled',text='Recover interrupted operation' if row and row['action']=='recover' else 'Undo selected car')
        tree.bind('<<TreeviewSelect>>',changed)
        def other():
            path=filedialog.askopenfilename(parent=window,title='Advanced: runtime or recovery receipt',initialdir=str(game/'_forzaport-backups'),filetypes=[('Receipt','*.json')])
            if path:choice.append(path);window.destroy()
        ttk.Button(buttons,text='Other receipt...',command=other).pack(side='left',padx=8)
        ttk.Button(buttons,text='Cancel',command=window.destroy).pack(side='right')
        window.grab_set();self.root.wait_window(window)
        return choice[0] if choice else None

    def undo(self):
        if self.busy:return
        from roster_plan import locate
        game=locate(self.values['game'].get())
        selected=self.choose_undo_receipt(game)
        if not selected:return
        receipt=json.loads(Path(selected).read_text());self.write('Selected '+receipt.get('displayName',receipt.get('mediaName','receipt'))+' | '+receipt.get('status','unknown')+' | '+str(selected));mode='recover' if receipt.get('status')=='INSTALLING' else 'rollback'
        from install_package import validate_undo_selection
        validate_undo_selection(receipt)
        if receipt.get('format')=='forzaport-runtime-v1':
            from game_runtime import undo
            if messagebox.askyesno('Undo runtime','Restore the runtime recorded in this receipt? Dependent imports and newer changes block removal.'):
                self.write(json.dumps(undo(game,selected),indent=2))
            return
        if not messagebox.askyesno('Guarded undo','Confirm this car is not owned/referenced by saves, tunes or another mod. Saves will not be edited. Receipt ownership checks may refuse removal. Continue?'):return
        args=[mode,'--test-root',str(game),'--receipt',selected]
        if mode=='rollback' and receipt.get('format')=='incremental-car-v1':args.append('--confirm-unused-car')
        from receipt_history import history
        entry=next((r for r in history(game) if r['path']==str(Path(selected))),{})
        label=('Recover' if mode=='recover' else 'Undo')+'-operation-'+str(entry.get('number',receipt.get('operationNumber','unknown')))+'-'+receipt.get('mediaName','receipt')
        self.launch('install_package',args,log_label=label)

    def launch(self,module,args,package=None,log_label=None):
        if self.busy:raise ValueError('Wait for the current operation')
        self.busy=True;self.activity.start();self.primary.configure(state='disabled');self.result_buttons(False)
        generation=self.generation;self.status.set('Working. Details are recorded below.');self.write('Starting '+(log_label or module.replace('_',' ')))
        output=Path(args[args.index('--output')+1]) if '--output' in args else None
        def worker():
            try:
                from worker_process import run
                from build_feedback import save_feedback
                result=run(module,args,capture_output=True);summary=save_feedback(module,result,output,log_label=log_label)
                logs=self.home/'logs';logs.mkdir(exist_ok=True)
                (logs/(datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')+'.log')).write_text((result.stdout or '')+'\n'+(result.stderr or ''),encoding='utf-8')
                self.events.put((result.returncode,summary,package,generation))
            except Exception as exc:self.events.put((1,str(exc),None,generation))
        threading.Thread(target=worker,daemon=True).start()

    def poll(self):
        try:
            while True:
                code,text,package,generation=self.events.get_nowait();self.busy=False;self.activity.stop();self.primary.configure(state='normal')
                if code==0 and package and generation==self.generation:
                    self.last_built=Path(package);self.status.set('Package built. Export it or add it to your game. Gameplay testing is still required.')
                elif code:self.status.set('Operation refused or failed. Read the details below; no successful result is claimed.')
                else:self.status.set('Operation completed. See the receipt or exported file in the details.')
                self.result_buttons(self.last_built is not None);self.write(text)
        except queue.Empty:pass
        self.root.after(100,self.poll)

    def write(self,text):self.log.insert('end',str(text)+'\n');self.log.see('end')
    def guard(self,fn):
        try:return fn()
        except Exception as exc:self.write(str(exc));messagebox.showerror('ForzaPort',str(exc))
    def open_results(self):
        path=self.last_output or Path(self.values['builds'].get())
        if path.is_dir():os.startfile(path)
    def toggle_advanced(self):
        self.advanced_visible=not self.advanced_visible
        if self.advanced_visible:
            self.advanced.pack(fill='x',pady=4);self.root.geometry('920x900')
        else:self.advanced.pack_forget()
    def theme(self):
        bg,fg,field=('#202124','#eeeeee','#303238') if self.dark.get() else ('#f0f0f0','#202124','#ffffff')
        style=ttk.Style(self.root);style.theme_use('clam');style.configure('.',background=bg,foreground=fg,fieldbackground=field)
        style.map('TCombobox',fieldbackground=[('readonly',field)],foreground=[('readonly',fg)])
        style.configure('Treeview',background=field,fieldbackground=field,foreground=fg,rowheight=24)
        style.configure('Treeview.Heading',background=bg,foreground=fg)
        style.map('Treeview',background=[('selected','#355779' if self.dark.get() else '#cce5ff')],foreground=[('selected','#ffffff' if self.dark.get() else '#101010')])
        style.map('Treeview.Heading',background=[('active',field)],foreground=[('active',fg)])
        self.root.configure(background=bg);self.log.configure(background=field,foreground=fg,insertbackground=fg)
    def close(self):
        if self.busy:messagebox.showinfo('Operation running','Let the active operation finish before closing.');return
        self.root.destroy()
