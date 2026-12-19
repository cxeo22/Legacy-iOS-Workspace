"""Build a Debian-family installer from the already-filtered release ZIP."""
import hashlib,io,json,re,shutil,subprocess,tarfile,tempfile,zipfile
from pathlib import Path,PurePosixPath
root=Path(__file__).resolve().parent.parent;config=json.loads((root/'release.json').read_text(encoding='utf-8-sig'));version=config['version'].lstrip('v')
if not re.fullmatch(r'\d+\.\d+\.\d+',version):raise SystemExit('Invalid package version')
output=root.parent/f'Legacy-iOS-Workspace_{version}_all.deb'
with tempfile.TemporaryDirectory(prefix='ios-deb-') as folder:
 stage=Path(folder);stage.chmod(0o755);payload=stage/'usr/share/legacy-ios-workspace';payload.mkdir(parents=True)
 with zipfile.ZipFile(root.parent/'Legacy-iOS-Linux-UI.zip') as archive:
  for info in archive.infolist():
   path=PurePosixPath(info.filename)
   if path.parts[0]!='Legacy-iOS-Linux-UI' or '..' in path.parts:raise ValueError('Unexpected archive path')
   relative=Path(*path.parts[1:])
   if not relative.parts or info.is_dir():continue
   target=payload/relative;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(archive.read(info))
 wrapper=stage/'usr/bin/legacy-ios-workspace';wrapper.parent.mkdir(parents=True);wrapper.write_text('#!/bin/sh\nexec /usr/bin/python3 /usr/share/legacy-ios-workspace/installer.py --launch "$@"\n');wrapper.chmod(0o755)
 apps=stage/'usr/share/applications';apps.mkdir(parents=True);(apps/'legacy-ios-kit-gui.desktop').write_text('[Desktop Entry]\nType=Application\nName=Legacy iOS Workspace\nComment=Graphical iOS device workspace\nExec=legacy-ios-workspace\nIcon=legacy-ios-workspace\nTerminal=false\nCategories=Utility;System;\n')
 docs=stage/'usr/share/doc/legacy-ios-workspace';docs.mkdir(parents=True);shutil.copy2(root/'LICENSE',docs/'copyright');shutil.copy2(root/'THIRD-PARTY.md',docs/'THIRD-PARTY.md')
 icons=stage/'usr/share/pixmaps';icons.mkdir(parents=True);shutil.copy2(root/'assets/iphone-4.png',icons/'legacy-ios-workspace.png')
 control=stage/'DEBIAN';control.mkdir();dependencies='python3 (>= 3.10), python3-venv, python3-tk, ca-certificates, libc6 (>= 2.34), libglib2.0-0t64 | libglib2.0-0, libxkbcommon0, libxkbcommon-x11-0, libxcb-cursor0, libxcb-icccm4, libxcb-image0, libxcb-keysyms1, libxcb-randr0, libxcb-render-util0, libxcb-xfixes0, libxcb-shape0, libegl1, libgl1, libdbus-1-3, libnss3, libxss1, libasound2t64 | libasound2, libimobiledevice-utils, usbmuxd, ideviceinstaller, libirecovery-utils, ifuse, ffmpeg'
 (control/'control').write_text(f'Package: legacy-ios-workspace\nVersion: {version}\nArchitecture: all\nMaintainer: cxeo22 <cxeo22@users.noreply.github.com>\nDepends: {dependencies}\nSection: utils\nPriority: optional\nHomepage: https://github.com/cxeo22/Legacy-iOS-Workspace\nDescription: Graphical Linux iOS device workspace\n Installs a graphical first-run setup and application-menu launcher.\n Python UI dependencies are installed per user from PyPI on first launch.\n Internet is required for the first setup.\n')
 subprocess.run(['dpkg-deb','--build','--root-owner-group',str(stage),str(output)],check=True)
result=subprocess.run(['dpkg-deb','--fsys-tarfile',str(output)],stdout=subprocess.PIPE,check=True)
with tarfile.open(fileobj=io.BytesIO(result.stdout)) as package:
 root_entry=next(item for item in package.getmembers() if item.name in ('.','./'))
 if root_entry.mode!=0o755:raise SystemExit('Unexpected package root directory permissions')
with (root.parent/'SHA256SUMS.txt').open('a',encoding='utf-8') as sums:sums.write(hashlib.sha256(output.read_bytes()).hexdigest()+'  '+output.name+'\n')
print('Built installer:',output.name)
