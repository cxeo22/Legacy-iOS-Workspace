"""Read-only AFC media browsing and selected local exports via ifuse."""
import os,platform,shutil,tempfile
from pathlib import Path
from device_backend import BackendError,valid_udid
ROOT=Path(__file__).resolve().parent.parent
MOUNTS=ROOT/'.mounts'
class Media:
 def __init__(self,path,target):self.path=Path(path);self.target=valid_udid(target)
 @classmethod
 def connect(cls,runner,target,bundle=''):
  valid_udid(target)
  import re
  if bundle and not re.fullmatch('[A-Za-z0-9][A-Za-z0-9._-]{0,254}',bundle):raise BackendError('Choose a valid app bundle identifier.')
  if platform.system()!='Linux':raise BackendError('Media mounting requires Linux and ifuse.')
  # Ensure an unmount utility exists before establishing the mount.
  tool='fusermount3'
  try:runner.resolve(tool)
  except BackendError:tool='fusermount';runner.resolve(tool)
  MOUNTS.mkdir(exist_ok=True);path=Path(tempfile.mkdtemp(prefix='iphone-',dir=MOUNTS))
  try:
   runner.call('ifuse',[str(path),'-u',target,'-o','ro']+(['--documents',bundle] if bundle else []),30)
   if not os.path.ismount(path):raise BackendError('ifuse did not create a mounted media filesystem.')
   session=cls(path,target);session.unmount_tool=tool;return session
  except Exception:
   if not os.path.ismount(path):path.rmdir()
   raise
 def resolve(self,relative=''):
  root=self.path.resolve();source=root/relative
  if Path(relative).is_absolute() or '..' in Path(relative).parts:raise BackendError('Choose a path inside the mounted media folder.')
  if source.is_symlink() or not source.resolve().is_relative_to(root):raise BackendError('Links outside the media folder cannot be opened or exported.')
  return source
 def list(self,relative=''):
  folder=self.resolve(relative)
  if not folder.is_dir():raise BackendError('This folder is not available through the media service.')
  result=[]
  for source in folder.iterdir():
   if source.is_symlink():continue
   try:result.append({'name':source.name,'folder':source.is_dir(),'size':None if source.is_dir() else source.stat().st_size,'path':source.relative_to(self.path).as_posix()})
   except OSError:continue
  return sorted(result,key=lambda item:(not item['folder'],item['name'].casefold()))
 def export(self,relative,destination):
  source=self.resolve(relative);dest=Path(destination).resolve()
  if dest.is_relative_to(self.path.resolve()):raise BackendError('Choose a destination on your computer.')
  if dest.exists():raise BackendError('Choose a new destination; existing files are preserved.')
  if not source.exists():raise BackendError('Selected item is no longer available.')
  dest.parent.mkdir(parents=True,exist_ok=True)
  if source.is_file():
   with source.open('rb') as src,dest.open('xb') as out:shutil.copyfileobj(src,out)
  elif source.is_dir():
   # Never follow device-controlled links, even within recursively exported folders.
   for current,dirs,files in os.walk(source,followlinks=False):
    for name in dirs+files:
     if (Path(current)/name).is_symlink():raise BackendError('Folder contains links; select individual files instead.')
   shutil.copytree(source,dest,symlinks=True)
  else:raise BackendError('Only regular files and folders can be exported.')
  return {'Exported to':str(dest),'Source':'Selected AFC media item','Result':'Local copy completed; device was not changed.'}
 def disconnect(self,runner):
  if os.path.ismount(self.path):
   runner.call(getattr(self,'unmount_tool','fusermount3'),['-u',str(self.path)],30)
  if os.path.ismount(self.path):raise BackendError('Media is still mounted. Close applications using it and retry.')
  if self.path.is_dir():self.path.rmdir()
  return 'Media disconnected.'
