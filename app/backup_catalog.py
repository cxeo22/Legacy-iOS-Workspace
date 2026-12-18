"""Bounded, local-only backup metadata catalog; never claims backup validity."""
from pathlib import Path
import plistlib

def catalog(directory):
 root=Path(directory).resolve()
 if not root.is_dir():raise ValueError('Choose an existing backup parent folder.')
 candidates=[root]
 for depth in range(2):
  for folder in list(candidates):
   if len(folder.relative_to(root).parts)!=depth:continue
   for child in folder.iterdir():
    if len(candidates)>=1000:break
    if child.is_dir() and not child.is_symlink() and len(candidates)<1000:candidates.append(child)
 output=[]
 for folder in candidates:
  data={};errors=[]
  for name in ('Info.plist','Manifest.plist','Status.plist'):
   file=folder/name
   if not file.is_file() or file.is_symlink():continue
   try:
    if file.stat().st_size>4_000_000:raise ValueError('Metadata too large')
    value=plistlib.loads(file.read_bytes())
    if not isinstance(value,dict):raise ValueError('Expected a metadata dictionary')
    data[name]=value
   except Exception:errors.append(name+' unreadable')
  if not data and not errors:continue
  info=data.get('Info.plist',{});manifest=data.get('Manifest.plist',{});status=data.get('Status.plist',{})
  output.append({'Folder':str(folder),'Device':info.get('Device Name','Not reported'),'Model':info.get('Product Type','Not reported'),'iOS':info.get('Product Version','Not reported'),'Date':str(info.get('Last Backup Date',status.get('Date','Not reported'))),'Encrypted':manifest.get('IsEncrypted','Not reported'),'Snapshot state':status.get('SnapshotState','Not reported'),'Notes':'; '.join(errors) or 'Metadata only; backup content not verified'})
 return output
