"""Structured device-service adapters. No shell, UI, or proprietary 3uTools code."""
import os,platform,shutil,subprocess,plistlib,re,json,time,zipfile,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
TOOLS={'idevicecrashreport','idevice_id','ideviceinfo','idevicepair','idevicediagnostics','ideviceinstaller','idevicebackup2','ideviceenterrecovery','irecovery','idevicescreenshot','ifuse','fusermount','fusermount3','ffmpeg'}
class BackendError(RuntimeError):pass

def valid_udid(value):
 if not re.fullmatch(r'[a-fA-F0-9-]{16,64}',value or ''):raise BackendError('Select one connected device before continuing.')
 return value

def plist_output(raw):
 if raw.startswith(b'bplist00'):return plistlib.loads(raw)
 begin=raw.find(b'<?xml')
 if begin<0:begin=raw.find(b'<plist')
 end=raw.rfind(b'</plist>')
 if begin<0 or end<begin:raise BackendError('The device service did not return a readable property list.')
 try:return plistlib.loads(raw[begin:end+8])
 except Exception as exc:raise BackendError('Invalid device-service response: '+str(exc)) from exc

def flatten(value,prefix=''):
 result={}
 if isinstance(value,dict):
  for k,v in value.items():result.update(flatten(v,prefix+'.'+str(k) if prefix else str(k)))
 elif isinstance(value,list):
  for i,v in enumerate(value):result.update(flatten(v,f'{prefix}[{i}]'))
 elif isinstance(value,bytes):result[prefix]=value.hex()
 else:result[prefix]=value
 return result

def battery_summary(data):
 flat=flatten(data)
 def field(*keys):
  for key in keys:
   for name,value in flat.items():
    if name.rsplit('.',1)[-1]==key:return value
  return None
 result={'Charge (%)':field('BatteryCurrentCapacity','BatteryCapacity'),'Cycle count':field('CycleCount'),'Design capacity (mAh)':field('DesignCapacity'),'Full-charge capacity (mAh)':field('NominalChargeCapacity','AppleRawMaxCapacity','FullChargeCapacity'),'Charging':field('BatteryIsCharging','IsCharging'),'Reported temperature (raw)':field('Temperature')}
 design=result['Design capacity (mAh)'];full=result['Full-charge capacity (mAh)']
 if isinstance(design,(int,float)) and not isinstance(design,bool) and design>0 and isinstance(full,(int,float)) and not isinstance(full,bool) and full>0:result['Calculated capacity ratio (%)']=round(full/design*100,1)
 # Unsupported data stays absent; it is never replaced by an invented zero or score.
 return {k:v for k,v in result.items() if v is not None}

def firmware_info(path):
 with zipfile.ZipFile(path) as z:
  e=z.getinfo('BuildManifest.plist')
  if e.file_size>32*1024*1024:raise BackendError('Firmware manifest exceeds the inspection limit.')
  data=plistlib.loads(z.read(e))
  return {'File':str(Path(path).resolve()),'iOS':data.get('ProductVersion'),'Build':data.get('ProductBuildVersion'),'Product types':data.get('SupportedProductTypes',[]),'Archive entries':len(z.infolist())}

def firmware_match(info,device):
 product=device.get('ProductType')
 if not product:return 'No device information loaded; compatibility unknown.'
 types=info.get('Product types',[])
 if not types:return 'Manifest does not report supported product types; compatibility unknown.'
 return ('Product type matches. Signing, SEP/baseband and restore eligibility are NOT verified.' if product in types else 'Product type does not match the selected device. Do not restore this IPSW.')

