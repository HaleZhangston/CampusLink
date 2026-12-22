$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (!(Test-Path $python)) { throw '请先按 README 创建虚拟环境' }
$env:PYTHONNOUSERSITE='1'
$env:PYTHONUTF8='1'
& $python -I -m PyInstaller --noconfirm --additional-hooks-dir hooks --onedir --windowed --name CampusLink --icon app-icon.ico --add-data "app-icon.ico;." --add-data "login.js;." --add-data "index.html;." --add-data "monitor.html;." --add-data "monitor.js;." --exclude-module proxy_tools --exclude-module numpy --exclude-module matplotlib --exclude-module pandas --exclude-module tkinter --log-level WARN main.py
if ($LASTEXITCODE) { throw '打包失败' }


& $python -I notices.py --install
if ($LASTEXITCODE) { throw '第三方声明检查失败' }
