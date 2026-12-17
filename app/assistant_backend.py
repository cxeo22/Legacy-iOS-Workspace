"""Reviewed assistant plans. Model output never becomes executable code."""
import json,os,re,threading,urllib.request,urllib.error
from dataclasses import dataclass
ACTIONS={
 'discover':('Find connected devices','Read USB device list','No device changes'),
 'device_info':('Read device information','Read selected iPhone information','No device changes'),
 'battery':('Check battery','Read reported battery measurements','No device changes'),
 'storage':('Check storage','Read data-volume capacity and free space','No device changes'),
 'diagnostics':('Run diagnostics','Request device service diagnostics','No device changes'),
 'validate_pairing':('Check Trust connection','Validate existing host pairing','No device changes'),
 'pair_device':('Repair Trust connection','Create a pairing for this computer; approve Trust on the iPhone','Changes host/device pairing'),
 'restart_device':('Restart iPhone','Restart only the selected iPhone','Interrupts activity on the iPhone'),
 'check_updates':('Check app updates','Read latest release from cxeo22/Legacy-iOS-Workspace','Contacts GitHub'),
 'download_update':('Download app update','Download and checksum-verify latest GitHub ZIP; stage for next launch','Writes .updates; app files change next launch'),
}
DEVICE_ACTIONS=set(ACTIONS)-{'discover','check_updates','download_update'}
@dataclass(frozen=True)
class Plan:
 actions:tuple
 target:str=''
 def __post_init__(self):
  if not isinstance(self.actions,tuple) or not 1<=len(self.actions)<=8:raise ValueError('Choose between 1 and 8 supported actions.')
  if any(not isinstance(a,str) or a not in ACTIONS for a in self.actions):raise ValueError('The AI requested an unsupported action. Nothing was run.')
  if len(set(self.actions))!=len(self.actions):raise ValueError('Repeated actions are not accepted.')
  if any(a in DEVICE_ACTIONS for a in self.actions):
   from device_backend import valid_udid
   valid_udid(self.target)
 def lines(self):return [f'{i}. {ACTIONS[a][0]} — {ACTIONS[a][1]}. {ACTIONS[a][2]}.' for i,a in enumerate(self.actions,1)]
def parse_plan(raw,target=''):
 if not isinstance(raw,str) or len(raw)>20000:raise ValueError('Invalid AI response.')
 raw=raw.strip()
 if raw.startswith('```'):raw=re.sub(r'^```(?:json)?\s*|\s*```$','',raw)
 data=json.loads(raw)
 if not isinstance(data,dict) or set(data)!={'actions'} or not isinstance(data['actions'],list):raise ValueError('Expected an action list; no commands were run.')
 return Plan(tuple(data['actions']),target)
def local_plan(topic,target=''):
 plans={'Check my iPhone':('validate_pairing','device_info','battery','storage','diagnostics'),'Fix Trust connection':('pair_device','validate_pairing','device_info'),'Download latest app update':('check_updates','download_update')}
 if topic not in plans:raise ValueError('Choose a built-in plan or use AI for a custom request.')
 return Plan(plans[topic],target)
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*args,**kwargs):return None

def generate(prompt,key='',model='gpt-6.3-astra',target='',provider='OpenAI'):
 if provider not in ('OpenAI','Gemini'):raise ValueError('Choose OpenAI or Gemini.')
 env_name='GEMINI_API_KEY' if provider=='Gemini' else 'OPENAI_API_KEY'
 key=key.strip() or os.environ.get(env_name,'').strip()
 if provider=='Gemini' and not key:key=os.environ.get('GOOGLE_API_KEY','').strip()
 if not key:raise ValueError('Add your provider API key or choose a local plan. No AI key is configured.')
 if not prompt.strip() or len(prompt)>6000:raise ValueError('Enter a request of up to 6,000 characters.')
 if not re.fullmatch('[A-Za-z0-9._-]{1,100}',model):raise ValueError('Invalid model ID.')
 instructions=('Return only JSON with exactly one key actions, an array of at most 8 unique action IDs. Never return code, shell, URLs, or arguments. Use only supported actions that match the user request. Do not add pairing, restart, or downloads unless requested. If the request cannot be done, return {"actions":[]}. A selected device is '+('available' if target else 'not available')+'. Supported actions: '+json.dumps(ACTIONS))
 payload={'model':model,'instructions':instructions,'input':prompt,'max_output_tokens':2000,'store':False}
 url='https://api.openai.com/v1/responses';headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'}
 if provider=='Gemini':
  url='https://generativelanguage.googleapis.com/v1beta/models/'+model+':generateContent'
  headers={'x-goog-api-key':key,'Content-Type':'application/json'}
  payload={'systemInstruction':{'parts':[{'text':instructions}]},'contents':[{'role':'user','parts':[{'text':prompt}]}],'generationConfig':{'maxOutputTokens':2000,'responseMimeType':'application/json'}}
 req=urllib.request.Request(url,data=json.dumps(payload).encode(),headers=headers,method='POST')
 try:
  with urllib.request.build_opener(NoRedirect).open(req,timeout=90) as r:
   data=r.read(1_000_001)
  if len(data)>1_000_000:raise ValueError('AI response exceeded the size limit.')
  data=json.loads(data)
 except urllib.error.HTTPError as exc:raise ValueError(f'AI service returned HTTP {exc.code}. Check your API key, model access and quota.') from None
 except (urllib.error.URLError,TimeoutError):raise ValueError('Could not reach the AI service. Check your connection.') from None
 output=''.join(p.get('text','') for item in data.get('output',[]) if item.get('type')=='message' for p in item.get('content',[]) if p.get('type')=='output_text')
 if provider=='Gemini':
  candidates=data.get('candidates',[])
  output=''.join(p.get('text','') for p in (candidates[0].get('content',{}).get('parts',[]) if candidates else []) if not p.get('thought'))
 return parse_plan(output,target)

def execute(plan,runner,approved=False,cancel=None,emit=lambda *args:None):
 if approved is not True:raise ValueError('Review and approve the plan first.')
 # Revalidate immutable action IDs at the execution boundary.
 Plan(plan.actions,plan.target)
 cancel=cancel or threading.Event();results={}
 for index,action in enumerate(plan.actions):
  if cancel.is_set():emit(index,'Skipped — stopped');break
  emit(index,'Running')
  try:
   if action=='discover':result=runner.discover()
   elif action in ('device_info','battery','storage','diagnostics','validate_pairing','pair_device','restart_device'):
    method={'device_info':'info','validate_pairing':'validate','pair_device':'pair','restart_device':'reboot'}.get(action,action);result=getattr(runner,method)(plan.target)
   else:
    from updater import latest,stage
    release=latest()
    result=stage(release) if action=='download_update' and release['available'] else ('Already up to date.' if action=='download_update' else {k:release[k] for k in ('current','version','available')})
   results[action]=result;emit(index,'Done')
  except Exception:
   emit(index,'Failed — remaining steps stopped');raise
 return results
