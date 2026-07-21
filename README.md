# AI Video Breakdown Workflow

把一条短视频链接或本地视频，整理成 AI 可以继续分析的标准证据包：视频元数据、带时间点字幕、关键帧、画面总览和分析入口文件。

本项目不会把“播放量高”直接解释成某个单一技巧导致。配套 Codex Skill 会把画面事实、分析推断和未知信息分开，最后输出拆解报告与可继续修改的原创脚本。

## 你会得到什么

运行一次后，`workspace/` 中会生成一个新的证据目录，主要包括：

- `source-metadata.json`：来源与公开元数据
- `media-probe.json`：媒体编码、时长等信息
- `transcript.json`、`transcript.srt`：带时间点字幕
- `frames/`、`frames.json`：关键画面及清单
- `contact-sheet.jpg`：整条视频的画面总览
- `analysis-input.md`：给 AI 继续分析的入口

## 环境要求

- Windows 10/11 和 PowerShell
- Python 3.12（安装器默认通过 `py -3.12` 调用）
- Git
- FFmpeg，并确保 `ffmpeg`、`ffprobe` 在 `PATH` 中
- 可选：Codex，用于安装并调用仓库内的分析 Skill

可以使用 Windows 程序包管理器安装前三项：

```powershell
winget install -e --id Python.Python.3.12
winget install -e --id Git.Git
winget install -e --id Gyan.FFmpeg
```

安装完成后重新打开 PowerShell。

## 三步跑通

```powershell
git clone https://github.com/lzmzz/ai-video-breakdown-workflow.git
cd ai-video-breakdown-workflow
.\scripts\setup-video-intelligence.ps1
```

处理一条链接或本地视频：

```powershell
.\.venv\Scripts\python.exe .\scripts\video_pipeline.py --source "视频链接或本地文件路径" --model base
```

首次使用 Whisper 模型时会下载模型文件。处理完成后，终端会打印证据包目录。

如果使用 Codex，再安装分析 Skill：

```powershell
.\scripts\install-codex-skills.ps1
```

重启 Codex 或新建任务后，把证据包目录交给 Codex，并要求它使用 `analyze-viral-video` 分析。

## 支持范围

- 本地视频：直接处理
- 公开视频链接：先尝试固定版本的 `Douyin_TikTok_Download_API`
- 登录后才能访问的本人有权内容：可以按[登录回退说明](docs/login-fallback.md)配置可选方案

遇到验证码、权限限制或明显的账号风险时应停止。这个项目不用于绕过访问控制，也不提供批量抓取账号或评论的能力。

更完整的使用方法见[操作说明](docs/usage.md)，隐私与平台边界见[安全说明](SECURITY.md)。

## 许可证

本项目使用 [Apache License 2.0](LICENSE)。第三方组件保留各自许可证，详见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。
