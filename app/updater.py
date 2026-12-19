"""GitHub release updates. Validate downloads before staging; preserve user data."""
import hashlib,json,re,shutil,stat,tempfile,urllib.request,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
CONFIG=ROOT/'release.json'
ASSET='Legacy-iOS-Linux-UI.zip'
ALLOWED={'app','assets'}
FILES={'requirements.txt','setup-linux.sh','start-linux.sh','install-desktop.py','install-device-services.sh','LICENSE','README.md','THIRD-PARTY.md','CAPABILITIES.json','release.json','installer.py','Install Legacy iOS.desktop'}
def allowed(path):
 p=Path(path)
 return not p.is_absolute() and '..' not in p.parts and '\\' not in str(path) and ':' not in str(path) and (p.parts[0] in ALLOWED or str(p) in FILES)
def fetch(url,limit):
 if not url.startswith('https://'):raise ValueError('HTTPS required')
 with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Legacy-iOS-Workspace','Accept':'application/vnd.github+json'}),timeout=30) as r:
  if not r.url.startswith('https://'):raise ValueError('Insecure redirect')
  data=r.read(limit+1)
 if len(data)>limit:raise ValueError('Download exceeds limit')
 return data
def latest():
 config=json.loads(CONFIG.read_text(encoding="utf-8-sig"));repo=config['repository']
 if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+',repo):raise ValueError('Invalid repository')
 release=json.loads(fetch('https://api.github.com/repos/'+repo+'/releases/latest',2_000_000))
 return {'current':config['version'],'version':release['tag_name'],'available':release['tag_name']!=config['version'],'assets':release['assets'],'repository':repo}
def stage(release):
 assets={a['name']:a['browser_download_url'] for a in release['assets']}
 prefix='https://github.com/'+release['repository']+'/releases/download/'
 for name in (ASSET,'SHA256SUMS.txt'):
  if name not in assets or not assets[name].startswith(prefix):raise ValueError('Missing or invalid release asset: '+name)
 sums=fetch(assets['SHA256SUMS.txt'],100_000).decode();expected=None
 for line in sums.splitlines():
  parts=line.split()
  if len(parts)==2 and parts[1].lstrip('*')==ASSET:expected=parts[0]
 if not expected or not re.fullmatch('[a-fA-F0-9]{64}',expected):raise ValueError('Missing SHA256 checksum')
 data=fetch(assets[ASSET],150_000_000)
 if hashlib.sha256(data).hexdigest().lower()!=expected.lower():raise ValueError('Update checksum mismatch')
 pending=ROOT/'.updates'/'pending';pending.parent.mkdir(exist_ok=True)
 with tempfile.TemporaryDirectory(dir=pending.parent) as tmp:
  tmp=Path(tmp);archive=tmp/'download.zip';archive.write_bytes(data);content=tmp/'content';content.mkdir();count=0;total=0;seen=set()
  with zipfile.ZipFile(archive) as z:
   for info in z.infolist():
    name=info.filename
    if name.startswith('Legacy-iOS-Linux-UI/'):name=name[len('Legacy-iOS-Linux-UI/'):]
    if not name or info.is_dir():continue
    if not allowed(name):continue
    if stat.S_ISLNK(info.external_attr>>16):raise ValueError('Symlink in update')
    if name in seen:raise ValueError('Duplicate update file')
    seen.add(name);total+=info.file_size
    if total>200_000_000:raise ValueError('Expanded update too large')
    target=content/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(z.read(info));count+=1
  if not (content/'app/main.py').is_file():raise ValueError('Incomplete update')
  config=json.loads((content/'release.json').read_text(encoding='utf-8-sig'))
  if config['version']!=release['version'] or config['repository']!=release['repository']:raise ValueError('Release identity mismatch')
  if pending.exists():raise ValueError('An update is already waiting for restart')
  shutil.move(str(content),str(pending))
 return 'Update downloaded and verified. Close the app and open it again to apply.'
def apply_pending():
 pending=ROOT/'.updates/pending'
 if not pending.is_dir():return
 backup=ROOT/'.updates'/('backup-'+__import__('time').strftime('%Y%m%d-%H%M%S'));backup.mkdir(parents=True);changed=[]
 try:
  for source in sorted(pending.rglob('*')):
   if not source.is_file():continue
   rel=source.relative_to(pending)
   if source.is_symlink() or not allowed(rel.as_posix()):raise ValueError('Invalid pending path')
   target=ROOT/rel
   if any(p.is_symlink() for p in [target,*target.parents] if p!=ROOT.parent):raise ValueError('Symlink destination')
   existed=target.exists()
   if existed:
    old=backup/rel;old.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(target,old)
   changed.append((rel,existed));target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,target)
   if target.suffix=='.sh':target.chmod(target.stat().st_mode|0o111)
 except Exception:
  for rel,existed in reversed(changed):
   if existed:shutil.copy2(backup/rel,ROOT/rel)
   else:(ROOT/rel).unlink(missing_ok=True)
  raise
 shutil.move(str(pending),str(backup/'applied'))
if __name__=='__main__':apply_pending()
