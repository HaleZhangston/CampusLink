$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$compiler='build\compiler\ISCC.exe'
if (!(Test-Path $compiler)) { $compiler=(Get-Command ISCC.exe).Source }
$version = & .\.venv\Scripts\python -c 'import lifecycle; print(lifecycle.VERSION)'
if ($LASTEXITCODE) {throw '无法读取版本'}
& $compiler /Qp "/DVersion=$version" setup.iss
if ($LASTEXITCODE) {throw '安装包编译失败'}
$file=Get-Item "release\CampusLink-$version-Setup.exe"
(Get-FileHash $file.FullName).Hash.ToLower()+'  '+$file.Name | Set-Content ($file.FullName+'.sha256') -Encoding ascii
& .\.venv\Scripts\python package_source.py
if ($LASTEXITCODE) {throw '源码包生成失败'}
