#!/usr/bin/env python3
"""Create a per-user desktop launcher, with properly escaped Exec arguments."""
import os,sys
from pathlib import Path
if sys.platform!='linux':raise SystemExit('Install this launcher from Linux.')
root=Path(__file__).resolve().parent
if any(c in str(root) for c in '\r\n'):raise SystemExit('Folder names containing newlines are unsupported.')
def quoted(value):
    for c in ('\\','"','`','$'):value=value.replace(c,'\\'+c)
    return '"'+value.replace('%','%%')+'"'
location=Path(os.environ.get('XDG_DATA_HOME',str(Path.home()/'.local/share')))/'applications'
location.mkdir(parents=True,exist_ok=True)
text='[Desktop Entry]\nType=Application\nName=Legacy iOS Kit GUI\nComment=Original Legacy iOS Kit engine with a Linux Qt workspace\nExec=/bin/bash '+quoted(str(root/'start-linux.sh'))+'\nIcon='+str(root/'assets/iphone-4.png')+'\nTerminal=false\nCategories=Utility;System;\n'
p=location/'legacy-ios-kit-gui.desktop';p.write_text(text);p.chmod(0o755);print('Installed:',p)
