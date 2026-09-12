# Runs the maintained one-image pipeline with a local example or an explicit image.
[CmdletBinding()]
param(
    [string]$Image,
    [string]$OutputRoot,
    [int]$Limit = 3
)

$ErrorActionPreference = 'Stop'
$repo = Split-Path $PSScriptRoot -Parent
if (!$Image) { $Image = Join-Path $PSScriptRoot 'selected-input\ti-photo-13.jpg' }
if (!$OutputRoot) { $OutputRoot = Join-Path $PSScriptRoot 'demo-output' }

$python = Join-Path $repo '.venv-ocr\Scripts\python.exe'
if (!(Test-Path -LiteralPath $python)) { throw "Missing OCR environment: $python" }
if (!(Test-Path -LiteralPath $Image -PathType Leaf)) { throw "Image not found: $Image" }

$env:PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK = 'True'
& $python (Join-Path $repo 'scripts\run_pipeline.py') --image $Image --output-root $OutputRoot --limit $Limit
if ($LASTEXITCODE -ne 0) { throw 'Pipeline failed. See the generated pipeline-report.json.' }
