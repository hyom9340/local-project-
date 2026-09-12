# Tax Invoice OCR → Label Studio

[English README](README.md)

这是一个本地运行、人工审核优先的澳大利亚税务发票与收据关键字段提取项目。PaddleOCR 识别文字和坐标，规则提取器生成字段候选，再以**可编辑 annotations** 导入 Label Studio。审核人员可以修改字段标签、框和 value，之后再导出结构化结果。

仓库包含项目代码、中英文说明、字段模板、测试及一张 Coles 演示票据。批量原始数据、虚拟环境、模型缓存和历史标注不随项目分发。`.gitignore` 排除了约定位置的本地数据与运行产物；自定义输出到其他目录时，需检查是否会被 Git 收录。

## 项目定位与主要能力

本项目帮助将票据图片整理为可人工修正的字段数据，适用于字段提取原型、标注流程演示与训练数据准备。

- 支持本地 PNG、JPG、JPEG 图片。
- 使用预训练 PaddleOCR 获取文字、矩形坐标和识别置信度。
- 利用关键词、日期/金额格式和几何位置提取关键字段。
- 使用完整商品行作为 `line_items` 标注单元，保留原文。
- 生成带内嵌图片、标签、矩形和转录值的 Label Studio annotation JSON。
- 输出原始 OCR、可视化预览、字段快照和流水线报告，便于追溯。
- 从 Label Studio 原生 JSON 的 annotations 中导出字段与区域证据。

目前没有 PDF 直接读取、多页合并、自主训练字段模型、自动税务判定或准确率评估模块。Label Studio 导入、人工审核和导出需要在界面中完成，流水线不会自动操作项目。

## 工作流

```text
票据图片
  → 物理像素标准化
  → PaddleOCR 文字与坐标
  → 14 字段提取与商品行分组
  → 可编辑 Label Studio annotations
  → 人工审核
  → 审核后的结构化导出
```

OCR 和 Label Studio 任务使用同一份标准化图片字节，JSON 通过 data URL 内嵌图片。预览以该图片为底图叠加框和文字，因此预览文件本身的字节与原图不同。导入前校验器检查内嵌图像哈希、EXIF 方向、尺寸、区域坐标、字段标签和转录控件配置；真实显示效果仍需在 Label Studio 中检查。

标准化会应用 EXIF 方向、转为 RGB 并按最长边缩小，默认上限为 1280 像素。没有正确 EXIF 的横置照片不会自动转正，需先检查图片方向。OCR 禁用自动方向分类、文档去畸变和文字行旋转，以保持坐标一致。

## 字段标准

当前共 14 个字段：

`document_number`、`total_cost`、`seller_business_name`、`date_of_expense`、`date_of_issue`、`line_items`、`paid`、`is_total_cost_equal_to_or_higher_than_1000`、`seller_abn`、`gst`、`payment_due_date`、`payment_options`、`buyer_identity`、`taxable_sale_extent`。

字段定义和审核规则见 [docs/FIELD_SCHEMA.md](docs/FIELD_SCHEMA.md)。Label Studio 模板见 [label-studio/keyfields_label_config.xml](label-studio/keyfields_label_config.xml)。

| 字段 | 结构化类型 | 含义与约定 |
| --- | --- | --- |
| `document_number` | string | 发票或收据编号 |
| `total_cost` | string | 总额原文，例如 `$38.11` |
| `seller_business_name` | string | 卖方企业名称 |
| `date_of_expense` | string | 费用、购买或交易日期原文 |
| `date_of_issue` | string | 开票日期原文 |
| `line_items` | string[] | 每个商品行一个字符串，可包含数量与金额 |
| `paid` | boolean / null | 已付、未付或未知 |
| `is_total_cost_equal_to_or_higher_than_1000` | boolean / null | 总额是否大于等于 1000，未知为 null |
| `seller_abn` | string | 卖方 ABN，保留原文空格 |
| `gst` | string | GST 金额及含税声明，多段证据用分号连接 |
| `payment_due_date` | string | 付款截止日期原文 |
| `payment_options` | string | 检出的付款方式文字 |
| `buyer_identity` | string | 买方身份文字 |
| `taxable_sale_extent` | string | 明确可见的应税范围文字 |

