# 简明操作手册：批量 OCR 和 Label Studio

这份手册只说明日常需要做的事。正常使用时，你只需要运行 3 个 PowerShell 文件，不需要直接运行 Python 文件。

## 先认识三个入口文件

| 文件 | 什么时候用 | 它做什么 |
| --- | --- | --- |
| `setup.ps1` | 新电脑第一次使用 | 创建 Python 环境并安装 OCR、Label Studio 依赖 |
| `demo\run_batch.ps1` | 每次处理一批图片 | 读取图片文件夹，执行 OCR，生成 JSON |
| `start-label-studio.ps1` | 要查看、修改标注时 | 启动本机 Label Studio |

Python 文件在 `scripts` 目录中，由上面的 PowerShell 文件自动调用。日常使用不需要双击或直接运行它们。

## 第一次使用：只运行一次

1. 打开 PowerShell。
2. 进入项目文件夹，例如：

   ```powershell
   cd "C:\tax-invoice-ocr-label-studio-pipeline-release"
   ```

3. 运行：

   ```powershell
   .\setup.ps1
   ```

看到 `Setup complete` 就完成了。以后不用重复安装。

## 每次处理一批图片：只运行一个文件

### 1. 放图片

创建一个输入文件夹，例如：

```text
D:\Invoices\incoming
```

把本次待处理的 `.jpg`、`.jpeg`、`.png` 图片直接放进去。不要再建立子文件夹；不要放 PDF；不要放同名的 `receipt.jpg` 和 `receipt.png`。

### 2. 修改或运行批处理命令

在项目根目录运行：

```powershell
.\demo\run_batch.ps1 -InputFolder "D:\Invoices\incoming" -OutputRoot ".\demo\batch-output" -Limit 100
```

你通常只需要修改两处：

| 内容 | 改什么 |
| --- | --- |
| `-InputFolder` | 改成你存放图片的文件夹 |
| `-Limit` | 改成这次最多处理的图片数 |

`-OutputRoot` 建议保持 `.\demo\batch-output` 不变。程序会自动按时间创建新文件夹，不会覆盖旧结果。

### 3. 找到结果

完成后打开：

```text
demo\batch-output\run_<时间戳>\annotations\labelstudio_import.json
```

这就是要导入 Label Studio 的文件。

同一个运行目录还有：

| 文件或目录 | 用途 |
| --- | --- |
| `pipeline-report.json` | 三个阶段是否都完成；必须显示 `passed` |
| `annotations\previews` | OCR 框的预览图，导入前先看这里 |
| `annotations\raw` | 原始 OCR 文本，排错时才需要看 |
| `annotations\structured_outputs.json` | OCR 当时的字段快照 |

## 在 Label Studio 中设置项目并导入

1. 在项目根目录运行：

   ```powershell
   .\start-label-studio.ps1
   ```

2. 浏览器打开 `http://localhost:8080`。
3. 点击 **Create Project**，输入项目名称，完成创建。
4. 打开项目的 **Settings → Labeling Interface → Code**。
5. 打开项目文件 `label-studio\keyfields_label_config.xml`，复制全部内容，粘贴到 Code 编辑器，点击 **Save**。
6. 点击项目的 **Import**，选择刚生成的 `annotations\labelstudio_import.json`。
7. 打开一张任务。在 **Regions** 中，每一项应该有标签、框和可修改的 `transcription` 文本。

如果没有看到名为 “Labeling Setup” 的页面，不是错误。创建项目后总是使用 **Settings → Labeling Interface** 设置 XML。

## 修改 value、保存和导出

打开任务后，直接在右侧 Regions 的 `transcription` 文本框修改 OCR value。修改完成点击页面的 **Update**、**Submit** 或保存按钮。

审核结束后，在 Label Studio 导出原生 JSON。然后用下面这个命令把它转换成最终字段文件：

```powershell
& .\.venv-ocr\Scripts\python.exe .\scripts\export_reviewed_keyfields.py "你的导出文件.json" ".\demo\batch-output\reviewed-fields.json"
```

这是唯一一个日常可能直接运行的 Python 文件，因为它需要你选择 Label Studio 刚导出的 JSON。输出是 `reviewed-fields.json`。

## 如果需要修改“文件地址”，改哪里

通常改 PowerShell 命令参数即可，不需要编辑 Python。

| 要改变的内容 | 推荐修改位置 | 代码位置 |
| --- | --- | --- |
| 每次图片输入目录 | 运行 `run_batch.ps1` 时的 `-InputFolder` | `demo\run_batch.ps1` 第 4、13、18 行 |
| 每次结果输出目录 | 运行时的 `-OutputRoot` | `demo\run_batch.ps1` 第 5、14、18 行 |
| 每批最多图片数 | 运行时的 `-Limit` | `demo\run_batch.ps1` 第 6、15、18 行 |
| 单张演示图片默认位置 | 只在演示时修改 | `demo\run_demo.ps1` 第 10 行 |
| Python 内置演示图片默认位置 | 只在不传参数直接运行 `run_pipeline.py` 时使用 | `scripts\run_pipeline.py` 第 18 行 |
| Python 内置默认输出位置 | 同上 | `scripts\run_pipeline.py` 第 19 行 |
| Label Studio 字段和可编辑 value 界面 | 修改 XML 后必须新建项目再导入 | `label-studio\keyfields_label_config.xml` |
| Label Studio 自动导入时所用 XML 地址 | 一般不需要改 | `scripts\import_to_label_studio.py` 第 38 行 |

`run_batch.ps1` 第 18 行会把 `InputFolder` 和 `OutputRoot` 自动传给 `scripts\run_pipeline.py`：

```powershell
& $python ... run_pipeline.py --image $InputFolder --output-root $OutputRoot --limit $Limit
```

因此你在命令中写的输入和输出地址，会一路传到 Python；不需要同时改多个文件。

## Python 文件分别做什么

| 文件 | 职责 | 一般是否修改 |
| --- | --- | --- |
| `scripts\run_pipeline.py` | 按顺序调用标准化、OCR、校验 | 否；批量入口自动调用 |
| `scripts\normalize_invoice_batch.py` | 转正图片、去 EXIF 方向、生成标准图 | 否 |
| `scripts\run_keyfields_ocr.py` | PaddleOCR 和 14 字段抽取，生成 JSON | 只有要改字段提取规则时才修改 |
| `scripts\field_extraction_support.py` | OCR 行分组和商品行重建 | 只有要改商品行规则时才修改 |
| `scripts\ocr_text_rules.py` | 金额、日期、ABN 等基础文字规则 | 只有要改基础文字规则时才修改 |
| `scripts\validate_keyfields_import.py` | 检查 JSON 能否匹配 Label Studio XML | 否 |
| `scripts\export_reviewed_keyfields.py` | 把审核后的原生 JSON 转为最终字段 JSON | 导出时使用 |
| `scripts\import_to_label_studio.py` | 通过 Access Token 自动创建项目并导入 | 可选，不熟悉时先用网页 Import |

## 最常见的三个问题

| 现象 | 解决方式 |
| --- | --- |
| `Input folder not found` | 检查 `-InputFolder` 引号内的路径是否真实存在。 |
| JSON 导入后没有可编辑 value | 回到 **Settings → Labeling Interface**，重新粘贴 `keyfields_label_config.xml` 并保存；必要时新建项目再导入。 |
| 图片框位置不对 | 不要导入；先看 `previews`，修正原图方向后重新执行批处理。 |
