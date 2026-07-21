# 操作说明

## 1. 安装

如果尚未安装 Python 3.12、Git 和 FFmpeg，先运行：

```powershell
winget install -e --id Python.Python.3.12
winget install -e --id Git.Git
winget install -e --id Gyan.FFmpeg
```

安装完成后重新打开 PowerShell，再进入仓库根目录运行：

```powershell
.\scripts\setup-video-intelligence.ps1
```

安装器会完成以下操作：

1. 下载固定提交版本的 `Douyin_TikTok_Download_API` 到本地 `.tools/`；
2. 创建 `.venv/` Python 3.12 虚拟环境；
3. 安装视频采集、语音转写、镜头识别和测试依赖；
4. 运行 `pip check` 检查依赖冲突。

`.tools/` 和 `.venv/` 均已加入 `.gitignore`，不要提交它们。

## 2. 处理视频

处理链接：

```powershell
.\.venv\Scripts\python.exe .\scripts\video_pipeline.py --source "https://..." --model base
```

处理本地视频：

```powershell
.\.venv\Scripts\python.exe .\scripts\video_pipeline.py --source "D:\videos\demo.mp4" --model base
```

常用参数：

- `--output`：指定新的输出目录；目录不能已存在
- `--model`：Whisper 模型名，演示可先用 `base`，默认是 `small`
- `--device cpu` 或 `--device cuda`：指定转写设备
- `--language zh`：明确指定中文；默认自动识别
- `--skip-transcript`：跳过语音转写，只整理媒体和画面

## 3. 让 Codex 生成报告

安装仓库内 Skill：

```powershell
.\scripts\install-codex-skills.ps1
```

如果同名 Skill 已存在，并且你确认要替换：

```powershell
.\scripts\install-codex-skills.ps1 -Force
```

重启 Codex 或新建任务后，可以这样发出请求：

> 使用 analyze-viral-video 分析这个证据包：`完整目录路径`。把事实、推断和未知信息分开，生成拆解报告和原创改编脚本。

Skill 默认在证据包内生成：

- `viral-analysis-report.md`
- `adapted-script.md`

## 4. 常见问题

### 找不到 ffmpeg 或 ffprobe

安装 FFmpeg，并重新打开 PowerShell，确认下面两条命令都能运行：

```powershell
ffmpeg -version
ffprobe -version
```

### 链接解析失败

先确认链接在浏览器中可以正常访问。公开接口无法获取、但你本人有权访问时，再按[登录回退说明](login-fallback.md)配置浏览器方案。不要通过本项目绕过验证码、权限或平台风控。

### 字幕不准

可以把 `--model base` 改成更大的 Whisper 模型，代价是下载体积、显存或处理时间增加。也可以通过 `--language zh` 固定语言。

### 关键帧过多或过少

调整 `--scene-threshold` 和 `--sample-seconds`。先保持默认值跑通，再针对视频类型微调。
