# Label Studio 本机部署与审核教程

本教程说明如何在 Windows 本机运行本项目附带的 Label Studio、建立正确的 14 字段项目、导入批量 OCR 结果、审核并导出。所有数据保留在本机。

## 新建项目并导入 JSON：核心操作

这是每一位使用者在生成 `labelstudio_import.json` 后需要完成的项目 setup。**先设置 Labeling Interface，再导入 JSON**；JSON 本身不包含项目的字段界面定义。

1. 打开 `http://localhost:8080`，在首页点击 **Create Project**，填写项目名称，例如 `Tax Invoice OCR Review - Batch 01`，然后完成创建。
2. 某些 Label Studio 版本会在创建向导显示 **Labeling Setup**；如果没有这个页面，直接完成项目创建即可。
3. 打开新项目，点击 **Settings → Labeling Interface**，然后切换到 **Code** 编辑器。不要选择预置图像分类、目标检测或 OCR 模板。
4. 在项目文件夹打开 `label-studio\keyfields_label_config.xml`，复制全部内容，粘贴到代码编辑器。
5. 点击 **Save**。创建向导中的按钮可能显示为 **Save & Continue**。保存后重新打开 **Settings → Labeling Interface**，确认 XML 仍存在。
6. 进入新项目的 **Import** 页面，选择本次批量结果中的：

   ```text
   demo\batch-output\run_<时间戳>\annotations\labelstudio_import.json
   ```

7. 等待导入完成。任务数应等于此次 OCR 的图片数。点击任意任务，在右侧 **Regions** 列表中确认每个 OCR 字段都显示：标签名、彩色框、以及可编辑的 `transcription` value。

8. 修改一项 value，例如 `total_cost`，并保存任务。随后从项目导出原生 JSON，确认该字段的新文本仍在 annotation 的 `result` 内。这一步证明当前项目的审核链路已正确建立。

如果第 5 步无法保存模板，或第 7 步只显示框和字段名却无法编辑 value，请停止导入更多批次。先回到 **Settings → Labeling Interface** 检查 XML；必要时新建一个空项目后重新粘贴 XML，不要修改历史项目的字段界面。

## 开始前

在 PowerShell 中进入项目根目录。系统需要安装 64 位 Python 3.10；用下面命令确认：

```powershell
py -3.10 --version
```

如果脚本被系统禁止执行，只在当前 PowerShell 窗口运行：

```powershell
Set-ExecutionPolicy -Scope Process Bypass
```

这不会修改系统范围的执行策略。

## 1. 安装环境

首次使用时，在项目根目录执行：

```powershell
.\setup.ps1
```

它会建立两套隔离环境：

```text
.venv-ocr             PaddleOCR 与数据处理
.venv-labelstudio     本机 Label Studio 服务
```

安装依赖和首次下载 PaddleOCR 模型需要网络。安装完成后不需要每次重复运行 `setup.ps1`。

## 2. 启动本机 Label Studio

执行：

```powershell
.\start-label-studio.ps1
```

