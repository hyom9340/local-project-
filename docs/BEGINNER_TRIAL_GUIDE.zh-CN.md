# 从零试运行指南：批量票据 OCR → Label Studio

这份文档面向第一次接触本项目的人。完成后，你将得到一批可在 Label Studio 中修改字段 value 的票据任务，并能导出审核后的结构化 JSON。

全程只在你的电脑上运行。请不要把真实票据、Access Token、`data` 目录或生成结果上传到公开仓库。

## 你将完成什么

```text
图片文件夹
  → 批量 OCR
  → labelstudio_import.json
  → 新建 Label Studio 项目并安装 14 字段界面
  → 导入、修改、保存
  → 导出 reviewed-fields.json
```

预估时间：首次安装约 10–20 分钟；之后每批处理时间取决于图片数量和电脑性能。

## 第 0 步：准备条件

需要：

- Windows 10 或 11；
- 网络连接（首次安装依赖和下载 OCR 模型时需要）；
- 64 位 Python 3.10；
- 本项目文件夹，例如 `C:\tax-invoice-ocr-label-studio-pipeline-release`；
- 若干 JPG、JPEG 或 PNG 票据图片。

打开 PowerShell，检查 Python：

```powershell
py -3.10 --version
```

看到类似 `Python 3.10.x` 即可继续。若出现找不到 `py` 或找不到 Python 3.10，请先安装 64 位 Python 3.10，并在安装器中勾选 Python Launcher。

## 第 1 步：打开项目目录

在 PowerShell 输入。将路径改为你保存项目的位置：

```powershell
cd "C:\Users\你的用户名\Downloads\tax-invoice-ocr-label-studio-pipeline-release"
```

输入：

```powershell
Get-Location
```

确认显示的是项目目录，而不是 Downloads 的上级目录。

若 PowerShell 提示禁止运行脚本，在当前窗口输入：

```powershell
Set-ExecutionPolicy -Scope Process Bypass
```

这只影响当前窗口。关闭窗口后设置自动失效。

## 第 2 步：首次初始化环境

仍在项目根目录执行：

```powershell
.\setup.ps1
```

等待命令完成。它会创建：

```text
.venv-ocr             OCR 用 Python 环境
.venv-labelstudio     Label Studio 用 Python 环境
```

成功时末尾显示：

```text
Setup complete.
```

安装失败时，不要手动复制 package 文件。先确认 Python 版本和网络连接，再保留完整错误信息寻求帮助。

## 第 3 步：准备输入图片

创建一个只存放本次待处理图片的目录。例如：

```powershell
New-Item -ItemType Directory -Force "D:\Invoices\incoming"
```

把 `.jpg`、`.jpeg` 或 `.png` 票据图片复制到该目录的最外层。脚本不会扫描子文件夹。

请遵守：

- 图片文字应正常朝上；没有 EXIF 方向信息的侧拍图片要先手工旋转保存。
- 不要在同一目录放 `receipt.jpg` 和 `receipt.png` 这种同名文件。
- PDF、HEIC、Word 和 Excel 文件不会被处理。

## 第 4 步：运行批量 OCR

在项目根目录执行：

```powershell
.\demo\run_batch.ps1 `
  -InputFolder "D:\Invoices\incoming" `
  -OutputRoot ".\demo\batch-output" `
  -Limit 100