字符串未提取到时为 `""`，商品列表为空时为 `[]`，布尔未知值为 `null`。金额和日期不自动转换为数字或 ISO 日期。`line_items` 当前不是含描述、数量、金额子字段的对象数组。`document_type` 不属于当前 14 字段契约。

## 部署要求与复现范围

| 项目 | 当前约定 |
| --- | --- |
| 操作系统 | 主要在 Windows 上验证；启动器使用 PowerShell / BAT |
| Python | 64 位 Python 3.10，使用 `py -3.10 --version` 检查 |
| OCR | 锁定文件记录 PaddleOCR 3.7.0、PaddlePaddle 3.3.1 |
| 标注服务 | 锁定文件记录 Label Studio 1.23.0 |
| 硬件 | 当前为 CPU 流程，未配置 GPU；耗时取决于图片与机器 |
| 网络 | 安装依赖和首次获取模型需要网络；有缓存后可使用本地模型 |
| 端口 | 本机 `8080`，服务绑定 `127.0.0.1` |

所有命令均在仓库根目录执行。下载安装仓库后先进入该目录；用 `Get-Location` 确认当前位置。示例路径使用引号，可替换为自己的路径。若 PowerShell 禁止执行脚本，可在当前终端运行 `Set-ExecutionPolicy -Scope Process Bypass`，其作用仅限当前进程。

锁定文件是开发环境的依赖快照，不代表已经在全新机器上完成重装验收。本项目已在开发机运行测试和 OCR 流水线；干净上传副本的测试使用既有 OCR 环境验证过。默认模型名称由当前 PaddleOCR 配置选择，代码未锁定模型文件哈希。首次下载的模型版本、库兼容性和平台差异都可能影响结果，生成的区域 ID、时间戳和路径也会变化。

## 快速开始

克隆仓库后，先执行一次环境初始化。它会分别创建 OCR 与 Label Studio 虚拟环境，并安装锁定依赖：

```powershell
& .\setup.ps1
```

只需要 OCR 时使用 `& .\setup.ps1 -SkipLabelStudio`。系统必须已安装 64 位 Python 3.10，并可通过 `py -3.10` 调用。

以下是等价的手动 OCR 环境安装方式：

```powershell
py -3.10 -m venv .venv-ocr
& .\.venv-ocr\Scripts\python.exe -m pip install -r requirements-ocr.lock.txt
& .\.venv-ocr\Scripts\python.exe -m pip check
```

运行内置单图流水线：

```powershell
& .\.venv-ocr\Scripts\python.exe .\scripts\run_pipeline.py
```

运行自己的单张票据：

```powershell
& .\.venv-ocr\Scripts\python.exe .\scripts\run_pipeline.py --image "D:\Invoices\receipt.jpg" --output-root ".\demo\pipeline-output-custom"
```

也可以运行 `demo/run_demo.ps1`，它是单图流水线包装器，接受 `-Image`、`-OutputRoot` 和 `-Limit` 参数。

### 批量输入和输出

最简单的批量入口是 `demo/run_batch.ps1`。`-InputFolder` 是包含 PNG/JPG/JPEG 的输入目录，只扫描该目录的直接子文件；`-OutputRoot` 是所有批次结果的根目录；`-Limit` 是本次最多 OCR 的图片数。

```powershell
& .\demo\run_batch.ps1 -InputFolder "D:\Invoices\incoming" -OutputRoot ".\demo\batch-output" -Limit 100
```

每次运行会在输出根目录创建独立的 `run_<时间戳>`，不会覆盖之前的批次。实际可导入文件位于：

```text
demo\batch-output\run_<时间戳>\annotations\labelstudio_import.json
```

也可以直接调用 Python：

```powershell
& .\.venv-ocr\Scripts\python.exe .\scripts\run_pipeline.py --image "D:\Invoices\incoming" --output-root ".\demo\batch-output" --limit 100
```

底层三步批量命令如下（先把图片放入 `data/raw`）：

```powershell
& .\.venv-ocr\Scripts\python.exe .\scripts\normalize_invoice_batch.py ".\data\raw" ".\demo\demo-output\batch-01\normalized" --manifest ".\demo\demo-output\batch-01\normalization.manifest.json" --max-side 1280
& .\.venv-ocr\Scripts\python.exe .\scripts\run_keyfields_ocr.py ".\demo\demo-output\batch-01\normalized" --output-dir ".\demo\demo-output\batch-01\annotations" --limit 10
& .\.venv-ocr\Scripts\python.exe .\scripts\validate_keyfields_import.py ".\demo\demo-output\batch-01\annotations\labelstudio_import.json" ".\label-studio\keyfields_label_config.xml"
```

