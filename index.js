import {defineTool} from '@deepseek-ai/dsh-tools'
import {spawn} from 'node:child_process'
import {fileURLToPath} from 'node:url'
export const name='dsh-video-workbench', inject=['tools']
const base=fileURLToPath(new URL('.',import.meta.url))
const schema={type:'json'}
function run(action,args){
 return new Promise(resolve=>{
  const child=spawn(process.env.VF_PYTHON||(process.platform==='win32'?'python.exe':'python3'),['-I','-B','-X','utf8',base+'scripts/flow.py',action],{cwd:base,windowsHide:true,shell:false,stdio:'pipe'})
  let out='',err=''
  child.stdout.setEncoding('utf8').on('data',v=>out+=v)
  child.stderr.setEncoding('utf8').on('data',v=>err=(err+v).slice(-750))
  child.on('error',()=>resolve({ok:false,error:'需要 Python 3.11+，可设置 VF_PYTHON 指向 python.exe'}))
  child.on('close',code=>{try{resolve(JSON.parse(out))}catch{resolve({ok:false,error:err||'本机任务中止，请查本地状态，不要重新提交',code})}})
  child.stdin.on('error',()=>{});child.stdin.end(JSON.stringify(args))
 })
}
const param=(description,required=false)=>({type:'string',description,...(required?{required:true}:{})})
const project=param('本地项目绝对路径',true),source=param('用户已提供的本机文件绝对路径',true),shot=param('镜头 ID，默认 s01'),tier=param('draft 或 final，默认 draft')
const catalog={
 doctor:['检查本机视频工作台、FFmpeg、导演技能、白模工具、审片和 H3 服务，不下载、不提交。',{}],
 guide:['视频制作任务先调用。按需读取分镜、动作、Blender、H3、后期和验收工作流。可用主题见默认返回。',{topic:param('guide 或资料主题'),page:{type:'integer',description:'从 1 开始的页号'}}],
 init:['创建不覆盖的拍摄项目，生成 shots.json、剧本、镜头目录、复核记录。',{project}],
 probe:['读取本地视频的音视频、大小、帧率、时长和哈希，并分开提示 L2 供片限制。',{source}],
 check:['完整解码本地视频，核对时间戳、黑帧及音轨。技术检查不能代表视觉合格。',{source}],
 h3:['MiniMax H3 图生视频。prepare 只导出本地工作流。submit 只在用户选定本地生成后使用，单次提交。fetch 仅取回该任务。',{project,shot,mode:param('prepare / submit / fetch',true)}],
 quote:['Seedance 只做离线报价，无付费提交能力。视频参考需独立核价。',{project,shot,tier}],
 assemble:['合并已准备好的镜头，可加 SRT 及已授权音乐。正式版须有真实草稿确认。',{project,tier,music:param('可选音乐绝对路径'),subtitles:param('可选 SRT 绝对路径')}],
 white:['Blender 白模，blocking 用内置关节标注建模。其他模式需外部 White120，preflight 原片检查，build 通用起稿，retake 有界返修，render 工程全帧回渲。未放行不得展示。',{source,mode:param('blocking / preflight / build / retake / render',true),plan:param('blocking 需要关键点 JSON，retake 需要版本哈希参数 JSON')}],
 pack:['调用本机 White120 对已确认的正式工程进行回渲、原声合成、上下对比、四件打包和首审，不自动放行。',{source,blend:param('可信的已制 .blend 绝对路径',true),title:param('真实题名',true),id:param('真实样本 ID',true)}],
 audit:['检查 L2 单件 ZIP。默认仅本地自测，按指定范围运行 gate.py 或复核后运行 release.py。只有复核完整、放行成功且哈希一致可交付。',{source,scope:param('local 或 formal'),mode:param('gate 或 release')}]
}
export function apply(ctx){
 for(const [id,[description,parameters]] of Object.entries(catalog)){
  ctx.tools.register(defineTool({name:'vf_'+id,description,parameters,timeoutMs:1800000,
   output:{schema,render:(_,data)=>[{type:'text',text:JSON.stringify(data,null,1)}]},
   async execute(args){return run(id,args)}
  }))
 }
}