```

含义：

| 参数 | 作用 |
| --- | --- |
| `-InputFolder` | 你的原始票据图片目录 |
| `-OutputRoot` | 当前项目内保存运行结果的位置 |
| `-Limit` | 本次最多 OCR 的图片数。输入 100 表示最多处理 100 张 |

命令会依次显示：

```text
[normalize]
[ocr]
[validate]
```

首次 OCR 可能需要下载模型并且较慢。不要关闭窗口。成功时最后显示 `Completed. Results:`，并且 validate 输出类似：

```json
{"tasks": 4, "regions": 44, "image_and_contract_checks": "passed"}
```

其中 `tasks` 是成功送入 Label Studio 的图片任务数量；`regions` 是 OCR 检出的字段区域数量，字段区域数量不等于准确率。

## 第 5 步：找到本次结果并检查预览

打开：

```text
demo\batch-output\
```

选择最新的 `run_日期_时间` 文件夹。本次会用到：

```text
run_<时间戳>\annotations\labelstudio_import.json  导入 Label Studio
run_<时间戳>\annotations\previews\               带框预览图片
run_<时间戳>\pipeline-report.json                 阶段状态
```

先打开 `previews` 中几张图片，检查框是否落在正确文字附近。若图片方向错或框明显偏移，不要导入该批次；修正原图后重新运行第 4 步。

## 第 6 步：启动 Label Studio

回到项目根目录，执行：

```powershell
.\start-label-studio.ps1
```

浏览器会打开：

```text
http://localhost:8080
```

首次访问时按网页提示创建一个本地账号。这个账号只存在你的电脑。创建完成后回到首页。

## 第 7 步：新建正确的标注项目

这是最关键的一步。OCR JSON 只包含图片、框、字段和 value，**不包含 Label Studio 项目的字段界面**。所以必须先安装项目模板。

1. 在首页点击 **Create Project**，输入名称，例如 `Invoice OCR - Batch 01`，然后完成创建。
2. 如果创建向导直接出现代码编辑器，可以在此处继续；如果没有看到名为 **Labeling Setup** 的页面，这是正常的，先完成项目创建。
3. 打开新项目后，在项目页面右上角或侧栏点击 **Settings**，再选择 **Labeling Interface**。
4. 在 **Labeling Interface** 页面切换到 **Code** 编辑器。不要使用预置的图像分类、目标检测或 OCR 模板。
5. 在资源管理器中打开项目文件：

   ```text
   label-studio\keyfields_label_config.xml
   ```

6. 全选、复制 XML 内容，粘贴进 Label Studio 的代码编辑器。
7. 点击 **Save**。若从创建向导进入，按钮可能显示为 **Save & Continue**。

保存后回到项目页面。再次打开 **Settings → Labeling Interface** 时，代码应仍保留。该配置定义了任务右侧可见的字段和 `transcription` 文本框。页面应该包含字段，例如：

```text
document_number
total_cost
seller_business_name
date_of_expense
date_of_issue
line_items
...
```

不要把这份 XML 粘贴到旧的、字段不同的历史项目中。每次 schema 更新或第一次试运行，都创建新项目。

## 第 8 步：导入 OCR JSON

进入刚创建项目的 **Import** 页面：

1. 点击选择文件。
2. 选择第 5 步最新运行目录的：

   ```text
   annotations\labelstudio_import.json
   ```

3. 点击导入并等待完成。

导入完成后，项目任务数应等于第 4 步 validate 输出中的 `tasks`。打开第一条任务。

## 第 9 步：确认 value 可以修改

在打开的任务里，查看 **Regions** 列表。每个 OCR 字段应该包括：

- 一个彩色矩形框；
- 一个字段标签，例如 `total_cost`；
- 一个可编辑文本框 `transcription`，其中包含 OCR 的 value，例如 `$38.11`。

请做一次试修改：

1. 选择 `total_cost` 区域。
2. 在 `transcription` 修改文字。
3. 使用页面上的 **Update**、**Submit** 或保存按钮。
4. 刷新任务，确认修改后的文字仍存在。

如果只能看到框或字段名、却没有文本输入框，说明项目模板不匹配。进入 **Settings → Labeling Interface** 检查 XML 是否已保存；必要时新建一个项目，重新完成第 7 步，再导入 JSON。

## 第 10 步：审核一张票据

OCR 只是草稿。逐项检查：

| 项目 | 审核动作 |
| --- | --- |
| 框的位置 | 移动或缩放，使框覆盖实际 value 而不是标题 |
| 字段名 | 选择正确的 14 字段标签 |
| `transcription` | 修改为票据上可见的准确文字 |
| `line_items` | 保持一个完整商品行；不确定时保留原文 |
| 缺失字段 | 看完整张票据后才勾选 `confirmed_absent` |

完成每张任务后保存或提交。导入的 annotation 带有 `ocr_draft_needs_review`，在人工检查前不能作为训练真值。

## 第 11 步：导出审核结果

在 Label Studio 项目中选择导出，格式选择原生 JSON。将文件保存为：

```text
demo\batch-output\reviewed-export.json
```

回到 PowerShell，运行：

```powershell
& .\.venv-ocr\Scripts\python.exe .\scripts\export_reviewed_keyfields.py `
  ".\demo\batch-output\reviewed-export.json" `
  ".\demo\batch-output\reviewed-fields.json"
```

最终得到：

```text
demo\batch-output\reviewed-fields.json
```

该文件包含每条 annotation 的 14 字段、已确认缺失字段和区域证据。

## 第 12 步：下次处理新批次

下次无需重新安装环境。只需：

1. 将新图片放入新的输入目录。
2. 重复第 4 步批量 OCR。
3. 为新批次创建新的 Label Studio 项目，或在确认 schema 相同的项目中导入。
4. 重复审核和导出。

不要覆盖历史 `run_<时间戳>` 目录；每个目录代表一次可追溯运行。

## 自动方式（可选）

若你已经熟悉流程，可以跳过第 6–8 步的手动项目创建。先在 Label Studio 的 **Account & Settings** 复制 Access Token，然后运行：

```powershell
$env:LABEL_STUDIO_API_KEY = "你的本机Access Token"

.\demo\run_batch_and_import.ps1 `
  -InputFolder "D:\Invoices\incoming" `
  -OutputRoot ".\demo\batch-output" `
  -Limit 100
```

这个命令会启动服务、运行 OCR、创建带正确 XML 的新项目并导入结果。首次试运行仍建议使用手动方式完成一遍，以熟悉每个环节。

## 遇到问题时

| 现象 | 优先检查 |
| --- | --- |
| `Missing OCR environment` | 是否在项目根目录运行过 `.\setup.ps1` |
| 没有 `tasks` 或 validate 失败 | 查看该 run 目录的 `pipeline-report.json`，不要导入失败结果 |
| 8080 无法打开 | 重新运行 `.\start-label-studio.ps1`，检查是否有旧服务占用端口 |
| 导入成功但没有 value | 项目 XML 未正确保存；重新从第 7 步创建项目 |
| 图片侧放或框错位 | 修正原图方向后重新跑第 4 步，不能在 OCR 后单独旋转图片 |
| 导出转换为空 | 选择 Label Studio 原生 JSON，确保文件有 `annotations` 与 `result` |
