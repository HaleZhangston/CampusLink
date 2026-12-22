# 基于 Python 的校园网智能认证与网络故障自愈系统

Windows 桌面应用。Python 负责诊断、决策、认证、凭据保护、托盘和日志。界面使用 pywebview 与本地 HTML，学校网页由 Playwright 在独立 Edge 会话中打开。

[下载测试版](https://github.com/HaleZhangston/CampusLink/releases) · [兼容性与适配](docs/COMPATIBILITY.md) · [操作演示](docs/demo.gif)

![校园连接示例界面，全部使用虚构数据](docs/home.png)

在「关于与更新」中可暂停守护、切换系统通知、迁移加密资料。配色跟随系统。备份以口令加密，包含账号及密码，请勿上传。恢复时会覆盖学校配置，导入前保留本机原文件。守护暂停只在本次运行生效。运行记录提供今日、本周及本月的流量估算，按网卡名称过滤常见虚拟接口。usage.sqlite 仅在本机保存约 40 天。

安装程序用 [Inno Setup](https://jrsoftware.org/isinfo.php) 编译，遵循[工具许可](https://jrsoftware.org/files/is/license.txt)。Windows 系统密码保护和 .NET 加密组件由系统提供。测试版本尚未数字签名，下载后请先核对校验值。

## 快速开始 · v0.9.10

Windows x64 · Python 3.14 · [MIT](LICENSE) · [版本记录](CHANGELOG.md)

运行 CampusLink-0.9.10-Setup.exe，按提示安装。升级前从托盘退出旧版。打开账号与设置，识别并核对校园登录地址，保存后从概览检查连接。需要验证码或多因素认证时请手动完成。不同学校页面可能需要额外适配。

| 页面 | 用途 |
| --- | --- |
| 网络概览 | 查看有线和 Wi-Fi 连接并启动自查 |
| 网络监控与进程流量 | 观察收发速率、网卡及应用流量 |
| 关于与更新 | 重看引导、查看许可、导出精简诊断、选择更新仓库 |

更新默认关闭。启用后会向 GitHub 请求指定公开仓库的最新正式版本。安装包由用户主动下载和运行，摘要来自同一发布渠道，需信任仓库维护者。卸载保留本地账号配置和日志。

## 网络质量与兼容性

运行记录展示最近 7 个有数据的日期和 50 条链路、故障与修复事件。quality.sqlite 仅在本机保存最近 30 天的每日汇总及最多 500 条事件。在线率基于检测样本，网关延迟仅统计有响应的样本。软件重启后重新计时。

支持已确认地址上的普通表单、DDDDD/upass、username/password/login-account、loginName/loginPassword/loginButton、userId/passwd/loginBtn 和自定义选择器。按网页结构匹配，未逐校验证。专用客户端、验证码和多因素认证需手动处理。

## 运行

使用 Windows x64、Python 3.14、Microsoft Edge 和 WebView2。进入本目录后执行以下 PowerShell 命令。

    python -m venv .venv
    .\.venv\Scripts\python -I -m pip install -r requirements-lock.txt
    .\.venv\Scripts\python -I -m pip check
    .\.venv\Scripts\python main.py

运行 build.ps1 生成 dist/CampusLink/CampusLink.exe。分发时保留整个 CampusLink 文件夹。不要提交 .deps、build、dist 和用户配置。

## 故障处理

后台每轮完成后等待 15 秒。首页可手动自查。检查物理网卡、IPv4、网关响应、DNS、两个 HTTP 连通性测试及登录跳转。网关屏蔽 ICMP 时，外网正常仍算在线。所有探测直连，不修改系统代理。

Wi-Fi 断开时按优先级请求 Windows 重连已保存的网络。有线优先。登录入口需先核对并保存，自动认证仅使用保存的地址，浏览器执行填表前再次核对来源。验证码、拒绝登录和连续失败会暂停提交。修复后再次探测外网。有线断开且有已启用的校园 Wi-Fi 配置时，尝试开启无线电、重连并复查认证。网关可达且 DNS 解析失败时刷新缓存。使用 DHCP 的网卡没有有效 IPv4 地址或网关时，尝试定向续租。自动本地修复间隔至少五分钟，不修改 DNS 服务器或静态 IP。学校专用客户端、扫码和多因素认证需手动处理。

首次启动兼容读取当前 Windows 用户原 CampusNetAutoLogin 配置，保存后使用独立的 %LOCALAPPDATA%/CampusLinkPython/settings.json，密码受 Windows DPAPI 保护。日志保存在同目录 activity.log，新记录隐藏 IPv4，旧记录分享前请脱敏。点击关闭收起到托盘，右键可退出。

## 测试

    .\.venv\Scripts\python verify.py
    .\.venv\Scripts\python main.py --check-ui ui-check.json

第二条命令仅检查当前网络和界面，不提交认证。测试报告包含本机网络信息。


## 网络质量与进程排行

首页每秒更新系统网卡流量。网关延迟每次探测结束后间隔 2 秒，保留 30 个样本。小于 1 ms 的结果按 0.5 ms 估算，抖动取连续响应的相邻绝对差均值，丢包趋势按最近 5 次滚动计算。ICMP 可能被限速，网关指标不能代表所有外网目标。

健康度按 100 分起算，外网失败扣 55，DNS 失败扣 15，缺少网关扣 30。有网关响应且累计至少 4 个样本后，按未响应比例扣至多 25 分，平均延迟高于 30 ms、抖动高于 15 ms 各扣 10 分，最低 0 分。分数只供参考，修复仍依据实际检测。

点击进程流量页的开启统计，允许 Windows 运行独立辅助进程。ETW 只累计 TCP/UDP 事件的 PID 和字节数，按约 2 秒窗口展示前 12 名。统计涵盖回环、隧道等，短连接、缓冲和事件丢失可能导致偏差。退出或停止后终止采集。网速悬浮窗默认关闭，在网络监控页或托盘切换，左键拖动、右键隐藏。位置靠近任务栏，不嵌入 Explorer。

分级修复按链路、地址和 DNS、认证逐步进行，每步复查。自动模式不重启网卡或改写系统代理。

## 开发与发布

项目处于 Windows Beta 阶段。先在 Windows 保存校园 Wi-Fi，接入学校网络，在账号设置中核对登录入口再保存。多校同名网络请显式选择有线默认资料。无法自动确认时使用手动登录。

verify.py 在临时用户目录运行测试，依赖本机 Edge，浏览器请求由测试拦截。实际界面检查会访问真实网络。加上 --verify-rank 可选择验证 ETW，需管理员授权。不要把本机测试结果上传到公开仓库。

使用 PowerShell 7 运行 build.ps1，使用 package_source.py 生成 release/CampusLink-source.zip 和 SHA-256 校验文件。只将源码包内 CampusLink 目录作为仓库根目录，CI 才能识别 .github/workflows。依赖锁定文件适用于 CPython 3.14 x64。二进制分发前须另行核对捆绑组件的许可证和第三方声明。

请参阅 [贡献指南](CONTRIBUTING.md) 和 [安全说明](SECURITY.md)。原创代码采用 MIT 许可证。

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