浏览器打开 [http://localhost:8080](http://localhost:8080)。首次打开时，根据页面提示创建本地账号。账号、密码、项目和标注数据库只存在此电脑的 `data/app` 中，项目不会提供默认账号或密码。

服务启动后，PowerShell 会显示：

```text
Label Studio ready: http://localhost:8080
```

服务占用端口为 `8080`。如果页面出现以前的项目，说明已有一个 Label Studio 服务正在使用该端口；先关闭旧服务，或确认它确实是当前项目的本机实例。

## 3. 生成一批 OCR 任务

建立一个输入文件夹，例如：

```text
D:\Invoices\incoming
```

把要处理的 JPG、JPEG 或 PNG 票据图片直接放在其中。不要在同一个输入目录放置同 stem 的文件，例如 `receipt.jpg` 和 `receipt.png`，否则 raw OCR 与预览文件会重名，脚本会停止并提示重命名。

运行批处理：

```powershell
.\demo\run_batch.ps1 `
  -InputFolder "D:\Invoices\incoming" `
  -OutputRoot ".\demo\batch-output" `
  -Limit 100
```

每次运行都会创建一个新目录：

```text
demo\batch-output\run_<时间戳>\
```

批次成功时，先打开 `annotations\previews\` 查看框是否覆盖正确的文字。随后确认 `pipeline-report.json` 中三个阶段均为 `passed`：

```text
normalize → ocr → validate
```

准备导入的唯一文件是：

```text
annotations\labelstudio_import.json
```

它采用 `annotations`，不是 `predictions`；每个字段都有可编辑的 `transcription` value。

## 4. 手工创建兼容项目并导入（详细说明）

在 Label Studio 首页点击 **Create Project**，输入项目名称，例如 `Tax Invoice OCR Review`。

在项目的 **Settings → Labeling Interface** 页面打开代码编辑器，将下列文件的全部内容粘贴进去并保存：

```text
label-studio\keyfields_label_config.xml
```

这个步骤必须在导入前完成。OCR JSON 不会自行安装项目模板；若项目模板的 `<Image value="$image">`、控件名或字段列表不同，导入结果不能正确显示。

保存模板后，进入项目的 **Import** 页面，选择当前批次的：

```text
annotations\labelstudio_import.json
```

导入结束后，任务数应等于本批次 OCR 的图片数。打开一张任务，在 **Regions** 列表中检查每个区域是否同时有：

- 字段标签，例如 `total_cost`；
- 框选区域；
- 可编辑的 `transcription` 文本框和 value。

只看到字段名而没有可编辑 value 时，不要继续标注；应检查项目的 Labeling Interface 是否使用了仓库 XML。

## 5. 自动创建项目并导入

当界面无法保存 Labeling Interface，或者希望减少人工设置时，使用本项目的自动导入脚本。

先在 Label Studio 页面打开 **Account & Settings**，复制自己的 **Access Token**。在同一个 PowerShell 窗口设置临时环境变量：

```powershell
$env:LABEL_STUDIO_API_KEY = "你的本机Access Token"
```

然后执行：

```powershell
.\demo\run_batch_and_import.ps1 `
  -InputFolder "D:\Invoices\incoming" `
  -OutputRoot ".\demo\batch-output" `
  -Limit 100
```

该脚本会依次启动本机 Label Studio、执行批量 OCR、校验输出、创建带 14 字段模板的新项目并导入当前批次。最后打印项目 URL。Token 只存在当前终端会话中；关闭该窗口后失效。不要把 Token 写进 `.ps1`、`.env`、README 或 Git。

## 6. 审核规则

导入的结果是 OCR 草稿，不是最终真值。逐项检查：

1. 框是否覆盖了实际字段文字，而非字段标题或附近不相关文字。
2. `transcription` 是否等于票据上显示的 value。
3. `line_items` 是否是一条完整商品行；不能确认列关联时保留原文。
4. `paid` 与 1000 阈值字段是否与票据证据一致。
5. OCR 未发现字段时，不等于字段不存在；确认整张票据后才勾选 `confirmed_absent`。

修改后使用页面的保存、提交或更新操作保存 annotation。

## 7. 导出审核后的数据

在 Label Studio 的导出功能选择原生 JSON。导出文件必须保留 task、annotations、result 和 ID。保存到例如：

```text
demo\batch-output\reviewed-export.json
```

转换为结构化字段 JSON：

```powershell
& .\.venv-ocr\Scripts\python.exe .\scripts\export_reviewed_keyfields.py `
  ".\demo\batch-output\reviewed-export.json" `
  ".\demo\batch-output\reviewed-fields.json"
```

输出文件中每条 annotation 包含 `task_id`、`annotation_id`、`fields`、`confirmed_absent` 和 `evidence`。

## 常见问题

| 现象 | 处理方式 |
| --- | --- |
| `Missing Label Studio environment` | 在项目根目录重新运行 `.\setup.ps1`。 |
| 8080 已被占用 | 关闭旧的 Label Studio，或确认浏览器打开的是当前项目实例。 |
| 导入后没有 value 输入框 | 新建专用项目并导入 `label-studio/keyfields_label_config.xml`，再重新导入 JSON。 |
| 导入 API 返回 401 或 403 | 重新复制当前本地账号的 Access Token 并设置 `LABEL_STUDIO_API_KEY`。 |
| 图片方向或框错位 | 不要在 OCR 后重新压缩/旋转图片；查看 `normalized` 和 `previews`，修正原图方向后重新跑整批。 |
| JSON 校验失败 | 打开当前运行目录的 `pipeline-report.json`，不要导入失败批次。 |

## 数据位置与备份

本机 Label Studio 数据库和媒体位于项目的 `data\app` 与 `data\source`，均被 `.gitignore` 排除。需要迁移或备份审核项目时，先停止服务，再复制这两个目录到安全位置。OCR 运行结果保存在每个 `demo\batch-output\run_<时间戳>` 下，可按需要备份或清理。
