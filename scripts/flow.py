"""DSH video workbench. All new files stay local. No cloud submit action."""
import json,os,sys,hashlib,shutil,subprocess as sp,uuid,re,contextlib,io,urllib.request
from pathlib import Path
from fractions import Fraction
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;REF=ROOT/'references'
sys.path.insert(0,str(HERE))
def setting(key,child):
 p=os.getenv(key)
 return Path(p).expanduser().resolve() if p else Path.home()/'.video-workbench'/child
WH=setting('VF_WHITE','White120');AUD=setting('VF_AUDIT','L2Audit')
DS=Path(os.getenv('DSH_HOME',str(Path.home()/'.dsh')))
LAB=setting('VF_JOBS','jobs')
PY=Path(os.getenv('VF_WHITE_PYTHON',sys.executable))
BL=Path(os.getenv('WHITE_BLENDER') or shutil.which('blender') or str(next(Path(os.getenv('ProgramFiles','/opt')).glob('Blender Foundation/Blender 4.5*/blender.exe'),Path.home()/'.video-workbench/blender')))
VIDEO={'.mp4','.mkv','.webm','.mov','.m4v','.avi'}
def need(x,msg):
 if not x:raise ValueError(msg)
def read(f):return json.loads(f.read_text(encoding='utf-8-sig'))
def dump(f,obj,mode='x'):
 with f.open(mode,encoding='utf8')as w:json.dump(obj,w,ensure_ascii=False,indent=2)
def local(s):
 need(isinstance(s,str) and Path(s).is_absolute() and not s.replace('\\','/').startswith('//') and ':' not in s[2:],'须为本地绝对路径')
 p=Path(s).resolve()
 need(not str(p).replace('\\','/').startswith('//'),'不接受网络共享路径')
 return p
def file(s,types):
 p=local(s);need(p.suffix.lower() in types and p.is_file(),'找不到所需本地文件或类型不符');return p
def digest(f):
 with f.open('rb')as b:return hashlib.file_digest(b,'sha256').hexdigest()
def binary(n):
 v=os.getenv(n.upper()+'_BINARY') or shutil.which(n)
 return str(v) if v and Path(v).is_file() else None
def run(cmd,cwd=ROOT,limit=1200):
 need(cmd[0],'缺少 FFmpeg 或 ffprobe')
 z=sp.run(list(map(str,cmd)),cwd=cwd,encoding='utf8',errors='replace',capture_output=True,stdin=sp.DEVNULL,timeout=limit)
 if z.returncode:raise ValueError((z.stderr or z.stdout or '命令失败')[-650:])
 return z.stdout
def py(script,*args,exe=sys.executable):
 return run([exe,'-B','-X','utf8',script,*args],script.parent)
def probe(f,full=False):
 data=json.loads(run([binary('ffprobe'),'-v','error','-protocol_whitelist','file','-show_format','-show_streams','-of','json',f]))
 v=next((s for s in data['streams'] if s['codec_type']=='video'),None);need(v,'无视频流')
 a=next((s for s in data['streams'] if s['codec_type']=='audio'),{})
 secs=float(v.get('duration') or data['format'].get('duration') or 0)
 w,h=v['width'],v['height'];rate=Fraction(v.get('avg_frame_rate') or '0/1')
 out=dict(width=w,height=h,fps=str(rate),seconds=secs,bytes=f.stat().st_size,sha256=digest(f),video=v['codec_name'],audio=a.get('codec_name'),video_bps=int(v.get('bit_rate',0)),audio_bps=int(a.get('bit_rate',0)),channels=a.get('channels'),native_4k='需独立核对供片依据')
 out['L2_source_issues']=[msg for problem,msg in [(w<3840 or h<2160 or w<=h,'4K横屏'),(out['bytes']<150000000,'150MB'),(not 15<=secs<=30,'15–30秒'),(rate<24 or rate.denominator!=1,'整数帧率至少24'),(out['video_bps']<18000000,'18Mbps'),(v['codec_name']!='h264','H.264'),(out['audio_bps']<320000 or a.get('channels')!=2 or a.get('codec_name')!='aac','双声道AAC 320kbps')] if problem]
 if full:
  ts=run([binary('ffprobe'),'-v','error','-protocol_whitelist','file','-select_streams','v:0','-show_frames','-show_entries','frame=best_effort_timestamp','-of','json',f])
  rows=json.loads(ts)['frames'];pts=[int(r['best_effort_timestamp'])for r in rows];tb=Fraction(v['time_base']);need(pts and rate,'无法解码时间轴')
  bad=[i for i,t in enumerate(pts) if abs((t-pts[0])*tb-i/rate)>tb/2]
  z=sp.run([binary('ffmpeg'),'-hide_banner','-nostats','-xerror','-protocol_whitelist','file','-i',str(f),'-map','0:v:0','-map','0:a?','-vf','blackdetect=d=0:pix_th=0.06','-af','volumedetect','-f','null','-'],stdin=sp.DEVNULL,capture_output=True,timeout=1200)
  need(z.returncode==0,'整片解码失败');log=z.stderr.decode(errors='replace')
  out.update(decoded=len(pts),first_pts=pts[0],clock_errors=len(bad),first_irregular=bad[:15],black_ranges=re.findall(r'black_start:[^\r\n]+',log)[:20],peak=re.findall(r'max_volume: ([^\r\n]+)',log),scope='技术扫描，视觉、连续听审和用户验收另核')
 return out
