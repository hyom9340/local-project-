# 项目全部产出总结

更新时间：2026-09-11 11:55（Australia/Sydney）

## 1. 当前成果概览

我们已经在原 OCR 项目之外建立独立实验副本，并完成以下链路：

```text
标准化原图
  ├─ Azure JSON → 新版 keyfield → Label Studio predictions
  ├─ 本机 PaddleOCR → 行重建/row_id → 规则抽取 → Label Studio predictions
  └─ GPT-5.6 视觉识别 → 新版 keyfield predictions

PaddleOCR-v3.x / Yuhui PP-StructureV3
  └─ 版面、OCR、XY-Cut 顺序证据 → block_id / row_id

三套预测 → 字段对齐与冲突分析 → Label Studio 人工核验
         → reviewed annotation → 真正 ground truth → Precision/Recall/F1
```

实验副本位于 `keyfields-azure-rules-trial`。原项目 `keyfields-update` 的源码和配置经过 SHA-256 复核，变化文件数为 0。

## 2. 新版 keyfield 标准

字段来自下载的 Azure JSON 中 `contents[].fields`，没有使用旧 PDF 字段替代：

- `document_type`: array
- `document_number`: string
- `total_cost`: number
- `seller_business_name`: string
- `date_of_expense`: date
- `date_of_issue`: date
- `paid`: boolean
- `is_total_cost_equal_to_or_higher_than_1000`: boolean
- `seller_abn`: string
- `gst`: number
- `payment_due_date`: date
- `payment_options`: boolean
- `buyer_identity`: string
- `taxable_sale_extent`: number
- `line_items`: array

`line_items` 子字段：

- `nature_of_expense`: string
- `total_item_cost`: number
- `quantity`: number
- `service_extent`: string

规则约束：`0` 和 `false` 是有效值；`null` 表示未得到可靠值；“未识别”不能自动解释为“图片中不存在”。

字段统计和来源见 `KEY_FIELDS_FROM_DOWNLOADED_JSON.md`。

## 3. 独立副本与环境隔离

- 副本保留原有 OCR 入口、配置、文档和演示输入。
- Label Studio 使用独立数据库 `ls-trial-data/label_studio.sqlite3`。
- PP-StructureV3 新依赖安装在副本专用 `.venv-paddle-native`。
- 原 OCR Python 环境只复用，没有升级或修改。
- `original_hashes.json` 保存原项目文件哈希；最新核验结果为 0 个变化。
- 测试项目和正式项目相互隔离。

## 4. 样本与文档匹配

小批量实验最初匹配 9 个候选。经图片内容检查，`cc-photo-5` 被移除：原图是 BP MASCOT，而对应 Azure JSON 是 K KIM，说明仅凭文件名和尺寸不能判断为同一文档。

最终使用 8 个通过身份检查的样本：

- `cc-photo-4`
- `cc-photo-6`
- `ti-photo-28`
- `ti-photo-29`
- `ti-photo-30`
- `r-file-1`
- `r-file-2`
- `r-file-3`

样本审核记录见 `sample_review.json`；未匹配文件和 EXIF/方向阻塞项记录在 `runs/initial/manifest.json`。

## 5. Azure JSON → Label Studio

`trial.py` 已实现：

- 读取 `contents[].fields`。
- 递归处理数组、对象和 `line_items`。
- 保留字符串、数字、日期、布尔值和数组类型。
- 解析 Azure `D(page,x1,y1,...,x4,y4)` 四点坐标。
- 按 Azure 页面尺寸转换为 Label Studio 百分比 polygon。
- 保留页码、原始 source、confidence、字段值和明细组号。
- 无坐标字段保存在 `typed_fields` 文档级 JSON 控件中。
- 输出为 predictions，不冒充 annotation 或 ground truth。

产物：

- `runs/initial/azure_raw/`
- `runs/initial/azure_tasks.json`
- `runs/initial/previews/`
- `runs/initial/label_config.xml`

## 6. 本机 PaddleOCR＋规则抽取

在不优化 OCR 模型的前提下复用了原有 PaddleOCR、图片规范化和字段规则，并映射到新版 Azure keyfield。

已实现：

