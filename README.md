# Copilot Proxy Launcher

从 Windows PowerShell 或 Git Bash 打开 [Microsoft 365 Copilot](https://copilot.cloud.microsoft/)。默认使用系统浏览器，也可指定已有的 HTTP 正向代理，在独立的 Microsoft Edge 窗口中登录。

脚本不提供代理服务器，不改系统代理。登录、账号切换和多因素认证均在微软页面完成。本项目与微软无隶属关系。

## 快速开始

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

## 排查网络

```bash
bash copilot.sh --check
bash copilot.sh --check --proxy http://127.0.0.1:7890
```

PowerShell 中将上面的 `bash copilot.sh` 换成 `& $bash ./copilot.sh`。

检测使用 curl 请求 Copilot 和两个微软登录域名，不跟随跳转。未指定代理时 curl 直接连接，与默认浏览器的网络设置可能不同。全部返回 2xx 或 3xx 时退出码为 0，连接失败或其他状态码为 1，参数错误为 2。需要认证的代理可能在浏览器中可用，但无法通过此检测。

已在 macOS 测试 curl 直连和 HTTP CONNECT 转发。Windows 浏览器启动及账号登录尚待实机验证。

## 许可证

本项目采用 [MIT + NO CLAUDE（MITNC-1.0）](LICENSE)。一般允许商业使用，但排除 Anthropic 等协议指定的主体。再分发时须保留相关声明和限制，具体以许可证全文为准。
