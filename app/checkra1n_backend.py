"""Official, checksum-pinned checkra1n integration; no exploit implementation."""
import hashlib,os,platform,shutil,tempfile,urllib.request
from pathlib import Path
from device_backend import BackendError
ROOT=Path(__file__).resolve().parent.parent
DIRECTORY=ROOT/'.tools/checkra1n'
HASHES={'x86_64':'dac9968939ea6e6bfbdedeb41d7e2579c4711dc2c5083f91dced66ca397dc51d','arm':'ff05dfb32834c03b88346509aec5ca9916db98de3019adf4201a2a6efe31e9f5','arm64':'43019a573ab1c866fe88edb1f2dd5bb38b0caf135533ee0d6e3ed720256b89d0','i486':'77779d897bf06021824de50f08497a76878c6d9e35db7a9c82545506ceae217e'}
VERSION='0.12.4 beta'
SOURCE='https://checkra.in/releases/0.12.4-beta'
def architecture():
 name=platform.machine().lower();result={'amd64':'x86_64','x86_64':'x86_64','aarch64':'arm64','arm64':'arm64','armv7l':'arm','armv6l':'arm','i386':'i486','i486':'i486','i586':'i486','i686':'i486'}.get(name)
 if not result:raise BackendError('No official checkra1n build is configured for this CPU: '+name)
 return result
def binary():return DIRECTORY/architecture()/'checkra1n'
def verified():
 path=binary()
 return path.is_file() and not path.is_symlink() and hashlib.sha256(path.read_bytes()).hexdigest()==HASHES[architecture()]
def download():
 if platform.system()!='Linux':raise BackendError('Download checkra1n from a real Linux session.')
 arch=architecture();digest=HASHES[arch];url=f'https://assets.checkra.in/downloads/linux/cli/{arch}/{digest}/checkra1n'
 class OfficialOnly(urllib.request.HTTPRedirectHandler):
  def redirect_request(self,*args,**kwargs):return None
 with urllib.request.build_opener(OfficialOnly).open(url,timeout=60) as response:data=response.read(32_000_001)
 if len(data)>32_000_000 or hashlib.sha256(data).hexdigest()!=digest:raise BackendError('checkra1n checksum verification failed. No binary installed.')
 path=binary();path.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as file:file.write(data);temp=Path(file.name)
 try:temp.chmod(0o700);temp.replace(path)
 finally:temp.unlink(missing_ok=True)
 return {'Version':VERSION,'Architecture':arch,'SHA256':digest,'Result':'Downloaded and verified; not executed.'}
def compatibility(info):
 product=info.get('ProductType','');version=info.get('ProductVersion','');reason='Read the device information first.'
 result={'Product':product or 'Not reported','iOS':version or 'Not reported','Eligible':False,'Status':reason}
 a7={'iPhone6,1','iPhone6,2',*[f'iPad4,{n}' for n in range(1,10)]}
 supported={*[f'iPhone7,{n}' for n in (1,2)],*[f'iPhone8,{n}' for n in (1,2,4)],*[f'iPhone9,{n}' for n in range(1,5)],*[f'iPhone10,{n}' for n in range(1,7)],'iPad5,1','iPad5,2','iPad5,3','iPad5,4','iPad6,3','iPad6,4','iPad6,7','iPad6,8','iPad6,11','iPad6,12',*[f'iPad7,{n}' for n in (1,2,3,4,5,6,11,12)],'iPod7,1','iPod9,1'}
 import re
 match=re.fullmatch(r'(\d+)\.(\d+)(?:\.(\d+))?',str(version))
 if not product or not match:return result
 major,minor=map(int,match.groups()[:2])
 if product in a7:reason='A7 is not supported by the official Linux release.'
 elif product not in supported:reason='Device is outside this integration’s verified model list.'
 elif major<12 or major>14:reason='This integration supports checkra1n’s iOS 12–14 range only.'
 elif product.startswith('iPhone10,') and major>=14:reason='A11 on iOS 14 has upstream passcode/BPR restrictions. Automatic launch is blocked; read official notes. No security setting is changed.'
 elif major==14 and minor>5:reason='Newer than iOS 14.5: untested-version bypass is not enabled. Consult official support.'
 else:reason='Within the configured model/iOS range. Upstream checks still decide; success is not guaranteed.';result['Eligible']=True
 result['Status']=reason;return result
def prepare(runner,target):
 if platform.system()!='Linux':raise BackendError('checkra1n runs on Linux, not in the Windows preview.')
 if sorted(runner.discover())!=[target]:raise BackendError('Connect only the selected iPhone in normal mode before launch. Unplug all other iOS devices.')
 status=compatibility(runner.info(target))
 if not status['Eligible']:raise BackendError(status['Status'])
 if not verified():raise BackendError('Download and verify checkra1n first.')
 sudo=shutil.which('sudo')
 if not sudo:raise BackendError('sudo is required for interactive USB permissions.')
 return [sudo,str(binary()),'-t']


def usb_modes(root=Path('/sys/bus/usb/devices')):
 if platform.system()!='Linux':return {'USB mode':'Requires Linux'}
 found=[]
 if not root.is_dir():return {'USB mode':'USB sysfs unavailable'}
 for device in root.iterdir():
  try:
   if (device/'idVendor').read_text().strip().lower()!='05ac':continue
   pid=int((device/'idProduct').read_text().strip(),16)
  except (OSError,ValueError):continue
  mode='DFU' if pid==0x1227 else 'Recovery' if 0x1280<=pid<=0x1283 else 'Normal / other Apple USB'
  found.append(mode)
 return {'USB mode':', '.join(found) if found else 'No Apple USB device detected','Apple USB device count':len(found)}

def environment():
 data={'Host':platform.system(),'Tool version':VERSION,'sudo available':bool(shutil.which('sudo')),'USB access':'The interactive session requests sudo; the GUI stays unprivileged.'}
 try:data['CPU build']=architecture();data['Binary verified']=verified()
 except BackendError as exc:data['CPU build']=str(exc);data['Binary verified']=False
 data.update(usb_modes());return data

def postflight(runner,target):
 info=runner.info(target);result={'Connection':'Normal-mode device service responded','Product':info.get('ProductType','Not reported'),'iOS':info.get('ProductVersion','Not reported')}
 try:runner.validate(target);result['Trust']='Existing pairing validated'
 except BackendError as exc:result['Trust']=str(exc)
 try:
  apps=runner.apps(target);known={'com.saurik.Cydia':'Cydia','org.coolstar.SileoStore':'Sileo','xyz.willy.Zebra':'Zebra'}
  names=[known[a.get('CFBundleIdentifier')] for a in apps if a.get('CFBundleIdentifier') in known]
  result['Package-manager apps']=', '.join(names) if names else 'None reported by the installation service'
 except BackendError as exc:result['Package-manager apps']='Unavailable: '+str(exc)
 result['Interpretation']='App presence and a normal USB connection do not prove that jailbreak privileges are active.'
 return result
