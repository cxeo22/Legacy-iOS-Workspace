#!/usr/bin/env python3
"""Per-user application/menu/desktop shortcuts; no shell interpolation."""
import os,re,subprocess,sys
from pathlib import Path

def quoted(value):
 value=str(value)
 if '\n' in value or '\r' in value:raise ValueError('Launcher paths cannot contain line breaks.')
 for char in ('\\','"','`','$'):value=value.replace(char,'\\'+char)
 value=value.replace('\\','\\\\')
 return '"'+value.replace('%','%%')+'"'
def desktop_directory(home=None):
 home=Path(home or Path.home());config=home/'.config/user-dirs.dirs'
 if config.is_file():
  match=re.search(r'^XDG_DESKTOP_DIR="([^"\n]+)"',config.read_text(encoding='utf-8'),re.M)
  if match:
   value=match.group(1).replace('${HOME}',str(home)).replace('$HOME',str(home));path=Path(value)
   if path.is_absolute() and '$' not in value:return path
 return home/'Desktop'
def entry(root):
 root=Path(root).absolute();launcher=Path('/usr/share/legacy-ios-workspace/installer.py')
 if not launcher.is_file():launcher=root/'installer.py'
 return '[Desktop Entry]\nType=Application\nName=Legacy iOS Workspace\nComment=Open the graphical iOS device workspace\nExec=/usr/bin/python3 '+quoted(launcher)+' --launch\nIcon='+str(root/'assets/iphone-4.png')+'\nTerminal=false\nCategories=Utility;System;\nX-LegacyIOS-Managed=true\n'
def install(root,desktop=True,home=None):
 home=Path(home or Path.home());apps=Path(os.environ.get('XDG_DATA_HOME',str(home/'.local/share')))/'applications';apps.mkdir(parents=True,exist_ok=True);text=entry(root);menu=apps/'legacy-ios-kit-gui.desktop';menu.write_text(text,encoding='utf-8');menu.chmod(0o755);result=[menu]
 if desktop:
  folder=desktop_directory(home);folder.mkdir(parents=True,exist_ok=True);target=folder/'Legacy iOS Workspace.desktop';index=2
  while target.exists() and 'X-LegacyIOS-Managed=true' not in target.read_text(encoding='utf-8',errors='replace'):
   target=folder/f'Legacy iOS Workspace {index}.desktop';index+=1
  target.write_text(text,encoding='utf-8');target.chmod(0o755);result.append(target)
  try:subprocess.run(['gio','set',str(target),'metadata::trusted','true'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=5,check=False)
  except (OSError,subprocess.TimeoutExpired):pass
 return result
if __name__=='__main__':
 if sys.platform!='linux':raise SystemExit('Install this launcher from Linux.')
 for path in install(Path(__file__).absolute().parent):print(path)
