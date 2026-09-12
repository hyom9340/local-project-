[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$InputFolder,
    [string]$OutputRoot,
    [int]$Limit = 100
)

$ErrorActionPreference = 'Stop'
$repo = Split-Path $PSScriptRoot -Parent
$python = Join-Path $repo '.venv-ocr\Scripts\python.exe'
if (!(Test-Path -LiteralPath $python -PathType Leaf)) { throw "Missing OCR environment: $python" }
if (!(Test-Path -LiteralPath $InputFolder -PathType Container)) { throw "Input folder not found: $InputFolder" }
if (!$OutputRoot) { $OutputRoot = Join-Path $PSScriptRoot 'batch-output' }
if ($Limit -lt 1) { throw 'Limit must be positive' }

$env:PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK = 'True'
& $python (Join-Path $repo 'scripts\run_pipeline.py') --image $InputFolder --output-root $OutputRoot --limit $Limit
if ($LASTEXITCODE -ne 0) { throw 'Batch pipeline failed. Read pipeline-report.json in the newest run folder.' }
