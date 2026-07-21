# AI Video Breakdown Workflow

把一条短视频链接或本地视频，整理成 AI 可以继续分析的标准证据包：视频元数据、带时间点字幕、关键帧、画面总览和分析入口文件。

本项目不会把“播放量高”直接解释成某个单一技巧导致。配套 Codex Skill 会把画面事实、分析推断和未知信息分开，最后输出拆解报告与可继续修改的原创脚本。

## 给普通用户：把地址交给 Agent

你不需要自己安装 Python 包。把下面这句话发给一个**能访问你本机文件和终端**的编程 Agent：

```text
请安装这个项目：https://github.com/lzmzz/ai-video-breakdown-workflow
读取仓库里的 AGENT_INSTALL.md，自动判断我的系统、安装缺少的依赖并完成验证。除系统权限确认外，不要让我手动执行安装步骤。
```

Agent 回复安装完成后，以后直接给它视频链接：

```text
请用刚安装的视频拆解工作流分析这个链接：<视频链接>
生成证据包，并把事实、推断和未知信息分开，输出拆解报告和原创改编脚本。
```

这里的 Agent 必须具备本地文件、终端和网络权限。只有网页聊天能力、不能操作本机的 AI 无法替你完成安装。Windows 的 UAC 确认或 macOS 的管理员密码仍需本人处理，Agent 不会绕过系统权限。

## 你会得到什么

运行一次后，`workspace/` 中会生成一个新的证据目录，主要包括：

- `source-metadata.json`：来源与公开元数据
- `media-probe.json`：媒体编码、时长等信息
- `transcript.json`、`transcript.srt`：带时间点字幕
- `frames/`、`frames.json`：关键画面及清单
- `contact-sheet.jpg`：整条视频的画面总览
- `analysis-input.md`：给 AI 继续分析的入口

## Agent 背后执行的一键安装器

安装器会检查 Python 3.12、Git、FFmpeg 和 FFprobe；缺少时通过 Windows Package Manager 或 Homebrew 安装，然后下载仓库、创建隔离的 Python 环境并执行 `pip check`。

### Windows 10/11

打开 PowerShell，复制整行：

```powershell
irm https://raw.githubusercontent.com/lzmzz/ai-video-breakdown-workflow/main/install-windows.ps1 -OutFile install-windows.ps1; powershell -ExecutionPolicy Bypass -File .\install-windows.ps1
```

### macOS

打开 Terminal，复制整行：

```bash
curl -fsSL https://raw.githubusercontent.com/lzmzz/ai-video-breakdown-workflow/main/install-macos.sh -o install-macos.sh && bash install-macos.sh
```

macOS 首次安装 Homebrew 时可能要求输入系统密码，并会显示官方安装过程。安装脚本不会绕过系统权限提示。

如果你已经下载了仓库，也可以直接在仓库根目录运行 `./install-windows.ps1` 或 `bash ./install-macos.sh`。完整检查逻辑见[操作说明](docs/usage.md)；执行网上下载的脚本前，可以先打开文件检查内容。

## 处理一条视频

安装完成后进入终端打印的项目目录。

Windows：

```powershell
.\run-windows.ps1 "视频链接或本地文件路径"
```

macOS：

```bash
./run-macos.sh "视频链接或本地文件路径"
```

首次使用 Whisper 模型时会下载模型文件。处理完成后，终端会打印证据包目录。

如果使用 Codex，再安装分析 Skill。

Windows：

```powershell
.\scripts\install-codex-skills.ps1
```

macOS：

```bash
bash ./scripts/install-codex-skills.sh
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
