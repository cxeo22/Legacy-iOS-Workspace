import argparse,hashlib,json,tarfile,zipfile
from pathlib import Path
root=Path(__file__).resolve().parent.parent
PACKAGE='Legacy-iOS-Linux-UI'
parser=argparse.ArgumentParser();parser.add_argument('--version');args=parser.parse_args()
if args.version:
 p=root/'release.json';config=json.loads(p.read_text(encoding='utf-8-sig'));config['version']=args.version;p.write_text(json.dumps(config,indent=2)+'\n',encoding='utf-8')
def include(p):
 rel=p.relative_to(root)
 if rel.parts[0]=='qa' and p.name not in ('package.py','check_qt_webengine.py','inject_gemini.py','build_deb.py','check_installer_gui.py'):return False
 return p.is_file() and not p.is_symlink() and not any(s.startswith('.qa-') or s in ('.git','.mounts','.tools','.private','.venv','.updates','__pycache__','saved') for s in rel.parts) and p.suffix!='.pyc' and not p.name.startswith('preview-qt') and p.name!='qt-3d-check.json' and p.name not in ('finish.py','repair.py','fix_path.py')
files=[p for p in root.rglob('*') if include(p)]
outputs=[]
for kind in ('zip','tar.gz'):
 dest=root.parent/(PACKAGE+'.'+kind)
 if kind=='zip':
  with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED) as z:
   for p in files:z.write(p,PACKAGE+'/'+p.relative_to(root).as_posix())
 else:
  with tarfile.open(dest,'w:gz') as t:
   for p in files:
    name=PACKAGE+'/'+p.relative_to(root).as_posix();info=t.gettarinfo(str(p),arcname=name)
    if p.suffix in ('.sh','.desktop') or p.name in ('main.py','session_runner.py'):info.mode|=0o111
    with p.open('rb') as f:t.addfile(info,f)
 outputs.append(dest)
(root.parent/'SHA256SUMS.txt').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.name+'\n' for p in outputs),encoding='utf-8')
print('Packaged',len(files),'files; QA dependencies and user data excluded.')
