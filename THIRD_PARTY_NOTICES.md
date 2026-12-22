# CampusLink 第三方软件声明

本清单与 [README](README.md) 的版本表、[依赖锁](requirements-lock.txt) 和 [许可原文目录](licenses/) 一起使用。版权归各上游权利人所有，保留原文中的许可、归属、例外条款及免责说明。列出项目不表示上游为 CampusLink 背书。没有以 CampusLink 的名义重新授权这些组件。

## Windows 发行版

请保留整个 CampusLink 文件夹，包括本文件、README、licenses 及 _internal 子目录。发行包中的组件可能比直接导入的 Python 模块更多。

* pystray 0.19.5，Copyright (C) 2016–2022 Moses Palmér。上游源码头注明 LGPL 第 3 版或后续版本，附 [LGPLv3](licenses/pystray/COPYING.LGPL)、[GPLv3](licenses/pystray/COPYING) 和 [版权头](licenses/pystray/HEADER.txt)。发行目录中的 _internal/pystray 提供实际使用的未修改 Python 源码。可在退出应用后备份并用接口兼容版本替换该目录，重新运行 CampusLink.exe。允许为调试该库的修改而进行必要的逆向工程，不对修改或替换该库施加额外限制。上游项目见 [pystray](https://github.com/moses-palmer/pystray)。
* certifi 的证书集合适用 [MPL 2.0](licenses/certifi/MPL-2.0.txt)。发行目录 _internal/certifi/cacert.pem 提供实际使用的证书数据，另见 [上游说明](licenses/certifi/LICENSE) 和 [对应版本源文件](https://pypi.org/project/certifi/2026.11.20/#files)。
* [PyInstaller 条款](licenses/pyinstaller/COPYING.txt) 包括引导程序与相关文件的链接及嵌入例外。运行时钩子另按所列 Apache 2.0 条款提供。构建用 [社区钩子](licenses/pyinstaller-hooks-contrib/LICENSE) 区分普通钩子及运行时钩子。仓库中的 hooks/hook-pystray.py 用于将托盘模块作为可替换文件打包。
* [Requests NOTICE](licenses/requests/NOTICE)、[Playwright NOTICE](licenses/playwright/driver/package/NOTICE)、[Node.js 及其依赖](licenses/playwright/driver/LICENSE)、[Playwright 内嵌代码清单](licenses/playwright/driver/package/ThirdPartyNotices.txt)、[Pillow 及编解码组件](licenses/pillow/LICENSE)、[Python 运行时](licenses/CPython/LICENSE.txt) 和 [setuptools 内置依赖](licenses/setuptools/vendor/) 均保留上游材料。OpenSSL 3 的 Apache 2.0 条款见 [OpenSSL 说明](licenses/supplement/OpenSSL.txt)。
* [WebView2 SDK 1.0.3856.49 许可](licenses/supplement/WebView2-LICENSE.txt) 和 [NOTICE](licenses/supplement/WebView2-NOTICE.txt) 来自同版本 Microsoft.Web.WebView2 NuGet 包。SDK 与用户电脑上安装的 Edge 和 WebView2 Runtime 分开。Windows、UCRT、Visual C++ 运行库等由 Microsoft 条款约束，发布方需单独核实其再分发权利。
* proxy_tools 0.1.0 上游包对许可的描述不一致。随附 [MIT 元数据](licenses/proxy_tools/METADATA.txt)、[BSD 源码标注](licenses/proxy_tools/HEADER.txt)、[MIT 标准条款参考](licenses/proxy_tools/MIT-reference.txt) 和 [Werkzeug 0.9.6 历史许可](licenses/supplement/Werkzeug.txt)。历史版本仅供溯源，不代表已确认代码抽取自此版本。上游包仅由 pip 解析依赖时安装。运行时使用自主实现的模块属性适配器，PyInstaller 排除上游实现。

## 维护方法

在项目根目录运行虚拟环境中的 Python 执行 notices.py，检查许可证清单。变更依赖时核对发行物和实际版本、更新原文及 README，再对确认过的文件更新 licenses/SHA256SUMS。不要仅更新摘要而忽略原文变化。build.ps1 会在打包后检查并复制声明，package_source.py 将相同材料加入源码包。项目原创部分按 MIT 授权。
