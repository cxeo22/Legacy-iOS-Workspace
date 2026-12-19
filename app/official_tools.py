"""Access the genuine installed 3uTools Linux app; no private API imitation."""
import platform,shutil
from pathlib import Path

def installed():
 if platform.system()!='Linux':return None
 for name in ('3uTools','3utools','3u-tools'):
  found=shutil.which(name)
  if found and Path(found).is_file():return str(Path(found).resolve())
 for name in ('/opt/3uTools/3uTools','/opt/3utools/3utools','/usr/bin/3uTools'):
  if Path(name).is_file() and __import__('os').access(name,__import__('os').X_OK):return name
 return None