- OCR 使用与 Label Studio 展示完全相同的标准化 PNG。
- 关闭会破坏坐标映射的方向矫正和展开变换。
- 保存 OCR 原文、confidence 和 bbox。
- 金额、日期和布尔值转换为统一类型。
- `total_cost >= 1000` 产生可追溯的布尔推导。
- 付款状态只在出现明确证据时输出。
- 规则未找到字段时保持 `null/not_detected_needs_review`。
- 生成新版字段 predictions 和坐标预览。

同样的 8 个样本已重新运行一次，结果位于：

- `runs/native-ocr-rerun-20260911/local_raw/`
- `runs/native-ocr-rerun-20260911/local_tasks.json`
- `runs/native-ocr-rerun-20260911/previews/`

识别区域数量：

| 文档 | 字段证据区域 |
|---|---:|
| cc-photo-4 | 5 |
| cc-photo-6 | 6 |
| ti-photo-28 | 13 |
| ti-photo-29 | 16 |
| ti-photo-30 | 15 |
| r-file-1 | 10 |
| r-file-2 | 10 |
| r-file-3 | 13 |

## 7. 行内容复现：CORD＋Yuhui＋几何行重建

新增了三种互补的行结构处理：

- `scripts/row_rebuilder.py`：按 OCR 框垂直中心聚类，按水平方向排序，生成稳定 `row_id`、`line_ids`、完整行文本和联合 bbox。
- `scripts/cord_rowid.py`：将 CORD `gt_parse.menu` 转换成稳定行号，用于开发和结构验证；CORD 数据不作为澳洲票据 ground truth。
- `scripts/native_row_adapter.py`：从 Paddle/Yuhui 原生观察结果中提取有序文字/版面块，保留 `block_id` 和原始记录。

行号是证据关联标识，不等于自动确认该行是商品。商品行仍需规则判定和人工复核。

## 8. PaddleOCR-v3.x / Yuhui 原生版面实验

副本通过专用环境成功运行 `PPStructureV3` 原生观察器。

代表样本 `ti-photo-29`：

- 原图：`runs/initial/images/ti-photo-29-p1.png`
- 本机 OCR 文字块：66
- 几何重建行：35
- Paddle/Yuhui 去重版面/文字块：199
- 输出：`runs/full-chain-experiment/ti-photo-29/paddle_native_observer.json`
- 本机行规则：`runs/full-chain-experiment/ti-photo-29/local_rules.json`
- 三方结果：`runs/full-chain-experiment/ti-photo-29/three_way_comparison.json`

该样本中 Azure 和本机规则的 `total_cost` 均为 17.54，状态标记为 `agreed`。一致只表示预测相同，不代表一定正确。

## 9. GPT-5.6 视觉识别

创建了独立 `gpt-5.6-sol` 任务，对同一批 8 张标准化 PNG 逐张进行视觉读取。任务被要求不读取 Azure 或本机 OCR 字段答案，以降低对照数据泄漏。

输出特征：

- 8 个文档。
- 每个文档包含完整 15 个新版字段。
- 每个字段包含 `value`、`evidence_text`、`confidence` 和 `status`。
- 22 个唯一行项目 `row_id`。
- 保留 0、false、null 和未解决状态。
- 输出明确标记为 prediction，不是 ground truth。

产物：

- `runs/gpt56-vision-20260911/gpt56_results.json`
- `runs/gpt56-vision-20260911/README.md`

## 10. 三方合并和冲突处理

`combine_three_way.py` 将 Azure、本机规则和 Paddle 原生证据保存到一个可追溯文件中。

- 原始结果分别保留，禁止互相覆盖。
- 可用预测值完全一致时标记 `agreed`。
- 值不一致或证据不足时标记 `needs_review`。
- 不自动选“赢家”。
- 不把三方一致升级为 ground truth。

## 11. Label Studio 实际验证

Label Studio 地址：`http://127.0.0.1:8089/`

测试账户：`trial@example.local`。

已建立项目：

- Project 5：Azure 导入往返实验。
- Project 6：本机 OCR 导入往返实验。
- Project 8：同一 8 样本的本机原生 OCR 重跑结果。

Project 5 和 6 实际导入各 8 个任务和 8 份 prediction。实验修改并成功恢复：

- 普通字段值。
- 数字零值。
- 布尔 `false`。
- `null`。
- polygon 坐标。
- 区域转录文本。
- 无坐标字段。
- `confirmed_absent`。

