# 税务识别与标注项目：需求核对与剩余事项

本清单以当前本机文件、已有演示产物和可读的 Label Studio 数据为准。**完成**表示当前仓库内有对应实现或交付物；不把历史 prediction、文档说明或项目名称当作人工真值、训练完成或效果指标。

| 工作模块 | 验收证据 | 状态 | 当前可完成的动作 / 剩余输入 |
|---|---|---|---|
| 项目目标 | 已明确为企业税务单据处理、数据标注与自主模型训练 | 已定义 | 需要指定最终优先级：字段抽取、文件分类或税务统计输出 |
| 文件类型识别 | 当前代码和字段模板针对 Tax Invoice；历史讨论含 Bill、Receipt、Bank/Card Statement | 部分完成 | 为其余类型提供最新版字段规范和标注样本；之后可扩展分类与模板 |
| Key Fields 规范 | `keyfields_schema.py`、`FIELD_SCHEMA.md`、Label Studio XML 使用同一 16 字段 | 完成（Tax Invoice） | 冻结缺失/模糊/不适用及多页、逐行应税范围的标注约定 |
| 数据收集 | 当前目录含图片和 3 张演示输入；历史目录另有试验产物 | 部分完成 | 确认可用于训练的来源、许可、去重规则、类别配额和 train/dev/test 划分 |
| 图片预处理 | `normalize_invoice_batch.py`：EXIF 转正、RGB、缩放、哈希/尺寸 manifest；单张复验已运行 | 已完成基线验收 | 扩大到全历史数据，并人工检查没有 EXIF 的侧拍图方向 |
| OCR 与字段预标注 | `run_keyfields_ocr.py` 生成字段、坐标、商品分组、预览和 import JSON；单张流水线已跑通 | 已实现，待全样本评估 | 记录字段/值/框/分组指标；补充不同金额格式与复杂版式 |
| Label Studio 对接 | 新模板、JSON 合约校验、项目 8 历史预览与项目 9 当前演示产物 | 已实现，待人工提交验收 | 在试验项目核对一张显示效果并提交人工 annotation；不覆盖历史项目配置 |
| Ground truth 制作 | `export_reviewed_keyfields.py` 只导出 `annotations`，且校验缺失状态与商品分组 | 已实现，暂无已验收数量 | 人工审核并导出；确定双人复核和争议处理规则 |
| 参考数据集研究 | SROIE/CORD 的字段与坐标结构已形成历史比较文档 | 已完成初步研究 | 选择要采用的数据版本并建立字段映射、许可和划分记录 |
| 模型训练与评估 | 尚未发现训练脚本、模型产物、数据划分或正式指标 | 未开始 | 冻结真值后选择基础模型与任务；报告 field precision/recall、值完全匹配、框 IoU、商品组准确率 |
| 老师演示 | PyCharm `00 Demo pipeline - one invoice`、单张结果和当前字段模板存在；Label Studio health 返回 200 | 可演示 | 需在登录会话中打开当前项目，演示 prediction → annotation；旧项目不要复用 |

## 本轮已处理的可执行缺口

1. 恢复了演示脚本所调用的图片标准化入口。
2. 将 `PaddleOCR` 改为只在命令行 OCR 入口加载；字段规则和导出工具可在没有 OCR 包的环境中运行回归测试。
3. 保留所有外部/人为决策为明确待输入项，不把未核验事项写成完成。

## 当前未解决的问题

1. **字段契约未与 Azure analyzer 统一**：Azure 使用 `total_cost`、`date_of_expense`、typed `number/date/boolean` 和多边形 `source`；当前使用 `total_including_gst`、原文字符串和轴对齐矩形。没有映射表之前不能直接计算结果差异。
2. **`field_status` 只是存在性快照**：代码只检查是否出现字段标签；它不能判断字段值是否正确、商品是否全部找到，也不能区分 OCR 漏检和单据真实缺失。
3. **没有自动 ground-truth evaluator**：尚未有脚本把 Azure、Label Studio annotations 和当前预测按字段/商品组对齐并计算 precision、recall、值匹配和框 IoU。
4. **人工真值数量未验收**：当前演示 prediction 已有结果，但正式训练所需 annotations、复核人、争议处理和数据划分尚未冻结。
5. **多边形坐标未保留**：PaddleOCR/Azure 可能提供四边形坐标；当前 Label Studio 使用轴对齐矩形，倾斜文字会损失几何信息。
6. **格式和版式覆盖仍有限**：金额规则主要接受两位小数；逐商品应税范围、跨行买方、无标题分类、多页票据、多栏/倾斜行和复杂折扣尚未系统处理。
7. **旧新提取器并存**：`run_keyfields_ocr.py` 依赖 `run_optimized_region_trial.py`，后者又依赖 `run_tax_invoice_trial.py`；字段名、阈值和金额规则并非完全统一，后续应合并为一套版本化规则。
8. **当前 API 读操作需要登录认证**：本机 Label Studio `/health` 返回 200，但未携带 API token 的脚本请求 `/api/projects` 和 `/api/tasks` 返回 401；现场核对项目数量需使用登录浏览器或配置只读 token。

OCR 虚拟环境和一次端到端单张运行已不再是阻塞条件。训练、数据许可、人工标注和最终业务字段定义仍需要项目资料或人工决定，不能由代码自动替代。
