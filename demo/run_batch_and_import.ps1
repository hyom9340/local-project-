[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$InputFolder,
    [string]$LabelStudioToken = $env:LABEL_STUDIO_API_KEY,
    [string]$OutputRoot,
    [int]$Limit = 100,
    [string]$ProjectTitle = 'Tax Invoice OCR Review'
)

$ErrorActionPreference = 'Stop'
$repo = Split-Path $PSScriptRoot -Parent
if (!$OutputRoot) { $OutputRoot = Join-Path $PSScriptRoot 'batch-output' }
if (!$LabelStudioToken) { throw 'Set LABEL_STUDIO_API_KEY or provide -LabelStudioToken.' }

& (Join-Path $repo 'start-label-studio.ps1') -NoBrowser
if ($LASTEXITCODE -ne 0) { throw 'Could not start Label Studio.' }

& (Join-Path $PSScriptRoot 'run_batch.ps1') -InputFolder $InputFolder -OutputRoot $OutputRoot -Limit $Limit
if ($LASTEXITCODE -ne 0) { throw 'Batch OCR failed; no Label Studio project was created.' }

$run = Get-ChildItem -LiteralPath $OutputRoot -Directory -Filter 'run_*' |
    Sort-Object LastWriteTime -Descending | Select-Object -First 1
if (!$run) { throw "No completed run found in $OutputRoot" }
$tasks = Join-Path $run.FullName 'annotations\labelstudio_import.json'
$python = Join-Path $repo '.venv-ocr\Scripts\python.exe'
& $python (Join-Path $repo 'scripts\import_to_label_studio.py') $tasks --token $LabelStudioToken --title $ProjectTitle
if ($LASTEXITCODE -ne 0) { throw 'OCR completed, but Label Studio project creation or import failed.' }
