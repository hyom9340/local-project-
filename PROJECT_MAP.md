# 项目文件导航

此目录是当前 Tax Invoice OCR → Label Studio 工作流的唯一代码入口。原始图片、历史导出、模型与一次性运行产物均被保留，但与可维护源码分开存放。

| 位置 | 内容 | 用途 |
|---|---|---|
| `scripts/` | OCR、字段提取、图片标准化、导入校验和人工真值导出 | 可执行代码 |
| `label-studio/` | 当前 Key Fields 标签配置 | 新试验项目的配置来源 |
| `tests/` | 规则回归测试 | 运行 `python tests/test_regressions.py` |
| `docs/` | 字段契约、算法、状态与需求验收表 | 项目说明 |
| `demo/` | 演示脚本与可选示例输入 | 可复现实机演示；运行产物不提交 Git |
| `data/raw/` | 原始税务票据，禁止就地修改 | 数据来源 |
| `archive/label-studio/` | 历史导入、导出与 API 回执 | 审计资料，不是当前真值 |
| `archive/runs/` | 历史验证和单张复验输出 | 可追溯运行产物 |
| `models/` | 本地历史模型文件 | 参考/离线模型，不是当前 PaddleOCR 运行时模型 |

## 当前运行入口

```powershell
& .\.venv-ocr\Scripts\python.exe .\scripts\normalize_invoice_batch.py <输入目录> <标准化输出目录> --manifest <manifest.json>
& .\.venv-ocr\Scripts\python.exe .\scripts\run_keyfields_ocr.py <标准化输出目录> --output-dir <annotation输出目录> --limit 1
& .\.venv-ocr\Scripts\python.exe .\scripts\validate_keyfields_import.py <annotation导入JSON> .\label-studio\keyfields_label_config.xml
```

Label Studio 服务可在本仓库的 `.venv-labelstudio` 中安装；其数据库和本地文件目录 `data/app`、`data/source` 不纳入 Git。使用当前 JSON 时，应在专用试验项目中采用当前 `keyfields_label_config.xml`，而非旧 schema 项目。
