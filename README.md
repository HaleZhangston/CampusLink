<div align="center">

# CampusLink 校园连接

**Windows 校园网自动登录与断网自查工具**

连接校园网后自动认证。掉线时检查网卡、DNS 和登录状态，尝试修复并验证能否重新上网。

[![最新测试版本](https://img.shields.io/github/v/release/HaleZhangston/CampusLink?include_prereleases&label=release&color=00796b)](https://github.com/HaleZhangston/CampusLink/releases)
[![Windows 构建与测试](https://github.com/HaleZhangston/CampusLink/actions/workflows/windows.yml/badge.svg?branch=main)](https://github.com/HaleZhangston/CampusLink/actions/workflows/windows.yml)
[![发布附件累计下载量](https://img.shields.io/github/downloads/HaleZhangston/CampusLink/total)](https://github.com/HaleZhangston/CampusLink/releases)
[![GitHub Stars](https://img.shields.io/github/stars/HaleZhangston/CampusLink?style=flat)](https://github.com/HaleZhangston/CampusLink/stargazers)
[![MIT License](https://img.shields.io/badge/license-MIT-315F4D)](LICENSE)

### [下载 Windows x64 安装包](https://github.com/HaleZhangston/CampusLink/releases/download/v0.9.10/CampusLink-0.9.10-Setup.exe)

[版本说明与校验文件](https://github.com/HaleZhangston/CampusLink/releases/tag/v0.9.10) · [操作演示](docs/demo.gif) · [学校适配指南](docs/COMPATIBILITY.md) · [反馈问题](https://github.com/HaleZhangston/CampusLink/issues/new/choose)

![CampusLink 网络概览，使用虚构数据演示](docs/home.png)

</div>

## 第一次使用

**适用环境**　Windows x64、Microsoft Edge 和 WebView2。安装版无需另装 Python。当前为 v0.9.10 测试版，安装程序尚未数字签名。

1. **安装应用。** 从上方下载 EXE 和同版本的 `.sha256` 文件，核对摘要后安装。升级前先右键托盘图标退出旧版。
2. **接入校园网。** 插入网线，或先在 Windows 中连接并保存校园 Wi-Fi。需要无线备用时，请同时保存对应的无线资料。
3. **确认登录入口。** 打开「账号与设置」，识别并核对学校域名和协议，再填写账号密码。若未发现跳转，可手动填写学校提供的地址。
4. **验证连接。** 回到「网络概览」，点击「网络自查与修复」。需要随系统登录启动时，勾选自启选项。关闭窗口后程序留在托盘，右键可退出。

> **学校兼容性**　适用于常见网页表单，尚未逐校验证。扫码、验证码、多因素认证或必须使用专用客户端的网络需要手动处理。请勿向陌生登录页提交密码。

<details>
<summary>如何在 PowerShell 中核对安装包？</summary>

在下载目录运行以下命令，将输出与同版本 `.sha256` 文件中的摘要逐字比较。若不一致，请勿运行安装包。

```powershell
Get-FileHash .\CampusLink-0.9.10-Setup.exe -Algorithm SHA256
```

</details>

## 遇到这些问题时

| 现象 | CampusLink 会做什么 | 从哪里查看 |
| --- | --- | --- |
| 连着 Wi-Fi，网页却要求重新登录 | 匹配已保存的资料，核对登录页来源，提交后复查外网 | 网络概览 |
| 网线断开，电脑没有无线连接 | 按优先级尝试重连已保存的校园 Wi-Fi | 运行记录 |
| 有 IP 地址，却打不开网页 | 分别检查网关、域名解析和外网，按条件刷新 DNS 缓存或续租 DHCP 地址 | 网络监控 |
| 网课卡顿，想找出占用带宽的应用 | 每秒刷新网卡速率，可开启悬浮窗或临时授权查看进程排行 | 网络监控、进程流量 |
| 想知道一天掉线几次 | 按时间显示异常与恢复事件，汇总采样在线率和收发量 | 运行记录 |

<details>
<summary>查看界面演示（示例数据）</summary>

![网络概览、质量报告、守护设置和深色模式](docs/demo.gif)

</details>

## 常见问题

**登录页一直识别不到怎么办？**

先确认已接入学校网络。部分学校只在未认证时跳转。可以手动填写入口，或参考[表单适配指南](docs/COMPATIBILITY.md)设置自定义选择器。多个学校共用电脑时，请指定有线默认资料。

**怎样临时停止自动登录？**

在「关于与更新」暂停 15 分钟、1 小时或暂停至手动恢复。重启程序后会恢复守护。遇到验证码或账号被拒绝时，请先手动处理。

**反馈故障时可以发哪些文件？**

优先提供版本、复现步骤和脱敏截图。可在「关于与更新」导出精简诊断包，分享前请自行检查。**不要公开账号、密码、学校登录链接、原始日志、配置文件或加密备份。** 迁移备份内含凭据，恢复会覆盖现有学校资料。

**如何更新和卸载？**

自动检查默认关闭，配置可信仓库后只检查正式版本。测试版请从[发布页](https://github.com/HaleZhangston/CampusLink/releases)手动下载。卸载保留本地配置和日志。

## 运行机制与数据保存

Python 负责检测和修复，pywebview 加载本地界面，Playwright 通过独立 Edge 会话完成网页认证。后台每轮检查结束后等待约 15 秒。外网探测采用直连，自动修复不会修改静态 IP、DNS 服务器或系统代理。本地地址和 DNS 自动修复间隔至少 5 分钟。

首次启动兼容读取当前 Windows 用户原 CampusNetAutoLogin 配置，保存后使用独立的 %LOCALAPPDATA%/CampusLinkPython/settings.json，密码受 Windows DPAPI 保护。日志保存在同目录 activity.log，新记录隐藏 IPv4，旧记录分享前请脱敏。点击关闭收起到托盘，右键可退出。

运行记录展示最近 7 个有数据的日期和 50 条链路、故障与修复事件。quality.sqlite 仅在本机保存最近 30 天的每日汇总及最多 500 条事件。在线率基于检测样本，网关延迟仅统计有响应的样本。软件重启后重新计时。

支持已确认地址上的普通表单、DDDDD/upass、username/password/login-account、loginName/loginPassword/loginButton、userId/passwd/loginBtn 和自定义选择器。按网页结构匹配，未逐校验证。专用客户端、验证码和多因素认证需手动处理。

## 网络质量与进程排行

首页每秒更新系统网卡流量。网关延迟每次探测结束后间隔 2 秒，保留 30 个样本。小于 1 ms 的结果按 0.5 ms 估算，抖动取连续响应的相邻绝对差均值，丢包趋势按最近 5 次滚动计算。ICMP 可能被限速，网关指标不能代表所有外网目标。

健康度按 100 分起算，外网失败扣 55，DNS 失败扣 15，缺少网关扣 30。有网关响应且累计至少 4 个样本后，按未响应比例扣至多 25 分，平均延迟高于 30 ms、抖动高于 15 ms 各扣 10 分，最低 0 分。分数只供参考，修复仍依据实际检测。

点击进程流量页的开启统计，允许 Windows 运行独立辅助进程。ETW 只累计 TCP/UDP 事件的 PID 和字节数，按约 2 秒窗口展示前 12 名。统计涵盖回环、隧道等，短连接、缓冲和事件丢失可能导致偏差。退出或停止后终止采集。网速悬浮窗默认关闭，在网络监控页或托盘切换，左键拖动、右键隐藏。位置靠近任务栏，不嵌入 Explorer。

分级修复按链路、地址和 DNS、认证逐步进行，每步复查。自动模式不重启网卡或改写系统代理。

日、周、月流量是程序运行期间的估算，按名称过滤常见虚拟网卡。`usage.sqlite` 保存约 40 天的汇总，不作为运营商计费依据。

## 从源码运行

使用 Windows x64、Python 3.14、Microsoft Edge 和 WebView2。进入本目录后执行以下 PowerShell 命令。

    python -m venv .venv
    .\.venv\Scripts\python -I -m pip install -r requirements-lock.txt
    .\.venv\Scripts\python -I -m pip check
    .\.venv\Scripts\python main.py

## 测试

    .\.venv\Scripts\python verify.py
    .\.venv\Scripts\python main.py --check-ui ui-check.json

第二条命令仅检查当前网络和界面，不提交认证。测试报告包含本机网络信息。

## 构建与贡献

使用 PowerShell 7 运行 `./build.ps1`，分发时保留完整的 `dist/CampusLink` 目录。使用 [Inno Setup](https://jrsoftware.org/isinfo.php) 和 `./release.ps1` 生成安装包、源码包和校验文件。编译器遵循[工具许可](https://jrsoftware.org/files/is/license.txt)。Windows 凭据保护和 .NET 加密组件由系统提供。

[版本记录](CHANGELOG.md) · [贡献指南](CONTRIBUTING.md) · [安全说明](SECURITY.md) · [第三方声明](THIRD_PARTY_NOTICES.md)

## 开源依赖与致谢

以下 27 项对应 [Windows 依赖锁定表](requirements-lock.txt)。项目名链接到对应版本的 PyPI 发布页，许可栏链接到该版本的本地声明。分类按主要用途划分，安装依赖不代表每个模块都进入了 EXE。

### 应用直接使用

| 项目 | 版本 | 用途 | 许可证及原文 |
|---|---|---|---|
| [pywebview](https://pypi.org/project/pywebview/6.2.1/) | 6.2.1 | Windows 桌面窗口及 Python 与网页之间的通信 | [BSD-3-Clause](licenses/pywebview/) |
| [playwright](https://pypi.org/project/playwright/1.66.1/) | 1.66.1 | 驱动 Edge 完成认证和表单测试 | [Apache-2.0](licenses/playwright/) |
| [requests](https://pypi.org/project/requests/2.34.2/) | 2.34.2 | 网络探测、门户跳转识别 | [Apache-2.0](licenses/requests/) |
| [psutil](https://pypi.org/project/psutil/7.2.2/) | 7.2.2 | 网卡计数、进程信息 | [BSD-3-Clause](licenses/psutil/) |
| [pywintrace](https://pypi.org/project/pywintrace/0.2.0/) | 0.2.0 | 读取 Windows ETW 网络事件 | [Apache-2.0](licenses/pywintrace/) |
| [pystray](https://pypi.org/project/pystray/0.19.5/) | 0.19.5 | 托盘菜单和图标，发行版附可替换源码 | [LGPL-3.0-or-later](licenses/pystray/) |
| [pillow](https://pypi.org/project/pillow/13.0.0/) | 13.0.0 | 图标解码和绘制 | [MIT-CMU 及附带组件许可](licenses/pillow/) |
| [pythonnet](https://pypi.org/project/pythonnet/3.2.1/) | 3.2.1 | 通过 CLR 调用 WinForms 绘制悬浮窗 | [MIT](licenses/pythonnet/) |

### 运行依赖与兼容库

| 项目 | 版本 | 用途 | 许可证及原文 |
|---|---|---|---|
| [bottle](https://pypi.org/project/bottle/0.13.5/) | 0.13.5 | pywebview 的本地 HTTP 服务依赖 | [MIT](licenses/bottle/) |
| [certifi](https://pypi.org/project/certifi/2026.11.20/) | 2026.11.20 | 根证书集合 | [MPL-2.0](licenses/certifi/) |
| [cffi](https://pypi.org/project/cffi/2.1.1/) | 2.1.1 | Python 与本地库接口 | [MIT-0 及所附声明](licenses/cffi/) |
| [charset-normalizer](https://pypi.org/project/charset-normalizer/3.5.3/) | 3.5.3 | HTTP 字符编码检测 | [MIT](licenses/charset-normalizer/) |
| [clr_loader](https://pypi.org/project/clr_loader/0.3.1/) | 0.3.1 | 加载 .NET 运行时 | [MIT](licenses/clr_loader/) |
| [greenlet](https://pypi.org/project/greenlet/3.5.6/) | 3.5.6 | Playwright 同步接口的协程切换 | [MIT AND PSF-2.0](licenses/greenlet/) |
| [idna](https://pypi.org/project/idna/3.22/) | 3.22 | 国际化域名处理 | [BSD-3-Clause](licenses/idna/) |
| [proxy_tools](https://pypi.org/project/proxy_tools/0.1.0/) | 0.1.0 | 仅用于满足 pip 依赖声明，EXE 已排除 | [声明有差异，见下文](licenses/proxy_tools/) |
| [pycparser](https://pypi.org/project/pycparser/3.12/) | 3.12 | CFFI 的 C 声明解析 | [BSD-3-Clause](licenses/pycparser/) |
| [six](https://pypi.org/project/six/1.17.0/) | 1.17.0 | pystray 兼容层 | [MIT](licenses/six/) |
| [typing_extensions](https://pypi.org/project/typing_extensions/4.16.0/) | 4.16.0 | 类型注解兼容 | [PSF-2.0](licenses/typing_extensions/) |
| [urllib3](https://pypi.org/project/urllib3/2.8.1/) | 2.8.1 | HTTP 连接池和传输 | [MIT](licenses/urllib3/) |

### 构建与打包

| 项目 | 版本 | 用途 | 许可证及原文 |
|---|---|---|---|
| [pyinstaller](https://pypi.org/project/pyinstaller/6.22.3/) | 6.22.3 | 生成 Windows 发行目录 | [GPL-2.0-or-later 含引导程序例外，部分 Apache-2.0](licenses/pyinstaller/) |
| [pyinstaller-hooks-contrib](https://pypi.org/project/pyinstaller-hooks-contrib/2026.11/) | 2026.11 | 打包钩子 | [普通钩子 GPL-2.0-or-later，运行时钩子 Apache-2.0](licenses/pyinstaller-hooks-contrib/) |
| [altgraph](https://pypi.org/project/altgraph/0.17.5/) | 0.17.5 | 构建依赖图 | [MIT](licenses/altgraph/) |
| [packaging](https://pypi.org/project/packaging/26.4/) | 26.4 | 版本及依赖解析 | [Apache-2.0 OR BSD-2-Clause](licenses/packaging/) |
| [pefile](https://pypi.org/project/pefile/2024.8.26/) | 2024.8.26 | Windows PE 文件解析 | [MIT](licenses/pefile/) |
| [pywin32-ctypes](https://pypi.org/project/pywin32-ctypes/0.2.3/) | 0.2.3 | 构建时调用 Win32 API | [BSD-3-Clause](licenses/pywin32-ctypes/) |
| [setuptools](https://pypi.org/project/setuptools/84.2.1/) | 84.2.1 | 构建支持和运行时工具 | [MIT 及附带组件许可](licenses/setuptools/) |

### 运行时和捆绑组件

- [CPython 3.14.0](licenses/CPython/LICENSE.txt) 提供解释器和标准库，包含 PSF 许可及所附组件声明。Windows 包还使用 OpenSSL、libffi 和系统 C 运行库。
- [Playwright 驱动](licenses/playwright/driver/) 包含 Node.js、Playwright Core，以及 Puppeteer 衍生部分和打包的 JavaScript 库。详见 [Node.js 声明](licenses/playwright/driver/LICENSE)、[NOTICE](licenses/playwright/driver/package/NOTICE) 和 [逐包许可](licenses/playwright/driver/package/lib/)。
- [Pillow 的第三方声明](licenses/pillow/LICENSE) 涵盖 Brotli、FreeType、HarfBuzz、Little CMS、libavif、libjpeg-turbo、libpng、libwebp、OpenJPEG、LibTIFF、XZ 和 zlib-ng。该清单来自上游安装包，实际使用的编解码器取决于构建。
- [setuptools 内含组件](licenses/setuptools/vendor/) 包括 autocommand、backports.tarfile、importlib_metadata、jaraco.context、jaraco.functools、jaraco.text、more-itertools、packaging、platformdirs、tomli、wheel 和 zipp。
- pywebview 内含 [domJSON 0.1.2](licenses/pywebview/domJSON.txt) 和 [WebView2 SDK 1.0.3856.49](licenses/supplement/WebView2-LICENSE.txt)，另见 [微软第三方声明](licenses/supplement/WebView2-NOTICE.txt)。本机 Edge、WebView2 Runtime、Windows WLAN、DPAPI、ETW 和 WinForms 按各自平台条款使用。
- proxy_tools 0.1.0 的 [包元数据](licenses/proxy_tools/METADATA.txt) 标为 MIT，[源码头](licenses/proxy_tools/HEADER.txt) 标为 BSD 并说明源自 Werkzeug。原包未附独立 LICENSE，另保留 [历史 Werkzeug 声明](licenses/supplement/Werkzeug.txt) 供核对，不将其视为上游已经澄清的授权。

### 许可证与再分发

参见 [第三方声明和替换说明](THIRD_PARTY_NOTICES.md) 与 [原文校验清单](licenses/SHA256SUMS)。第三方组件保留各自的版权和授权。原创代码采用 [MIT 许可证](LICENSE)。