输出的 `labelstudio_import.json` 使用顶层 `annotations`，不使用 `predictions`。每个区域在 Label Studio 的区域列表中都有可查看、可修改的 `transcription` value。

批量脚本不递归处理子目录。pipeline 会复制并标准化输入目录内全部支持图片，再按 `--limit` 选择 OCR 数量；因此 manifest 可能包含的图片数多于最终任务数。当前按文件 stem 命名原始结果与预览，避免在同一批次放入 `receipt.jpg` 和 `receipt.png` 等同名文件。

## 运行产物

单图入口默认写入 `demo/pipeline-output/run_<时间戳>/`；PowerShell 包装器默认写入 `demo/demo-output/`。单图流水线的目录为：

```text
run_<时间戳>/
├── input/                         输入副本
├── normalized/                    OCR 与标注使用的图片
├── normalization.manifest.json    源图/标准图哈希、尺寸与 EXIF
├── pipeline-report.json           normalize、ocr、validate 阶段状态
└── annotations/
    ├── labelstudio_import.json    导入 Label Studio 的文件
    ├── structured_outputs.json    OCR 字段快照与 field_status
    ├── raw/                       原始 OCR lines 和字段证据
    └── previews/                  叠加框与标签的预览图
```

报告中的 `passed` 仅代表本地流水线与格式校验完成，不代表导入 UI、人工审核或字段准确率验收完成。`structured_outputs.json` 是 OCR 当时的快照，不会随界面修改而更新。

## Label Studio 审核

完整的逐步部署、项目配置、导入、审核和导出说明见 [Label Studio 本机部署与审核教程](docs/LABEL_STUDIO_SETUP.zh-CN.md)。

第一次使用本项目，请优先阅读 [从零试运行指南](docs/BEGINNER_TRIAL_GUIDE.zh-CN.md)。它从下载项目到审核导出逐步说明完整链路。

日常操作与代码文件位置，请阅读更短的 [简明操作手册](docs/SIMPLE_PIPELINE_GUIDE.zh-CN.md)。

在克隆后的仓库中创建独立 Label Studio 环境。数据库、上传文件和媒体目录均被 Git 忽略，因此每位使用者都有独立的本地实例：

```powershell
py -3.10 -m venv .venv-labelstudio
& .\.venv-labelstudio\Scripts\python.exe -m pip install -r requirements-labelstudio.lock.txt
& .\.venv-labelstudio\Scripts\python.exe -m pip check
& .\demo\start_demo.ps1
```

