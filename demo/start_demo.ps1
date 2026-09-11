param([switch]$NoBrowser)
# 启动本仓库的独立 Label Studio 服务。数据库和上传文件保存在 Git 忽略目录。
# 这里不运行 OCR，也不导入 annotation。
$ErrorActionPreference = 'Stop'
$repo = Split-Path $PSScriptRoot -Parent
$service = Join-Path $repo 'start-label-studio.ps1'
if (!(Test-Path -LiteralPath $service -PathType Leaf)) { throw "Missing Label Studio launcher: $service" }
& $service -NoBrowser
$url = 'http://localhost:8080/projects/'
if ($NoBrowser) { Write-Host "Demo ready: $url" } else { Start-Process $url }