def local_comfy():
 import comfyui
 class NoRedirect(urllib.request.HTTPRedirectHandler):
  def redirect_request(self,*args):raise ValueError('拒绝非预期跳转')
 urllib.request.install_opener(urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect()))
 return comfyui
def project(args):
 p=local(args['project']);plan=read(p/'shots.json');ids=[s['id'] for s in plan['shots']]
 need(ids and len(set(ids))==len(ids) and all(re.fullmatch('[a-zA-Z0-9_-]{1,60}',i) for i in ids),'镜头编号重复或格式有误')
 for k in ('refs','out','out/draft','out/final'):
  need((p/k).resolve().is_relative_to(p),'项目目录超出范围')
 return p,plan
def h3(p,shot,mode):
 api=local_comfy();key=shot['id'];job=p/'out'/('h3-'+key+'.json');state=p/'out'/('h3-'+key+'.task.json')
 dest=p/'out'/'draft'/(key+'.mp4')
 if mode=='fetch':
  token=read(state)['prompt_id'];need(re.fullmatch('[a-zA-Z0-9_-]+',token),'任务编号无效')
  hist=api.history(token)
  if not hist['ready']:return dict(status='等待中',prompt_id=token)
  need(not dest.exists(),'已有同名成片，不覆盖')
  files=api.download(token,p/'out'/('result-'+key))
  clips=[Path(f) for f in files["files"] if str(f).lower().endswith('.mp4')]
  need(len(clips)==1,'请核对本地输出，未自动选片')
  with clips[0].open('rb')as r,dest.open('xb')as w:shutil.copyfileobj(r,w)
  return dict(video=str(dest),technical=probe(dest,True))
 need(mode in ['prepare','submit'],'不支持的 H3 模式')
 need(not state.exists() and not dest.exists(),'已有任务标记或输出，禁止重复提交')
 need(len(shot.get('refs',[]))==1,'此 H3 模板只接收一张首帧，多参考不可静默降级')
 f=(p/shot['refs'][0]).resolve();need(f.is_relative_to(p/'refs') and f.is_file() and f.suffix.lower() in {'.jpg','.png','.jpeg','.webp'},'首帧应位于 refs 下')
 need(shot.get('prompt','').strip() and '正式生成前改成实际需求' not in shot['prompt'],'先写真实提示词')
 need(shot.get('duration',5)==5,'本机模板仅限约5秒试镜，其他时长请单独校验工作流')
 graph=read(REF/'h3.json')
 for n in graph.values():
  inp=n['inputs'];kind=n['class_type']
  if kind=='MiniMaxH3ImageToVideo':inp['prompt']=shot['prompt']
  if kind=='LoadImage':inp['image']=f.name
  if kind=='SaveVideo':inp['filename_prefix']='video_workbench/'+key
 if mode=='prepare':
  dump(job,graph);dump(job.with_suffix('.input.json'),{'sha256':digest(f)});return dict(workflow=str(job),image_sha256=digest(f),profile='768×448 / 124帧 / 24fps，约5.17秒。请核对首帧与画幅，尚未提交')
 need(read(job)==graph,'请重新核对分镜与生成图，不提交变更的工作流')
 mark=read(job.with_suffix('.input.json'));need(mark['sha256']==digest(f),'首帧已变更，先重新审查')
 api.validate(graph)
 uploaded=api.upload(f)
 for n in graph.values():
  if n['class_type']=='LoadImage':n['inputs']['image']=uploaded['name']
 dump(state,{'status':'pending','note':'若无编号先查本机队列，不得重提'})
 result=api.submit_data(graph)
 dump(state,{'prompt_id':result['prompt_id']},'w')
 return dict(prompt_id=result['prompt_id'],status='已提交本机，fetch 取回')
