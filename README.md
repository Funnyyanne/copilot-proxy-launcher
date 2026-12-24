# Copilot Proxy Launcher

在 Windows Git Bash 或 PowerShell 中与 Microsoft 365 Copilot 多轮问答，也可打开网页版。脚本不提供代理服务器，不修改系统代理。本项目与微软无隶属关系。

## Basic 网页辅助聊天（实验性）

适用于公司已允许使用 Copilot 网页且允许浏览器自动化的场景。此模式不需要 Entra 应用 ID，不调用 Graph Chat API。它使用 Playwright Core 操作现有 Microsoft Edge，登录和问答都需要网页可访问。若公司禁用了该站点或自动化，请联系管理员。

安装 Git for Windows、Node.js 22 或更新版本和 Edge。如果使用已包含 node_modules/playwright-core 的离线包，跳过 npm 安装命令。在仓库根目录运行以下命令，首行只需在安装或升级时运行。

```bash
npm ci --ignore-scripts
bash copilot.sh --basic
```

Windows PowerShell 可以这样运行：

```powershell
npm.cmd ci --ignore-scripts
& "C:\Program Files\Git\bin\bash.exe" ./copilot.sh --basic
```

使用已有的获准 HTTP 代理时，在启动命令末尾添加 `--proxy http://127.0.0.1:7890`，换成实际地址。代理会用于本次独立浏览器会话，包括登录页面。

1. 在弹出的独立 Edge 窗口登录公司账号，打开新的 Copilot 聊天。不要在终端输入密码、验证码或令牌。
2. 保持该标签页打开，回到终端输入 `/ready` 检查输入框，再逐条输入问题。每次按回车都会将该行发到当前网页对话。等待回复时不要切换聊天或同时编辑网页。
3. 若网页更新导致回答识别失败，最长等待约两分钟。先检查问题是否已经发送，在 Edge 选中回答，再在终端输入 `/read` 读取选中文字。脚本不会自动重发。输入 `/exit` 关闭会话，下次启动需重新登录。

网页选择器与回答完成判断属于启发式检测，可能漏读或截断，请以网页原文为准。脚本不会主动导出 Cookie 或保存问答，终端回滚区和微软服务仍可能保留内容。组织策略、企业单点登录或页面结构可能导致此模式不可用。

测试命令为 `node --test tests/basic.test.cjs`。使用 macOS Edge 和本地模拟页面进行了交互测试，尚未验证真实 Basic 账号或 Windows 上的该模式。

## Graph 终端聊天（预览）

安装 Git for Windows 和 Python 3.8 或以上版本，下载整个仓库，确保 `copilot.sh` 和 `chat.py` 在同一目录。仅依赖 Python 标准库。

需要组织批准的 Microsoft Entra 公共客户端应用、允许设备代码流的工作或学校账号，以及 Microsoft 365 Copilot 附加许可证。个人微软账号和仅有免费网页聊天权限的账号不支持此接口。使用前向管理员确认下列 Microsoft Graph 委托权限，涉及邮件、会议及站点等敏感数据，请核对应用身份与授权范围。

```text
Sites.Read.All Mail.Read People.Read.All OnlineMeetingTranscript.Read.All
Chat.Read ChannelMessage.Read.All ExternalItem.Read.All
```

在 Git Bash 中将示例值替换为组织提供的应用程序客户端 ID。单租户应用还需设置目录租户 ID。两者均为 GUID，无需客户端密钥。

```bash
export COPILOT_CLIENT_ID='应用客户端ID'
export COPILOT_TENANT_ID='目录租户ID'
bash copilot.sh --chat
```

Windows PowerShell 使用相同入口。

```powershell
$env:COPILOT_CLIENT_ID = '应用客户端ID'
$env:COPILOT_TENANT_ID = '目录租户ID'
& "C:\Program Files\Git\bin\bash.exe" ./copilot.sh --chat
```

需要代理时在命令末尾加 `--proxy http://127.0.0.1:7890`，替换为获准使用的地址。聊天模式默认直连，指定代理仅适用于脚本的授权和 Graph 请求，不改变浏览器的网络。代理需支持 HTTPS CONNECT，无交互式代理认证。组织须允许访问 login.microsoftonline.com、graph.microsoft.com 和设备验证页面。

首次启动和每次重启时，在手机或电脑上访问终端显示的微软验证地址，输入本次设备码并核对应用。不要分享设备码。授权后回到终端输入问题，回车发送。输入 `/new` 新建对话，`/exit` 退出。令牌仅保存在进程内存中，到期后重新运行。问题会发送给微软，默认时区为 Asia/Shanghai，可通过 COPILOT_TIMEZONE 设置 IANA 时区。

聊天功能调用 [Microsoft 365 Copilot Chat API 预览版](https://learn.microsoft.com/en-us/microsoft-365/copilot/extensibility/api/ai-services/chat/overview)，使用[设备码授权](https://learn.microsoft.com/en-us/entra/identity-platform/v2-oauth2-device-code)。[创建会话所需权限](https://learn.microsoft.com/en-us/microsoft-365/copilot/extensibility/api/ai-services/chat/copilotroot-post-conversations)由微软规定。此预览接口不适合生产环境。

可用 `python -B -m unittest discover -s tests` 运行模拟测试。真实账号授权及 Windows 终端聊天尚未验收。

## 网页模式

安装 [Git for Windows](https://git-scm.com/downloads/win)，下载 `copilot.sh`，在文件所在目录打开终端。代理模式需要 Microsoft Edge。将下方示例地址换成你获准使用的代理地址。

### Git Bash

```bash
# 使用默认浏览器及其现有网络设置
bash copilot.sh

# 使用指定代理
bash copilot.sh --proxy http://127.0.0.1:7890
```

### Windows PowerShell

若 Git 安装在其他目录，请调整第一行。

```powershell
$bash = "C:\Program Files\Git\bin\bash.exe"
& $bash ./copilot.sh
# 或使用指定代理
& $bash ./copilot.sh --proxy http://127.0.0.1:7890
```

代理地址支持 `http://主机名:端口` 或 IPv4，端口范围为 1 至 65535。不要在命令中填写用户名和密码。若浏览器提示代理认证，请在浏览器中完成。

每个代理地址使用独立的 Edge 数据目录，位于 `%LOCALAPPDATA%\CopilotProxy`。同一地址再次启动会复用浏览器数据。该窗口的其他标签页也可能经过代理，请仅使用可信代理。组织的浏览器策略可能影响代理设置和登录。

## 排查网页网络（不检测 Graph 聊天权限）

```bash
bash copilot.sh --check
bash copilot.sh --check --proxy http://127.0.0.1:7890
```

PowerShell 中将上面的 `bash copilot.sh` 换成 `& $bash ./copilot.sh`。

检测使用 curl 请求 Copilot 和两个微软登录域名，不跟随跳转。未指定代理时 curl 直接连接，与默认浏览器的网络设置可能不同。全部返回 2xx 或 3xx 时退出码为 0，连接失败或其他状态码为 1，参数错误为 2。需要认证的代理可能在浏览器中可用，但无法通过此检测。

已在 macOS 测试 curl 直连和 HTTP CONNECT 转发。[Windows Server 2022 测试](https://github.com/Funnyyanne/copilot-proxy-launcher/actions/runs/51379072499)验证了旧版网页模式的 Edge 启动和 CONNECT 请求，未验证代理放行或本人登录。

## 许可证

本项目采用 [MIT + NO CLAUDE（MITNC-1.0）](LICENSE)。一般允许商业使用，但排除 Anthropic 等协议指定的主体。再分发时须保留相关声明和限制，具体以许可证全文为准。
