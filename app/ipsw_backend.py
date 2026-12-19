"""Batch IPSW downloads. Catalog metadata from IPSW.me, bytes from Apple only."""
from dataclasses import dataclass
from pathlib import Path
import hashlib,json,os,re,shutil,tempfile,threading,time,urllib.parse,urllib.request
APPLE_HOSTS={'updates.cdn-apple.com','updates-http.cdn-apple.com','appldnld.apple.com','secure-appldnld.apple.com'}
def product_id(value):
 if not re.fullmatch(r'(?:iPhone|iPad|iPod)\d+,\d+',value or ''):raise ValueError('Choose an iPhone/iPad/iPod product identifier, such as iPhone10,6.')
 return value
def apple_url(url,upgrade=False):
 parts=urllib.parse.urlsplit(url)
 if upgrade and parts.scheme=='http':parts=parts._replace(scheme='https')
 if parts.scheme!='https' or parts.hostname not in APPLE_HOSTS or parts.username or parts.password or parts.port not in (None,443):raise ValueError('Firmware downloads must come directly from an allowed Apple HTTPS host.')
 return urllib.parse.urlunsplit(parts)
class AppleRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,req,fp,code,msg,headers,newurl):return super().redirect_request(req,fp,code,msg,headers,apple_url(newurl))
def catalog_json(path):
 class NoRedirect(urllib.request.HTTPRedirectHandler):
  def redirect_request(self,*args):return None
 req=urllib.request.Request('https://api.ipsw.me/v4/'+path,headers={'User-Agent':'Legacy-iOS-Workspace'})
 with urllib.request.build_opener(NoRedirect).open(req,timeout=30) as response:data=response.read(8_000_001)
 if len(data)>8_000_000:raise ValueError('Firmware catalog exceeded the size limit.')
 return json.loads(data)
@dataclass(frozen=True)
class Firmware:
 product:str
 version:str
 build:str
 size:int
 signed:bool
 url:str
 algorithm:str
 checksum:str
 date:str=''
 def __post_init__(self):
  product_id(self.product);apple_url(self.url)
  if not isinstance(self.size,int) or isinstance(self.size,bool) or not 0<self.size<=32_000_000_000:raise ValueError('Invalid IPSW file size.')
  if self.algorithm not in ('sha256','sha1') or not re.fullmatch('[a-fA-F0-9]{'+('64' if self.algorithm=='sha256' else '40')+'}',self.checksum):raise ValueError('Firmware catalog has no supported integrity checksum.')
  for value in (self.version,self.build):
   if not re.fullmatch('[A-Za-z0-9 ._()-]{1,80}',value):raise ValueError('Invalid firmware version/build.')
 @property
 def filename(self):return self.product+'_'+re.sub('[^A-Za-z0-9._-]','_',self.version)+'_'+re.sub('[^A-Za-z0-9._-]','_',self.build)+'.ipsw'
def devices():
 data=catalog_json('devices?type=ipsw');return sorted([(item['identifier'],item['name']) for item in data if isinstance(item,dict) and re.fullmatch(r'(?:iPhone|iPad|iPod)\d+,\d+',item.get('identifier',''))],key=lambda item:item[1].casefold())
def firmwares(product):
 product_id(product);data=catalog_json('device/'+urllib.parse.quote(product,safe=',')+'?type=ipsw');result=[];skipped=0
 for item in data.get('firmwares',[]):
  try:
   checksum=item.get('sha256sum') or item.get('sha1sum');algorithm='sha256' if item.get('sha256sum') else 'sha1'
   result.append(Firmware(product,item['version'],item['buildid'],item['filesize'],item.get('signed') is True,apple_url(item['url'],True),algorithm,checksum,item.get('releasedate') or ''))
  except (ValueError,TypeError,KeyError):skipped+=1
 return {'Name':data.get('name',product),'Records':result,'Skipped':skipped}
def digest_file(path,algorithm,cancel):
 digest=hashlib.new(algorithm)
 with Path(path).open('rb') as file:
  while chunk:=file.read(4*1024*1024):
   if cancel.is_set():raise InterruptedError('Download canceled.')
   digest.update(chunk)
 return digest.hexdigest()
def download_one(item,directory,cancel,progress):
 directory=Path(directory).resolve()
 if not directory.is_dir():raise ValueError('Choose an existing destination folder.')
 final=directory/item.filename
 if final.is_symlink():raise ValueError('Destination is a symbolic link; choose another folder.')
 if final.exists():
  if final.is_file() and final.stat().st_size==item.size and digest_file(final,item.algorithm,cancel).lower()==item.checksum.lower():return 'Already downloaded and verified'
  raise FileExistsError('A different file already exists; it was preserved.')
 digest=hashlib.new(item.algorithm);received=0;temporary=None;reserved=False;last_emit=0
 try:
  with tempfile.NamedTemporaryFile(prefix='.ipsw-',suffix='.part',dir=directory,delete=False) as file:
   temporary=Path(file.name);req=urllib.request.Request(apple_url(item.url),headers={'User-Agent':'Legacy-iOS-Workspace'})
   with urllib.request.build_opener(AppleRedirect).open(req,timeout=30) as response:
    apple_url(response.geturl())
    while chunk:=response.read(1024*1024):
     if cancel.is_set():raise InterruptedError('Download canceled.')
     received+=len(chunk)
     if received>item.size:raise ValueError('Download exceeded the expected file size.')
     file.write(chunk);digest.update(chunk)
     if time.monotonic()-last_emit>.25 or received==item.size:progress(received,item.size);last_emit=time.monotonic()
  if cancel.is_set():raise InterruptedError('Download canceled.')
  if received!=item.size or digest.hexdigest().lower()!=item.checksum.lower():raise ValueError('Firmware size or checksum mismatch. No final IPSW was installed.')
  # Reserve the filename without overwriting an existing file, then publish the verified temp file.
  with final.open('xb'):pass
  reserved=True;os.replace(temporary,final);reserved=False
  return 'Downloaded and checksum verified'
 finally:
  if temporary:temporary.unlink(missing_ok=True)
  if reserved and final.exists() and final.stat().st_size==0:final.unlink()
def batch(items,directory,cancel=None,emit=lambda *args:None):
 cancel=cancel or threading.Event();directory=Path(directory).resolve();items=tuple(items)
 if not items:raise ValueError('Select at least one IPSW.')
 if len({item.filename for item in items})!=len(items):raise ValueError('Duplicate firmware selections.')
 required=sum(item.size for item in items if not (directory/item.filename).exists())
 if shutil.disk_usage(directory).free<required+16_000_000:raise ValueError('Not enough free space for the selected IPSWs.')
 result=[]
 for item in items:
  if cancel.is_set():break
  emit(item.filename,'Downloading',0,item.size)
  try:
   status=download_one(item,directory,cancel,lambda current,total:emit(item.filename,'Downloading',current,total));result.append({'File':item.filename,'Status':status});emit(item.filename,status,item.size,item.size)
  except InterruptedError:emit(item.filename,'Canceled',0,item.size);break
  except Exception as exc:result.append({'File':item.filename,'Status':'Failed: '+str(exc)});emit(item.filename,'Failed: '+str(exc),0,item.size)
 return {'Folder':str(directory),'Files':result,'Canceled':cancel.is_set()}