def init(p):
 need(not p.exists() or not any(p.iterdir()),'请选空目录，不覆盖已有项目')
 p.mkdir(exist_ok=True,parents=True)
 for k in ('refs','out/draft','out/final'):(p/k).mkdir(parents=True)
 for n,txt in [('script','剧本与镜头时间轴'),('project','制作范围、授权与参考来源'),('review','审片与返修记录')]:
  (p/(n+'.md')).write_text('# '+txt+'\n\n待填写\n',encoding='utf8')
 dump(p/'shots.json',dict(layout_version=2,ratio='16:9',approval={'draft_approved':False},shots=[dict(id='s01',duration=5,characters=[],refs=[],prompt='')]))
 return dict(created=str(p),note='请填写 shots.json，不要在文件中保存密钥')
def assemble(p,plan,a,tier):
 if tier=='final':
  ack=plan.get('approval',{})
  need(ack.get('draft_approved') is True and ack.get('confirmed_at') and ack.get('evidence'),'草稿未获得明确认可')
 out=p/'out';dest=out/(tier+'_cut.mp4')
 need(not dest.exists(),'输出已存在，未覆盖')
 clips=[out/tier/(r['id']+'.mp4') for r in plan['shots']]
 need(all(f.is_file() and f.resolve().is_relative_to(out/tier) for f in clips),'镜头缺失或超出目录')
 info=[probe(f) for f in clips]
 need(len({(v['width'],v['height'],v['fps'],bool(v['audio'])) for v in info})==1,'需统一镜头画幅、帧率及有无音轨')
 listing=out/('clips-'+uuid.uuid4().hex+'.txt')
 listing.write_text(''.join('file '+tier+'/'+f.name+'\n' for f in clips),encoding='ascii')
 cmd=[binary('ffmpeg'),'-v','error','-xerror','-nostdin','-n','-protocol_whitelist','file','-f','concat','-safe','1','-i',listing.name]
 if a.get('music'):
  music=file(a['music'],{'.wav','.aac','.mp3','.flac','.m4a'})
  length=sum(x['seconds'] for x in info)
  mix=f'[1:a]volume=0.18,atrim=duration={length},afade=t=out:st={max(0,length-1)}:d=1[b]'
  cmd+=['-stream_loop','-1','-protocol_whitelist','file','-i',music,'-filter_complex',mix+(';[0:a][b]amix=inputs=2:duration=first:normalize=0[m]' if info[0]['audio'] else ''),'-map','0:v:0','-map','[m]' if info[0]['audio'] else '[b]']
 if a.get('subtitles'):
  cap=out/('cc-'+uuid.uuid4().hex+'.srt');shutil.copyfile(file(a['subtitles'],{'.srt'}),cap)
  cmd+=['-vf','subtitles='+cap.name]
 run(cmd+['-c:v','libx264','-crf','18','-preset','veryfast','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart',dest],out)
 res=probe(dest,True);return dict(output=str(dest),technical=res)
