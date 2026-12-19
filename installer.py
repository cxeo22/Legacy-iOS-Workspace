#!/usr/bin/env python3
"""Graphical Linux installer/launcher. All Python dependencies live in a user venv."""
import hashlib,importlib.util,json,os,queue,re,shutil,signal,subprocess,sys,threading
from pathlib import Path
SOURCE=Path(__file__).resolve().parent

def version(root):
 try:
  value=json.loads((Path(root)/'release.json').read_text(encoding='utf-8-sig'))['version']
  if not re.fullmatch(r'v?\d+\.\d+\.\d+',value):raise ValueError('Invalid application version')
  return tuple(map(int,value.lstrip('v').split('.')))
 except (OSError,ValueError,KeyError):return (0,0,0)
def managed_root():return Path(os.environ.get('XDG_DATA_HOME',str(Path.home()/'.local/share')))/'legacy-ios-workspace'
def current(root):
 path=Path(root)/'current'
 return path.resolve() if path.is_dir() else None
def requirements_id(root):return hashlib.sha256((Path(root)/'requirements.txt').read_bytes()).hexdigest()[:16]
def ready(root):
 root=Path(root);marker=root/'.venv/.workspace-ready'
 return (root/'.venv/bin/python').is_file() and marker.is_file() and marker.read_text().strip()==requirements_id(root)
