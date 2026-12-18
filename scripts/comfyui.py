import urllib.request as u,urllib.parse as url,json,os,uuid,mimetypes
from pathlib import Path
port=int(os.getenv('VF_COMFY_PORT','8188'))
if not 0<port<65536:raise ValueError('本地端口无效')
BASE='http://127.0.0.1:'+str(port)
def call(path,data=None,media='application/json',raw=False):
 if isinstance(data,dict):data=json.dumps(data).encode()
 req=u.Request(BASE+path,data,{'Content-Type':media})
 with u.urlopen(req,timeout=60) as response:
  return response.read() if raw else json.load(response)
def upload(f):
 sep=uuid.uuid4().hex;name=uuid.uuid4().hex+f.suffix.lower()
 prefix=f'--{sep}\r\nContent-Disposition: form-data; name="image"; filename="{name}"\r\nContent-Type: {mimetypes.guess_type(name)[0]}\r\n\r\n'
 return call('/upload/image',prefix.encode()+f.read_bytes()+f'\r\n--{sep}--\r\n'.encode(),'multipart/form-data; boundary='+sep)
def validate(graph):
 info=call('/object_info')
 for node in graph.values():
  kind=node['class_type']
  if kind not in info:raise ValueError('缺少节点 '+kind)
  for k in ('unet_name','clip_name','vae_name'):
   if k not in node['inputs']:continue
   options=info[kind]['input']['required'][k]
   versions=options[0] if isinstance(options[0],list) else options[1].get('options',[])
   if node['inputs'][k] not in versions:raise ValueError('缺少配套模型 '+node['inputs'][k])
 queue=call('/queue')
 if queue.get('queue_running') or queue.get('queue_pending'):raise ValueError('本地队列有任务，暂不提交')
def submit_data(graph):
 return call('/prompt',dict(prompt=graph,client_id=str(uuid.uuid4())))
def history(token):
 job=call('/history/'+token).get(token)
 if job and job.get('status',{}).get('status_str')=='error':raise ValueError('本地任务失败，先查历史')
 return {'ready':bool(job and job.get('outputs')),'job':job}
def download(token,target):
 items=history(token)['job']['outputs']
 result=[]
 for item in items.values():
  for group in item.values():
   if not isinstance(group,list):continue
   for rec in group:
    if isinstance(rec,dict) and str(rec.get('filename','')).lower().endswith('.mp4'):
     target.mkdir(parents=True,exist_ok=True)
     data=call('/view?'+url.urlencode({k:rec.get(k,'') for k in ['filename','subfolder','type']}),raw=True)
     dest=target/(uuid.uuid4().hex+'.mp4')
     with dest.open('xb')as f:f.write(data)
     result.append(str(dest))
 return {'files':result}
