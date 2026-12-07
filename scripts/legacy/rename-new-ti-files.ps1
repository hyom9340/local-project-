# 历史图片编号工具：仅对不符合现有命名模式的图片追加新编号。
# TargetPath 默认是当前工作目录，并非此脚本目录；执行前要明确指定目标。
# 此脚本实际重命名文件，不属于 OCR 流水线的自动步骤。
param(
    [string]$TargetPath = ".",
    [string]$Prefix = "ti-photo"
)

$resolvedPath = Resolve-Path -LiteralPath $TargetPath
$pattern = "^{0}-(\d+)$" -f [Regex]::Escape($Prefix)
$allowedExtensions = @(".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif", ".tif", ".tiff", ".heic")

$files = Get-ChildItem -LiteralPath $resolvedPath -File |
    Where-Object { $allowedExtensions -contains $_.Extension.ToLowerInvariant() } |
    Sort-Object Name
$existingFiles = $files | Where-Object { $_.BaseName -match $pattern }
$newFiles = $files | Where-Object { $_.BaseName -notmatch $pattern }

if (-not $newFiles) {
    Write-Host "没有发现需要重新编号的新文件。"
    exit 0
}

$maxNumber = 0
$numberWidth = 2

foreach ($file in $existingFiles) {
    if ($file.BaseName -match $pattern) {
        $currentNumber = [int]$matches[1]
        $maxNumber = [Math]::Max($maxNumber, $currentNumber)
        $numberWidth = [Math]::Max($numberWidth, $matches[1].Length)
    }
}

$nextNumber = $maxNumber + 1
# 从现有最大编号继续，保留既有数字宽度；目标冲突时直接报错。

foreach ($file in $newFiles) {
    $newBaseName = "{0}-{1}" -f $Prefix, $nextNumber.ToString(("D{0}" -f $numberWidth))
    $newName = $newBaseName + $file.Extension
    $destination = Join-Path -Path $resolvedPath -ChildPath $newName

    if (Test-Path -LiteralPath $destination) {
        throw "目标文件已存在：$newName"
    }

    Rename-Item -LiteralPath $file.FullName -NewName $newName
    Write-Host ("{0}  ->  {1}" -f $file.Name, $newName)
    $nextNumber++
}