def copy_runtime(source,destination):
 source=Path(source);destination=Path(destination);destination.mkdir(parents=True,exist_ok=True)
 for name in ('app','assets','engine','installer.py','install-desktop.py','start-linux.sh','setup-linux.sh','install-device-services.sh','requirements.txt','release.json','README.md','LICENSE','THIRD-PARTY.md','CAPABILITIES.json','engine-sha256.json'):
  src=source/name;dest=destination/name
  if not src.exists():continue
  if name=='engine' and (dest.exists() or dest.is_symlink()):continue
  if src.is_dir():shutil.copytree(src,dest,dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__','*.pyc','saved','tmp*'))
  else:shutil.copy2(src,dest)
def link_shared(runtime,managed,old=None,source=None):
 # Keep downloaded tools and original-engine data shared across managed application upgrades.
 for relative,shared_name in (('engine','engine'),('.tools','tools')):
  target=managed/shared_name;link=runtime/relative
  if not target.exists():
   previous=(old/relative) if old else (source/relative) if source else None
   source=previous if previous and previous.is_dir() else link
   if source.is_dir():shutil.copytree(source,target,symlinks=True)
   else:target.mkdir(parents=True)
  if link.is_symlink():link.unlink()
  elif link.exists():shutil.rmtree(link)
  link.symlink_to(target,target_is_directory=True)
def apply_pending(root):
 if (root/'.updates/pending').is_dir():subprocess.run([sys.executable,str(root/'app/updater.py')],check=True,cwd=root)
def run_app(root):
 os.chdir(root);os.execv(str(root/'.venv/bin/python'),[str(root/'.venv/bin/python'),str(root/'app/main.py')])
def activate(managed,runtime):
 temp=managed/'current-new'
 if temp.exists() or temp.is_symlink():temp.unlink()
 temp.symlink_to(runtime,target_is_directory=True);temp.replace(managed/'current')
def create_shortcuts(managed,desktop):
 path=managed/'current/install-desktop.py';spec=importlib.util.spec_from_file_location('desktop_installer',path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module.install(managed/'current',desktop=desktop)
def gui(source,managed,old,launch):
 import tkinter as tk
 from tkinter import ttk,messagebox
 window=tk.Tk();window.title('Install Legacy iOS Workspace');window.geometry('660x420');window.configure(bg='#080808');window.minsize(590,390)
 style=ttk.Style();style.theme_use('clam');style.configure('TFrame',background='#080808');style.configure('TLabel',background='#080808',foreground='#eeeeee');style.configure('TCheckbutton',background='#080808',foreground='#eeeeee');style.configure('TButton',padding=12);style.map('TCheckbutton',background=[('active','#141414')],foreground=[('active','#eeeeee')]);frame=ttk.Frame(window,padding=28);frame.pack(fill='both',expand=True)
 ttk.Label(frame,text='Legacy iOS Workspace',font=('Sans',22,'bold')).pack(anchor='w');ttk.Label(frame,text='Install once. Open it from your application menu or desktop.',wraplength=580).pack(anchor='w',pady=(12,18));status=tk.StringVar(value='Internet is needed for the first setup. The application runs as your normal user.');ttk.Label(frame,textvariable=status,wraplength=580).pack(anchor='w',pady=8)
 desktop=tk.BooleanVar(value=True);check=ttk.Checkbutton(frame,text='Pin a launcher to my desktop / home screen',variable=desktop);check.pack(anchor='w',pady=12);bar=ttk.Progressbar(frame,mode='indeterminate');bar.pack(fill='x',pady=12);detail=tk.StringVar(value='Device tools are installed by the system package installer when using the .deb.');ttk.Label(frame,textvariable=detail,wraplength=580).pack(anchor='w',pady=8)
 messages=queue.Queue();cancel=threading.Event();state={'busy':False,'process':None,'installed':None};buttons=ttk.Frame(frame);buttons.pack(fill='x',side='bottom');start=ttk.Button(buttons,text=('Set up and open' if launch else 'Install'),command=lambda:begin());start.pack(side='left');close=ttk.Button(buttons,text='Cancel',command=lambda:cancel_install());close.pack(side='right')
 def command(args):
  proc=subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1,start_new_session=True);state['process']=proc
  for line in proc.stdout:
   if cancel.is_set():
    try:os.killpg(proc.pid,signal.SIGTERM)
    except ProcessLookupError:pass
   messages.put(('detail',line.strip()[-200:]))
  code=proc.wait();state['process']=None
  if cancel.is_set():raise InterruptedError('Setup canceled. You can open the installer again to retry.')
  if code:raise RuntimeError('A dependency setup step failed. Check your internet connection and available disk space, then retry.')
 def work(pin):
  try:
   managed.mkdir(parents=True,exist_ok=True)
   existing=current(managed)
   if existing and version(existing)>=version(source):runtime=existing
   else:
    runtime=managed/'versions'/('.'.join(map(str,version(source))));copy_runtime(source,runtime);link_shared(runtime,managed,existing,source)
   required=runtime/'requirements.txt';env=managed/'environments'/requirements_id(runtime)
   marker=env/'.workspace-ready'
   if not marker.is_file() or marker.read_text().strip()!=requirements_id(runtime):
    if shutil.disk_usage(managed).free<2_000_000_000:raise RuntimeError('At least 2 GB of free space is needed for setup.')
    messages.put(('status','Setting up the app’s private Python environment…'));command([sys.executable,'-m','venv',str(env)]);messages.put(('status','Downloading the graphical interface dependencies…'));command([str(env/'bin/python'),'-m','pip','install','--no-input','--disable-pip-version-check','-r',str(required)])
    marker.write_text(requirements_id(runtime),encoding='utf-8')
   if cancel.is_set():raise InterruptedError('Setup canceled.')
   link=runtime/'.venv'
   if link.is_symlink():link.unlink()
   elif link.exists():raise RuntimeError('An unmanaged Python environment exists in this installation. Choose the installed application entry instead.')
   link.symlink_to(env,target_is_directory=True);activate(managed,runtime);create_shortcuts(managed,pin);messages.put(('done',runtime))
  except Exception as exc:messages.put(('error',str(exc)))
 def begin():
  if state['installed']:window.destroy();run_app(state['installed']);return
  state['busy']=True;start.config(state='disabled');check.config(state='disabled');bar.start(12);cancel.clear();threading.Thread(target=work,args=(desktop.get(),),daemon=True).start()
 def cancel_install():
  if not state['busy']:window.destroy();return
  if messagebox.askyesno('Cancel setup?','Stop this setup? Existing installations and personal data are preserved.'):
   cancel.set();proc=state['process']
   if proc and proc.poll() is None:
    try:os.killpg(proc.pid,signal.SIGTERM)
    except ProcessLookupError:pass
   status.set('Canceling setup…')
 def poll():
  try:
   while True:
    kind,value=messages.get_nowait()
    if kind=='status':status.set(value)
    elif kind=='detail':detail.set(value)
    elif kind=='error':bar.stop();state['busy']=False;start.config(state='normal');check.config(state='normal');status.set('Setup did not finish.');detail.set(value)
    elif kind=='done':
     bar.stop();state['busy']=False;state['installed']=value;status.set('Installed. The app is in your application menu.');detail.set('Desktop shortcut added. If your desktop asks, choose Allow Launching.' if desktop.get() else 'You can launch it from the application menu.');start.config(state='normal',text='Open app');close.config(text='Close')
     if launch:window.destroy();run_app(value);return
  except queue.Empty:pass
  if window.winfo_exists():window.after(100,poll)
 window.protocol('WM_DELETE_WINDOW',cancel_install);window.after(100,poll);window.mainloop()
def main():
 if sys.platform!='linux':raise SystemExit('This installer is for Linux.')
 if hasattr(os,'geteuid') and os.geteuid()==0:raise SystemExit('Open the app as your normal desktop user, not root.')
 managed=managed_root();existing=current(managed);launch='--launch' in sys.argv
 if existing:
  apply_pending(existing)
  if launch and version(existing)>=version(SOURCE) and ready(existing):run_app(existing)
 gui(SOURCE,managed,existing,launch)
if __name__=='__main__':main()
