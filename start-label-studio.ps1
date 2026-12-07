[CmdletBinding()]
# 此启动器按脚本所在目录定位服务虚拟环境和数据库。
# 路径必须与真实部署相符；demo/start_demo.ps1 调用的是外层服务目录的版本。
param([switch]$NoBrowser)
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$python = Join-Path $root '.venv-labelstudio\Scripts\python.exe'
if (!(Test-Path -LiteralPath $python)) { throw "Missing Label Studio environment: $python" }
$env:COLLECT_ANALYTICS = 'False'
$env:LATEST_VERSION_CHECK = 'False'
$env:SENTRY_DSN = ''
$env:FRONTEND_SENTRY_DSN = ''
$env:LABEL_STUDIO_LOCAL_FILES_SERVING_ENABLED = 'true'
$env:LABEL_STUDIO_LOCAL_FILES_DOCUMENT_ROOT = Join-Path $root 'data\source'
$env:LABEL_STUDIO_BASE_DATA_DIR = Join-Path $root 'data\app'
$url = 'http://localhost:8080'
$running = $false
# 先检查健康端点；已有服务响应则复用，否则后台启动并等待健康检查。
try { $response = Invoke-WebRequest "$url/health" -UseBasicParsing -TimeoutSec 3; $running = $response.StatusCode -eq 200 } catch {}
if (!$running) {
    $server = Join-Path $root 'serve-label-studio.py'
    $process = Start-Process -FilePath $python -ArgumentList @(('"' + $server + '"')) -WorkingDirectory $root -WindowStyle Hidden -RedirectStandardOutput (Join-Path $root 'label-studio.out.log') -RedirectStandardError (Join-Path $root 'label-studio.err.log') -PassThru
    $process.Id | Set-Content (Join-Path $root 'label-studio.pid')
    $deadline = (Get-Date).AddSeconds(120)
    do {
        Start-Sleep -Seconds 2
        $process.Refresh()
        if ($process.HasExited) { throw "Label Studio exited. Read $root\label-studio.err.log" }
        try { $response = Invoke-WebRequest "$url/health" -UseBasicParsing -TimeoutSec 3; $running = $response.StatusCode -eq 200 } catch {}
    } until ($running -or (Get-Date) -gt $deadline)
    if (!$running) { throw 'Label Studio startup timed out. Inspect the local logs.' }
}
Write-Host "Label Studio ready: $url"
if (!$NoBrowser) { Start-Process $url }