def quote(p,shot,tier):
 from datetime import date
 from decimal import Decimal
 need(shot.get('prompt','').strip(),'请先填提示词')
 if tier=='final':
  ack=read(p/'shots.json').get('approval',{});need(ack.get('draft_approved') is True and ack.get('confirmed_at') and ack.get('evidence'),'尚未确认草稿')
 need(not shot.get('characters') or shot.get('refs'),'人物镜头缺少参考图')
 q=shot.get('quote_'+tier,{})
 need(q.get('model') and q.get('source') and q.get('verified_on')==date.today().isoformat(),'请按当前镜头核对当日平台试算，在 quote_'+tier+' 中填 model、source、verified_on、cny。插件不会联网付费。')
 amt=Decimal(str(q['cny']));need(amt.is_finite() and 0<amt<100000,'试算金额无效')
 return dict(submitted=False,model=q['model'],cny=str(amt),reserve_cny=str(amt*Decimal('1.25')),basis='本地填写的平台报价，非账单。每次付费须另报并由用户输入 y。')
def blocking(src,plan):
 meta=probe(src); data=read(plan);need(isinstance(data,dict) and data.get('sha256')==meta['sha256'],'计划与原片哈希不匹配')
 actors=data['actors'];need(1<=len(actors)<=12,'人物数超限')
 frames=round(meta['seconds']*float(Fraction(meta['fps'])))
 need(1<=frames<=12000,'时长超出分镜范围')
 for actor in actors:
  prev=-1
  for row in actor:
   i=row['frame'];need(type(i)==int and prev<i<frames,'帧号须递增，0起始');prev=i
   for k in ['head']+[s+j for s in 'lr' for j in 'sewhka']:
    v=row['points'][k];need(len(v) in (2,3) and all(type(a) in (float,int) and abs(a)<100 for a in v),'关节坐标无效')
  need(len(actor)>=2,'至少两个真实标注帧，禁止拿静帧冒充动作')
 need(len(data.get('boxes',[]))<=200,'场景方块数超限')
 need(BL.is_file(),'安装 Blender 4.5 或设置 WHITE_BLENDER')
 target=LAB/uuid.uuid4().hex;target.mkdir(parents=True)
 data.update(width=meta['width'],height=meta['height'],frames=frames,fps=float(Fraction(meta['fps'])))
 dump(target/'stage.json',data)
 run([BL,'-b','--factory-startup','--disable-autoexec','--python-exit-code','3','-P',HERE/'blocking.py','--',target])
 need((target/'blocking.blend').is_file(),'未生成工程')
 return dict(internal_job=target.name,delivery=False,scope='正交机位关键点起稿，仍需校正深度、朝向、镜头和遮挡')