首次启动后访问 [本机 Label Studio](http://localhost:8080)，按界面建立自己的本地账号，不使用预设用户名或密码。也可双击 `demo/START_DEMO.bat`；它只启动标注服务，不运行 OCR。

如果端口 8080 已有健康服务响应，启动器会复用该服务，并不会验证其数据库是否属于此仓库。看到历史项目时，应先确认正在使用的实例。仓库启动器本身还要求 `.venv-labelstudio` 已存在。

1. 新建专用项目，在 Settings → Labeling Interface 的代码编辑区粘贴 `label-studio/keyfields_label_config.xml` 的完整内容并保存。输出 JSON 不携带项目的 Labeling Interface；目标项目没有这份模板时不能直接导入并正确显示字段。
2. 在导入前检查生成的预览图。
3. 导入 `labelstudio_import.json`。
4. 打开任务并选择导入的 annotation，在 Regions 列表中查看和修改 `transcription`。应能看到实际文字输入框，而不只有字段名。`item_group` 是商品行的辅助编号。
5. 检查整个单据后再勾选 `confirmed_absent`，完成修改后使用界面的保存、提交或更新操作。
6. 导出审核后的任务，选择 Label Studio 原生 JSON 格式（保留 task、annotations、result 和 ID），然后转换：

```powershell
& .\.venv-ocr\Scripts\python.exe .\scripts\export_reviewed_keyfields.py ".\demo\demo-output\reviewed-export.json" ".\demo\demo-output\reviewed-fields.json"
```

如果界面无法设置 Labeling Interface，可以使用 API 一次性创建兼容项目并导入。先在 Label Studio 的 Account & Settings 页面复制 Access Token，然后在当前 PowerShell 会话中运行：

```powershell
$env:LABEL_STUDIO_API_KEY = "你的本机Access Token"
& .\.venv-ocr\Scripts\python.exe .\scripts\import_to_label_studio.py `
  ".\demo\batch-output\run_<时间戳>\annotations\labelstudio_import.json" `
  --title "Tax Invoice OCR Review"
```

脚本会读取仓库内的 14 字段 XML，创建新项目并导入全部 annotation tasks，最后打印项目 URL。Token 只放在当前终端环境变量中，不要写进代码、README 或 Git。

如果希望一次完成“批量 OCR → 校验 → 创建正确配置的 Label Studio 项目 → 导入”，先启动 Label Studio 并取得 Access Token，再运行：

```powershell
& .\demo\run_batch_and_import.ps1 `
  -InputFolder "D:\Invoices\incoming" `
  -OutputRoot ".\demo\batch-output" `
  -Limit 100
```

运行前设置 `$env:LABEL_STUDIO_API_KEY = "你的本机Access Token"`。该脚本会启动 Label Studio，完成本地 OCR 与格式校验，成功后才会创建新的项目并导入本次运行生成的 `labelstudio_import.json`。

导入的 annotation 是 OCR 草稿，带有 `meta.annotation_origin: ocr_draft_needs_review`。在人工审核前，不能将它作为训练真值。

此来源标记不会在人工修改后自动变为“已审核”。导出器只遍历未取消的 annotations，**无法自动区分 OCR 导入草稿与已人工审核的 annotation**，也不会根据该来源标记过滤。请只选择已审核任务导出，审核记录需另行维护。项目显示有 annotation 或已完成数量，也不能证明人工审核完成。

导出的每条记录包含 `task_id`、`annotation_id`、14 字段的 `fields`、`confirmed_absent` 和 `evidence`。每份 annotation 分别生成一条记录，多个标注者的结果不会自动合并。证据保存字段名、转录值、区域 ID 和矩形百分比坐标。只有 predictions 的任务不会被该导出器输出。

## 标注 JSON 契约

任务根级别包含 `data.image`、`annotations` 和 `meta`。每个 annotation 的 `result` 中，一个字段区域用同一个 `id` 关联三条记录：

| 控件名 | type | value 内容 |
| --- | --- | --- |
| `bbox` | `rectangle` | x、y、width、height、rotation |
| `label` | `labels` | labels 数组中的字段名 |
| `transcription` | `textarea` | text 数组中的字符串值 |
| `item_group`（可选） | `textarea` | 商品行编号 |

`to_name` 为 `image`，坐标为 0–100 的图片百分比。修改控件名时，模板、生成器、校验器和导出器必须同步。

本项目选择 annotations 作为直接编辑的导入格式，校验器拒绝 predictions 或两者混用。这是本项目工作流约定；不能据此认为 Label Studio 的所有 prediction 工作流都无法转为可编辑 annotation。

## 目录结构

| 路径 | 用途 |
| --- | --- |
| `scripts/run_pipeline.py` | 单图标准化、OCR、annotation 生成与校验 |
| `scripts/run_keyfields_ocr.py` | OCR 结果提取与 Label Studio annotation 生成 |
| `scripts/normalize_invoice_batch.py` | 图片标准化与 manifest 生成 |
| `scripts/validate_keyfields_import.py` | 导入契约校验 |
| `scripts/export_reviewed_keyfields.py` | 审核 annotation 的结构化导出 |
| `scripts/keyfields_schema.py` | 版本化 14 字段契约 |
| `scripts/run_optimized_region_trial.py` | 当前提取器仍依赖的几何行分组与保守提取函数 |
| `scripts/run_tax_invoice_trial.py` | 上述函数仍依赖的历史基础规则；不能直接删除 |
| `start-label-studio.ps1`、`serve-label-studio.py` | 本地服务的环境、数据目录与端口入口 |
| `label-studio/` | Label Studio 模板 |
| `tests/` | 确定性提取与契约测试 |
| `docs/` | 字段说明和设计文档 |
| `demo/selected-input/` | 用于复现检查的一张小型示例票据 |

## 验证

运行回归测试：

```powershell
& .\.venv-ocr\Scripts\python.exe -B .\tests\test_regressions.py
```

测试覆盖字段与模板一致性、可编辑 value、GST 和日期规则、商品行分组、布尔字段、1000 阈值以及审核结果导出。

这些是合成 OCR 框与导出结构的回归测试，不会下载模型，也不等价于真实票据准确率测试。真实图片验收需另跑流水线、检查预览、在 UI 查看 annotation，修改一项 value 后保存并导出确认。

## 常见问题

| 现象 | 排查方法 |
| --- | --- |
| `Missing OCR environment` / `Missing Label Studio environment` | 在仓库根目录安装对应虚拟环境，两套环境不要混装 |
| 依赖安装失败 | 检查 Python 3.10、网络和 wheel 平台兼容性；保留完整 pip 错误，不应假设换任意版本仍可复现 |
| 首次 OCR 加载较慢 | 模型可能正在下载或初始化；查看日志，首次运行与有缓存时耗时不同 |
| 脚本无法运行、中文注释附近报语法错误 | 使用 PowerShell 7；Windows PowerShell 5.1 遇到 UTF-8 无 BOM 脚本时可能有编码问题 |
| 图片横置或框错位 | 检查 normalized 图片物理方向；调整后重新 OCR，不能只旋转 Label Studio 显示 |
| 只看见标签、看不见 value | 检查是否打开正确项目/annotation；XML 应含 editable、perRegion 的 transcription，结果需用同一 region ID 关联 textarea |
| 导出报 `KeyError: id` | 输入应是服务导出的原生 JSON，不是尚未导入的 OCR 草稿 JSON |
| `Threshold contradicts total_cost` | 修改总额后同步修改阈值，或删除旧阈值区域，让导出根据总额计算 |
| `Unrecognized boolean evidence` | paid/阈值用 `true` 或 `false`；未知时删除对应区域，不提交空的布尔转录 |
| `Field has evidence AND is marked absent` | 删除错误证据，或取消对应缺失勾选，使标注一致 |
| 启动后出现其他项目 | 8080 可能由已有 Label Studio 实例占用，启动器复用了它 |

校验器使用 Python `assert`，不要使用 `python -O` 运行，否则检查会被禁用。

## 本地数据、备份与 Git

仓库启动的 Label Studio 使用 `data/app/` 保存应用数据，`data/source/` 是配置的本地文件根目录；OCR 默认导入依靠内嵌图片，不需要配置云存储。服务日志在 `label-studio.out.log` 与 `label-studio.err.log`，进程号在 `label-studio.pid`。

迁移或备份时保留 Label Studio 应用数据、相关图片和原生 JSON 导出，不能只保留结构化字段文件。若要停止后台服务，先通过 PID 文件核对对应进程确为本次 Label Studio，再停止该进程；关闭浏览器并不会停止服务。

上传前用 `git status --short` 和 `git ls-files --others --exclude-standard` 检查候选文件。示例图片 `demo/selected-input/ti-photo-13.jpg` 会被提交；`.gitignore` 不会自动识别或脱敏其他位置的私人票据。仓库未指定开源许可证，如需公开授权复用，应由维护者选择并添加 LICENSE。

## 开发与扩展

修改字段时先维护 `scripts/keyfields_schema.py`，再同步 XML、提取规则、JSON 生成/校验与导出；不要只修改界面显示文字。针对明确的错例添加合成回归测试，使用真实票据复查坐标和分组，并在新 Label Studio 试验项目验收。

## 限制

这是人工参与的 OCR 基线，而不是训练完成的会计或税务决策系统。OCR 文字、商品分组和字段候选都可能出错。用于训练数据或会计证据前，必须人工审核每一条 annotation。

已观察到的边界包括分框收据编号漏检、OCR 将 ABN 与前文粘连后漏检、购买日期未自动兼作费用日期、APPROVED 未自动识别为 paid，以及商品重量续行被拆成额外商品。金额格式、跨行买方信息、商品合并和复杂版式仍需人工处理。票据上的包装重量不等于购买数量，GST 金额也不应由总额猜测。

本版本目标是复现处理流程和数据契约；尚未提供跨机器完全一致输出保证、独立新机部署验收或完整数据集的性能指标。