两个项目均为 `roundtrip_exact=true`。详细记录见 `runs/initial/ls_roundtrip_report.json`。往返中使用的合成修改只用于验证格式，不是 ground truth。

## 12. 三种识别结果的临时分析

比较对象：

1. Azure Document Intelligence。
2. 本机 PaddleOCR＋规则抽取。
3. GPT-5.6 视觉识别。

8 个实验样本中，只有 5 个与现有参考集重叠：`cc-photo-4`、`cc-photo-6`、`r-file-1`、`r-file-2`、`r-file-3`。

临时代理评分：

| 方案 | Accuracy | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| Azure | 0.973 | 0.956 | 0.956 | 0.956 |
| 本机 OCR＋规则 | 0.573 | 0.565 | 0.289 | 0.382 |
| GPT-5.6 | 0.707 | 0.611 | 0.733 | 0.667 |

评分口径：值错误计一次 FP 和一次 FN；0 和 false 不是缺失。完整机器可读结果位于 `runs/three-way-analysis-20260911/metrics.json`，摘要位于同目录 `REPORT.md`。

## 13. 为什么这些分数还不能作为正式准确率

当前参考文件 `runs/evaluation_30/visual_verified_ground_truth.json` 的 provenance 明确说明：

- 它来自之前 Codex 模型的视觉检查。
- 不是独立人工核验结果。
- 部分 `line_items` 来自 Azure candidates。
- 当前 8 个样本只覆盖其中 5 个。

因此 Azure 的高分可能受到参考答案污染，当前指标只能称为“临时代理评分”，不能写成正式模型性能或论文最终结果。

## 14. 正确的 ground truth 生产流程

正式标准答案应通过以下流程产生：

```text
原图
→ 导入一套预标注到 Label Studio
→ 人工逐字段检查原图
→ 修改错值和坐标
→ 补充漏检字段
→ 删除误检字段
→ 明确标记 confirmed_absent
→ 检查 line_items 的行关联和 row_id
→ 提交 annotation
→ 第二人复核或抽样复核
→ 导出 reviewed ground truth JSON
```

Azure、本机 OCR 和 GPT-5.6 都只能作为预标注或对照，不应直接成为 ground truth。

## 15. 已完成测试

- 新版字段名和类型测试。
- 0、false、null 和缺失值测试。
- 多页、多 source 和四点坐标测试。
- CORD row_id 转换测试。
- 几何行重建测试。
- Paddle native block 提取测试。
- 三方冲突状态测试。
- Label Studio prediction/annotation 隔离测试。
- `confirmed_absent` 冲突检查。
- JSON 解析检查。

当前自动测试：6 项通过。

## 16. 主要代码和文档索引

| 文件 | 用途 |
|---|---|
| `trial.py` | Azure 转换、本机 OCR 和新版字段规则实验入口 |
| `three_way_pipeline.py` | 本机行规则与 Paddle/Yuhui 原生观察入口 |
| `combine_three_way.py` | 三方值和证据汇总 |
| `analyze_three_recognizers.py` | Azure、本机 OCR、GPT-5.6 指标与一致性分析 |
| `ls_roundtrip.py` | 隔离 Label Studio 实际往返验证 |
| `import_run_to_ls.py` | 将指定预测结果导入隔离项目 |
| `export_trial_annotations.py` | 导出并验证人工 annotation |
| `prepare_accepted_rerun.py` | 准备通过身份检查的 8 个样本 |
| `serve_trial.py` | 启动隔离 Label Studio |
| `test_trial.py` | 数据合同与回归测试 |
| `KEY_FIELDS_FROM_DOWNLOADED_JSON.md` | 从下载 Azure JSON 提取的字段标准 |
| `THREE_WAY_INTEGRATION.md` | 三合一使用说明 |
| `FULL_CHAIN_EXPERIMENT_REPORT.md` | 全链路实验报告 |

## 17. 当前最重要的下一步

在 Project 8 或新的盲审项目中把 8 张样本全部人工核验并导出。完成这一步后，重新运行 `analyze_three_recognizers.py`，将参考源换成人工导出的 ground truth，才能得到可信的三种方案 Accuracy、Precision、Recall 和 F1，并进一步分析每个 keyfield 的短板。