class Runner:
 def __init__(self,emit=lambda text:None):self.emit=emit
 def resolve(self,name):
  if name not in TOOLS:raise BackendError('This backend is not approved by the application.')
  if platform.system()!='Linux':raise BackendError('Device services in this build require Linux. No device action was started.')
  path=shutil.which(name)
  if path:return path
  base=ROOT/'engine'/'bin'/'linux'
  candidates=list(base.rglob(name)) if base.exists() else []
  for candidate in candidates:
   if candidate.is_file():
    with candidate.open('rb') as f:magic=f.read(4)
    if magic==b'\x7fELF':candidate.chmod(candidate.stat().st_mode|0o100);return str(candidate)
  raise BackendError(f'{name} is not installed. Open Setup to see the required Linux packages.')
 def call(self,name,args=(),timeout=25):
  exe=self.resolve(name);self.emit('Running '+name)
  try:r=subprocess.run([exe,*map(str,args)],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=timeout,env=dict(os.environ,LC_ALL='C.UTF-8'),shell=False)
  except subprocess.TimeoutExpired:raise BackendError(name+' timed out. Check the USB connection and device unlock/trust state. A timeout does not prove a device operation stopped safely.')
  if r.returncode:
   reason=(r.stderr+r.stdout).decode('utf-8','replace').strip()
   raise BackendError(reason[-6000:] or f'{name} exited with code {r.returncode}')
  self.emit(name+' completed');return r.stdout
 def selected(self,name,udid,args=(),timeout=25):return self.call(name,['-u',valid_udid(udid),*args],timeout)
 def discover(self):
  raw=self.call('idevice_id',['-l']).decode('utf-8','replace')
  return [line.strip() for line in raw.splitlines() if re.fullmatch(r'[a-fA-F0-9-]{16,64}',line.strip())]
 def info(self,udid):return plist_output(self.selected('ideviceinfo',udid,['-s','-x']))
 def battery(self,udid):
  records={};errors={}
  for source,tool,args in [('Lockdown battery','ideviceinfo',['-s','-x','-q','com.apple.mobile.battery']),('Battery IORegistry','idevicediagnostics',['ioregentry','AppleSmartBattery'])]:
   try:records[source]=plist_output(self.selected(tool,udid,args))
   except BackendError as exc:errors[source]=str(exc)
  if not records:raise BackendError('Battery data unavailable. '+ '; '.join(errors.values()))
  return {'Summary':battery_summary(records),'Reported data':records,'Unavailable sources':errors}
 def diagnostics(self,udid):return plist_output(self.selected('idevicediagnostics',udid,['diagnostics','All'],60))
 def storage(self,udid):return plist_output(self.selected('ideviceinfo',udid,['-s','-x','-q','com.apple.disk_usage']))
 def pair(self,udid):return self.selected('idevicepair',udid,['pair']).decode('utf-8','replace')
 def validate(self,udid):return self.selected('idevicepair',udid,['validate']).decode('utf-8','replace')
 def apps(self,udid):
  help_text=self.call('ideviceinstaller',['--help']).decode('utf-8','replace')
  args=['-l','-o','xml'] if '--list-apps' in help_text else ['list','--xml']
  data=plist_output(self.selected('ideviceinstaller',udid,args,60))
  if not isinstance(data,list):raise BackendError('The app service did not return an application list.')
  return data
 def install(self,udid,path):
  path=Path(path).resolve()
  if not path.is_file() or path.suffix.lower()!='.ipa':raise BackendError('Choose an existing IPA file.')
  h=self.call('ideviceinstaller',['--help']).decode('utf-8','replace');args=['-i',str(path)] if '--install ARCHIVE' in h else ['install',str(path)]
  return self.selected('ideviceinstaller',udid,args,1800).decode('utf-8','replace')
 def uninstall(self,udid,bundle):
  if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,254}',bundle or ''):raise BackendError('Select an app with a valid bundle identifier.')
  h=self.call('ideviceinstaller',['--help']).decode('utf-8','replace');args=['-U',bundle] if '--uninstall APPID' in h else ['uninstall',bundle]
  return self.selected('ideviceinstaller',udid,args,300).decode('utf-8','replace')
 def backup(self,udid,directory):
  valid_udid(udid);dest=Path(directory).resolve()/('ios-backup-'+time.strftime('%Y%m%d-%H%M%S')+'-'+str(time.time_ns())[-6:]);dest.mkdir(exist_ok=False)
  output=self.selected('idevicebackup2',udid,['backup','--full',str(dest)],None).decode('utf-8','replace')
  return {'Folder':str(dest),'Backend output':output,'Result':'Backend completed. Inspect the backup before relying on it.'}
 def restore_backup(self,udid,directory):
  dest=Path(directory).resolve()
  if not dest.is_dir():raise BackendError('Select an existing backup directory.')
  return self.selected('idevicebackup2',udid,['restore',str(dest)],None).decode('utf-8','replace')
 def reboot(self,udid):return self.selected('idevicediagnostics',udid,['restart']).decode('utf-8','replace')
 def shutdown(self,udid):return self.selected('idevicediagnostics',udid,['shutdown']).decode('utf-8','replace')
 def enter_recovery(self,udid):return self.call('ideviceenterrecovery',[valid_udid(udid)],60).decode('utf-8','replace')
 def recovery_info(self):return self.call('irecovery',['-q']).decode('utf-8','replace')
 def exit_recovery(self,ecid):
  try:value=int(ecid,16 if ecid.lower().startswith('0x') else 10)
  except (ValueError,AttributeError):raise BackendError('Enter a valid recovery ECID.')
  if not 0<value<2**64:raise BackendError('ECID must be a positive 64-bit value.')
  return self.call('irecovery',['-i',hex(value),'-n'],60).decode('utf-8','replace')
 def screenshot(self,udid,path):
  path=Path(path).resolve()
  if path.exists():raise BackendError('Choose a new output filename; existing files are preserved.')
  output=self.selected('idevicescreenshot',udid,[str(path)],60).decode('utf-8','replace')
  if not path.is_file():raise BackendError('The screenshot service did not create the requested file. '+output)
  return {'File':str(path),'Backend output':output}
 def ringtone(self,source,dest,start,duration):
  source=Path(source).resolve();dest=Path(dest).resolve()
  if not source.is_file():raise BackendError('Choose an existing audio file.')
  if source==dest or dest.exists():raise BackendError('Choose a new output filename.')
  if not 0<=float(start) or not 0<float(duration)<=30:raise BackendError('Choose a non-negative start and a duration up to 30 seconds.')
  self.call('ffmpeg',['-nostdin','-n','-ss',str(float(start)),'-i',str(source),'-t',str(float(duration)),'-vn','-c:a','aac','-b:a','192k','-f','ipod',str(dest)],300)
  return {'File':str(dest),'Duration requested (seconds)':float(duration),'Result':'Local ringtone file created. Device import is not implemented.'}

 def services(self,udid):
  data={};errors={}
  for name,domain in [('Battery service','com.apple.mobile.battery'),('Storage service','com.apple.disk_usage'),('iTunes service','com.apple.mobile.iTunes')]:
   try:data[name]=plist_output(self.selected('ideviceinfo',udid,['-s','-x','-q',domain]))
   except BackendError as exc:errors[name]=str(exc)
  return {'Services':data,'Unavailable':errors}
 def crash_reports(self,udid,directory):
  valid_udid(udid);parent=Path(directory).resolve()
  if not parent.is_dir():raise BackendError('Choose an existing destination directory.')
  dest=parent/('iphone-crash-reports-'+str(time.time_ns()));dest.mkdir(exist_ok=False)
  output=self.selected('idevicecrashreport',udid,['--keep',str(dest)],None).decode('utf-8','replace')
  return {'Folder':str(dest),'Result':'Copied crash reports; originals retained on the device.','Backend output':output}
