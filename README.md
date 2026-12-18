# 视频工作台 · Video Workbench for DeepSeek Harness

把一段素材拆成可检查的镜头，剪出样片，按时间码复核。也能把人工标出的关键姿态做成可编辑的 Blender 分段白模。插件在本机运行，不附模型、客户视频或平台密钥。

Local storyboard projects, FFmpeg assembly and technical checks, Blender blocking from marked joints, and an optional loopback ComfyUI H3 adapter. No paid generation endpoint or install hooks.

## 安装

使用支持 Cordis 插件的 DeepSeek Harness。测试环境为 Windows、DeepSeek Harness 0.2.2-rc.5、Python 3.11。普通网页聊天没有本机工具运行环境。

- 在 Harness 插件页添加 GitHub 来源 `https://github.com/Ricado-hub/dsh-video-workbench`。若界面使用包规格，填 `github:Ricado-hub/dsh-video-workbench`。确认仓库、权限和版本，再启用插件。社区市场收录后也可从 DSH Market 搜索 `dsh-video-workbench`。
- 使用独立 CLI 配置时，可运行 `dsh plugin --profile headless add github:Ricado-hub/dsh-video-workbench`。桌面配置请使用应用内入口。插件为纯 JS，无需构建。
- 打开新会话，输入「调用 vf_doctor 检查环境，再调用 vf_guide 读取视频工作台指南」。插件直接注册工具，指南通过工具读取，不依赖额外的技能扫描。
- 移除时使用同一配置的插件管理页。项目保留在自己选择的目录。

## 依赖

| 工作 | 本机条件 |
|---|---|
| 项目、指南和手工报价 | Python 3.11+，可用 VF_PYTHON 指定可执行文件 |
| 视频探测、剪辑和技术复查 | PATH 中的 ffmpeg、ffprobe 或 FFMPEG_BINARY、FFPROBE_BINARY |
| 标注白模 | 上述工具和 Blender 4.5，可用 WHITE_BLENDER 指定可执行文件 |
| H3 试镜 | 本机 ComfyUI 及匹配的节点与模型，默认连接 127.0.0.1 端口 8188，可设 VF_COMFY_PORT |
| 项目专用自动起稿、打包、核准 | 可选外部工具 White120 和 L2Audit，须自行提供可信安装，见 vf_guide 的 l2 主题 |

## 让 DeepSeek 做一次试验

> 在我指定的空目录调用 vf_init 建项目，为每个镜头写出动作起点、用力、表情、机位和落点。只做计划，先不生成。

> 用 vf_probe 检查两段素材。按顺序放入项目 out/draft/s01.mp4 与 s02.mp4，在 shots.json 写入两个 ID。调用 vf_assemble 合成草稿，用 vf_check 报告解码帧数、黑场和时间戳异常。

> 调用 vf_guide，主题为 l2。为视频中的人物标出关键帧并核对，使用 vf_white 的 blocking 模式在 Blender 建立可编辑白模。说明哪些位置来自二维标注，哪些空间关系仍需修正。

工具均使用本机绝对路径。任务目录默认在用户主目录的 .video-workbench/jobs 下，可用 VF_JOBS 更改。H3 只含单首帧试镜模板，其他模式需另配。本包不承诺成片质量或任何验收结果。

## 运行边界

仅在受信任的配置中启用。本插件可读取传入的媒体、项目和计划，启动本机 Python、FFmpeg、Blender 及选配工作站，并写出项目和报告。本地生成 submit 会把首帧和提示词交给本机 ComfyUI，使用 GPU 和磁盘。请先核对工作流、模型及授权。其余操作不向付费平台发请求。外部工具及宿主各自的网络策略独立。模型能看到工具返回的文件路径、媒体参数、错误与摘要。敏感信息不要放入项目或提示词。发布前请用自己的素材进行技术与视觉验收。

本版本允许从本仓库下载安装供个人使用。未附第三方模型权重、专用审片程序或第三方服务账号。
