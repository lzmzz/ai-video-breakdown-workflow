# 登录回退说明（可选）

只有在常规公开接口无法获取内容、且你本人有权访问该内容时，才需要配置这一部分。

## 重要限制

浏览器回退依赖外部项目 MediaCrawler。该项目使用“非商业学习许可证”，不是常规开源许可证；商业使用需要取得作者许可。本仓库不包含、复制或再分发 MediaCrawler 代码。

请先阅读 MediaCrawler 仓库的最新许可证和使用说明，再自行决定是否安装：

- https://github.com/NanmiCoder/MediaCrawler

当前适配器按以下固定提交开发和测试：

```text
3bde9e2015f912f2e19ee63b615a0f48b9a90315
```

默认查找目录：

```text
%USERPROFILE%\Documents\tools\MediaCrawler
```

也可以通过环境变量 `MEDIACRAWLER_ROOT` 指向你自己的安装目录。

## 本地登录桥（当前仅 Windows）

安装并配置好 MediaCrawler 后，在 Windows 本仓库根目录运行：

```powershell
.\scripts\start-douyin-login-bridge.ps1
```

脚本只监听 `127.0.0.1`，会打印一次性令牌。随后在 Chrome 的“管理扩展程序”页面开启开发者模式，以“加载已解压的扩展程序”方式加载：

```text
tools\douyin-login-bridge-extension
```

在扩展弹窗中粘贴一次性令牌并连接。完成需要登录态的单条视频处理后，立即停止桥接：

```powershell
.\scripts\stop-douyin-login-bridge.ps1
```

登录态仅用于当前本地进程，不应写入代码、截图、日志、Issue 或 Git 提交。遇到验证码、权限限制或账号风险提示时停止操作。