def main(act,a):
 if act=='doctor':
  ret=dict(python=sys.executable,ffmpeg=binary('ffmpeg'),ffprobe=binary('ffprobe'),blender=BL.is_file(),white=(WH/'station/work.py').is_file(),audit=(AUD/'local-l2-fast/gate.py').is_file(),director=(DS/'skills/director-studio/SKILL.md').is_file(),seedance='仅当日手动核价，未连接付费接口',jobs=str(LAB))
  try:
   api=local_comfy()
   with urllib.request.urlopen(api.BASE+'/system_stats',timeout=2) as r:ret['comfyui']=json.load(r)['system'].get('comfyui_version','在线')
  except Exception:ret['comfyui']='未连接，不自动启动或改用云端'
  return ret
 if act=='guide':
  docs={f.stem:f for f in REF.iterdir() if f.suffix in ('.md','.txt')};docs['guide']=ROOT/'skill/SKILL.md'
  topic=a.get('topic','guide');need(topic in docs,'主题可选 '+', '.join(docs));s=docs[topic].read_text(encoding='utf-8-sig');page=int(a.get('page',1));idx=(page-1)*5200;need(0<=idx<len(s),'页码无效')
  return dict(topics=sorted(docs),text=s[idx:idx+5200],more=idx+5200<len(s))
 if act=='init':
  return init(local(a['project']))
 if act in ['check','probe']:return probe(file(a['source'],VIDEO),act=='check')
 if act in ['quote','assemble','h3']:
  p,plan=project(a);tier=a.get('tier','draft');need(tier in ('draft','final'),'tier 无效')
  if act=='assemble':return assemble(p,plan,a,tier)
  shot=next((s for s in plan['shots']if s['id']==a.get('shot','s01')),None);need(shot,'找不到指定镜头')
  need(not any(shot.get(k)for k in ['video','videos','video_refs','reference_video','end_frame','audio_refs','pose','depth']),'当前模板不支持这些控制条件，停止以免丢参考')
  if act=='h3':
   need(plan.get('ratio') in ('16:9','12:7'),'当前模板仅限横屏试镜，请核对比例')
   return h3(p,shot,a['mode'])
  return quote(p,shot,tier)
 if act=='white':
  if a['mode']=='blocking':return blocking(file(a['source'],VIDEO),file(a['plan'],{'.json'}))
  mode=a['mode'];need(mode in ('preflight','build','retake','render'),'白模模式不支持')
  src=file(a['source'],{'.blend'} if mode=='render' else VIDEO);need((WH/'station/work.py').is_file(),'未连接本机 White120')
  target=LAB/uuid.uuid4().hex
  if mode=='render':
   py(HERE/'render.py',WH,src,target,exe=PY)
   return dict(status='内部回渲待审',internal_job=target.name,technical=probe(target/'viewport.mp4',True))
  params=[src,'--out',target]
  if mode=='preflight':params+=['--preflight']
  if mode=='build':params+=['--generic','--render','none']
  if mode=='retake':params+=['--plan',file(a['plan'],{'.json'}),'--render','changed']
  py(WH/'station/work.py',*params,exe=PY)
  result=read(target/'batch.json')
  return dict(internal_job=target.name,delivery=False,summary=result,source_issues=probe(src)['L2_source_issues'])
 if act=='pack':
  src=file(a['source'],{'.mp4'});issues=probe(src)['L2_source_issues']
  if issues:return dict(status='不合格，未打包',errors=issues,approved=False)
  blend=file(a['blend'],{'.blend'});target=LAB/uuid.uuid4().hex
  need((WH/'l2.py').is_file(),'缺少 White120')
  r=sp.run([str(PY),'-B','-X','utf8',str(WH/'l2.py'),str(src),'--project',str(blend),'--title',a['title'],'--id',a['id'],'--out',str(target)],cwd=WH,stdin=sp.DEVNULL,capture_output=True,timeout=1460)
  doc=read(target/'timing.json') if (target/'timing.json').is_file() else {}
  return dict(exit=r.returncode,approved=False,internal_job=target.name,status=doc.get('status','未完成'),errors=doc.get('errors',[]),pending=doc.get('pending'))
 if act=='audit':
  src=file(a['source'],{'.zip'});scope=a.get('scope','local');mode=a.get('mode','gate')
  need(mode in ('gate','release') and scope in ('local','formal'),'无效审核参数')
  base=AUD/'local-l2-fast' if scope=='local' else AUD
  task=base/(mode+'.py');need(task.is_file(),'未连接 L2 审核工具')
  sha=digest(src);r=sp.run([str(PY),'-B','-X','utf8',str(task),str(src)],cwd=base,capture_output=True,encoding='utf8',errors='replace',timeout=1500)
  reports=sorted((base/'reports'/sha).glob('*/report.json'),key=lambda p:p.stat().st_mtime_ns)
  report=read(reports[-1]) if reports else {}
  out=dict(exit=r.returncode,scope=scope,errors=report.get('errors',[]),pending=report.get('pending',[]),approved=False,sha256=sha)
  if mode=='release' and r.returncode==0 and report.get('status')=='通过' and report.get('sha256')==sha and report.get('errors')==[] and report.get('pending')==[]:
   path=base/'approved'/sha/src.name
   need(path.is_file() and digest(path)==sha==digest(src),'放行包校验失败')
   out.update(approved=True,package=str(path))
  return out
 raise ValueError('未知操作')
if __name__=='__main__':
 try:
  a=json.loads(sys.stdin.buffer.read().decode('utf8'));res=main(sys.argv[1],a)
  print(json.dumps(dict(ok=True,result=res),ensure_ascii=False))
 except Exception as e:
  print(json.dumps(dict(ok=False,error=str(e)[:700],type=type(e).__name__),ensure_ascii=False))
  sys.exit(1)
