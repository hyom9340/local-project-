# 算法解释与演示讲稿

## 代码核查结论（2026-09-08）

昨晚交付的是可人工复核的 **OCR 预标注基线的整理、修正与演示版本**，不是已完成训练、已量化验收的自研字段模型。历史工作已经多次实现并导入过“带字段类别的预标注”，并非只输出 OCR 文字框；昨晚的重点是将该能力对齐当前 Key Fields 标准、修正规则并整理为可演示流程。当前链路的价值是：把票据图片变为带字段类别、原文、坐标和商品关联关系的候选标注，降低人工录入工作量；人工提交后的 `annotations` 才是后续训练可使用的真值。

### 历史与当前版本的关系

| 阶段 | 已确认事实 | 不能由此推导的结论 |
|---|---|---|
| 历史 OCR 预标注 | 历史记录显示 OCR 结果已被赋予字段类别并导入 Label Studio；项目 8 是旧 evidence schema 的 OCR Preview | 预览任务已经人工提交或可直接作为训练真值 |
| 当前 Key Fields 演示 | 项目 9 使用本次 Key Fields 字段配置，导入了 3 个带 prediction 的真实票据样本 | 三张样本代表所有票据版式的准确率 |
| 人工审核 | Label Studio 支持编辑文本、框、标签和 `item_group`，并可提交 annotation | 当前所有历史项目均已通过质量审核 |
| 模型训练 | 已具备采集候选标注和导出人工真值的前置流程 | 已有自主训练模型、固定数据划分或正式效果指标 |

因此对老师的准确表述应是：**“我们此前已完成多轮关键字段预标注和 Label Studio 对接；目前展示的是按最新版 Key Fields 规范整理后的规则式预标注流程。自主训练与全数据集评估仍是下一阶段。”**

| 层次 | 当前实现 | 可以说明 | 不应说明 |
|---|---|---|---|
| 图片 | 以标准图片作为唯一坐标基准，OCR 与 Label Studio 使用同一图像字节 | 框坐标可追溯到待审核图片 | 所有历史图片均已完成方向/质量治理 |
| OCR | 预训练 PaddleOCR 读取文字及文本框 | 能提供文字候选、位置和 OCR 置信度 | OCR 分数等于字段识别准确率 |
| 字段判断 | 正则、关键词、同一行/左右邻近关系、排除规则 | 能解释每个候选为何被提出 | 已具备通用语义理解或所有版式泛化能力 |
| 商品关联 | 按纵向位置聚类为行，并合并相邻数量/单价续行 | 描述、数量、成本可作为同一商品组审核 | 所有包装规格都能自动区分为数量或描述 |
| 人审与导出 | 人工 `annotations` 导出；拒绝把 prediction 当真值 | 训练数据有人工确认入口 | 演示预标注本身已经是训练真值 |

本次仅能确认源文件在 2026-09-08 00:04--00:27 间被集中更新；该目录不是 Git 仓库，不能用提交历史证明逐项变更。代码中的 8 个回归用例覆盖关键防错规则，但本次复跑受环境缺失影响未完成。

### 当前运行风险（应在演示前修复）

- `demo/run_demo.ps1` 和 README 指向项目内 `.venv-ocr`，但该解释器当前不存在。
- 演示脚本调用的 `scripts/normalize_invoice_batch.py` 当前不在项目目录中。
- 因此不能将“可双击完整复现”作为已核验结论；先恢复脚本与独立 OCR 环境，再运行回归测试和三张样本演示。

## 可以先对老师这样说

> 当前系统使用预训练 PaddleOCR 获取文字及坐标，再用关键词、文本格式和空间位置规则识别 Key Fields。我们把同一商品的描述、数量和成本关联起来，转换成 Label Studio 可以编辑的预标注。人工确认后再导出训练真值。目前关键字段判断主要是规则方法，还不是我们自主训练完成的字段模型。

这能明确回答“能否超出 text blocks”：OCR 文字块只是中间结果；最后输出含有字段类别、原文值、位置和商品分组。

## 处理流程

```mermaid
flowchart TD
    A[原始票据图片] --> B[应用 EXIF 方向并生成标准图片]
    B --> C[PaddleOCR 文字检测与识别]
    C --> D[文字、坐标、OCR 置信度]
    D --> E[关键词和格式匹配]
    D --> F[按坐标重建行并关联商品]
    E --> G[当前 Key Fields 证据]
    F --> G
    G --> H[坐标与图片一致性校验]
    H --> I[Label Studio predictions]
    I --> J[人工修改、分组、确认缺失]
    J --> K[annotations 导出为训练真值]
```

### 关键判断逻辑（伪代码）

```text
lines = PaddleOCR(image)                         # 每条含 text、box、score
rows  = group_by_vertical_centre(lines, tolerance)

for line or row in lines + rows:
    if explicit_document_title(line): emit(document_type/title)
    if labelled_abn(line):          emit(seller_abn, original_text)
    if labelled_invoice_number(line): emit(document_number)
    if total_label(line) and not excluded_total(line): emit(total)
    if explicit_gst(line) and value_is_not_total(line): emit(gst)

for row above total:
    if has_left_description(row) and has_right_money(row) and not metadata(row):
        item = create_item_group(row)
        append_nearby_quantity_or_rate_continuation(item)
        emit(description, cost, optional_quantity, item_group)

export predictions for review
export annotations only after a person submits the review
```

这里的 `tolerance` 不是固定像素：取 `max(10, 0.65 × 中位文字高度)`，以适应不同分辨率的票据。日期与 GST 的跨框配对还要求候选值在标签右侧，且两框纵向中心足够接近；这能减少跨行误配，但仍属于可调启发式阈值。

## 1. 图片标准化：固定坐标基准

设计入口为 `scripts/normalize_invoice_batch.py`。注意：截至本次核查，该文件未在当前项目目录中，所以下文描述的是设计意图和既有演示产物中的流程，不能视为当前可直接执行的实现。

应用 EXIF 方向，转换为 RGB，按需要缩放，保存没有活动旋转标记的新图片，并记录原图和新图 SHA-256、尺寸。若图片仍横置，当前入口会要求人工检查，不声称自动解决所有拍摄方向。

OCR 的自动方向分类、文档去畸变和文字行旋转均关闭，使结果坐标与这张标准图片处于同一像素空间。此后不再变换图片；传给 Label Studio 的是同一份字节。

## 2. OCR：只负责读文字与定位

入口：`run_keyfields_ocr.py::main` 中的 `PaddleOCR(...)` 和 `ocr.predict(...)`。

本机运行日志确认使用缓存的 `PP-OCRv6_medium_det` 与 `PP-OCRv6_medium_rec`。检测模型定位文字区域，识别模型读取区域内文字。返回：

```text
text   = "GST INCLUDED IN TOTAL"
box    = [x1, y1, x2, y2]
score  = OCR 文字识别置信度
```

这个 score 不等于“字段类别正确的概率”。字段判断发生在下一层。

## 3. 关键字段提取：文字模式 + 几何关系

入口：`run_keyfields_ocr.py::extract_fields`，复用 `run_optimized_region_trial.py::conservative_fields` 和 `group_rows`。

| 字段/情况 | 当前实际算法 | 边界 |
|---|---|---|
| 单据标题 | 匹配 Tax Invoice、Invoice、Receipt、Bill 等文字；Tax Invoice 另作为标题证据 | 无标题类型推断还未完成 |
| 单据号 | Invoice/Receipt 与 No./Number/#/: 的明确组合，然后取编号 | 单独的 No. 暂可能漏检 |
| 卖方名称 | 从顶部候选文字获取商家名称，过滤 Served、Cashier、Date 等工作人员/元信息 | 不是通用商家实体识别模型 |
| ABN | ABN 附近匹配 11 位数字，保留原文空格 | 不等同于验证 ABN 有效性或 GST 注册状态 |
| 开票日期 | 匹配日期行；排除 due/expiry/delivery；日期与标题分框时找同一行右侧值 | 当前主要支持数字日期格式 |
| 到期日 | 复用明确 Payment Due/Due Date 标题规则 | 缺少明确标题时可能漏检 |
| 总金额 | Total/Grand Total/Amount Due 配合金额；排除 Subtotal、Balance、Rounding、Total Items | 复杂版式仍可能有候选歧义 |
| GST 金额 | 明确 GST/Tax 数字行，或 GST 标题同一行右侧唯一金额 | 不从总额计算 GST |
| 含税声明 | 保存 GST INCLUDED / INCLUDES GST 等可见原文 | 不自动把全票声明复制成逐行事实 |
| 付款方式 | 从付款区匹配 EFT、Cash、Mastercard 等简短方法词 | 当前不能保证完整覆盖 BSB/BPAY 等所有付款指令 |
| 买方身份 | 对 Buyer/Recipient/Bill To/Invoice To 的明确标签和值进行匹配 | 跨行买方信息及其他标题暂需人工补充 |
| 应税范围 | 匹配 fully taxable、all ... taxable、明确 taxable 百分比等证据 | 尚未实现所有逐行应税标记的归属 |

同一行分离值的当前几何门槛：日期的竖直中心差小于 `max(8, 0.5 × 两框较小高度)`；GST 的竖直中心差小于 `max(6, 0.45 × 两框较小高度)`，并且金额在标题右侧、唯一符合条件。这是启发式规则，不是模型学到的关系。

## 4. 商品行重建与分组

`group_rows` 先按文字框中心 y 和 x 排序，使用 `max(10, 0.65 × 中位文字高度)` 作为行聚类容差，再从左到右连接文字。

在最终 Total 上方寻找“描述 + 右侧金额”的行，排除付款、税额、总计等区域。把邻近的数量/重量/单价续行并入对应商品，输出同一 `item_group` 的：

```text
line_items.description
line_items.quantity
line_items.cost
```

本次修复：旧规则看到商品名中的 `2KG` 就可能把整行当作续行，因此漏掉酸奶。当前严格模式只在行首符合数量/重量模式时把它当作续行；包装规格仍留在商品描述中，不自动当作购买数量。

描述和金额若已有独立 OCR 框，就直接用真实框；仅当文字和值被 OCR 合在一个框中时，才按字符相对位置近似切分子框。这是已知的位置精度限制，可在 Label Studio 修改。

## 5. Label Studio 格式转换

入口：`run_keyfields_ocr.py::to_results`。

像素框转百分比：

```text
x = 100 × x1 / W
y = 100 × y1 / H
width  = 100 × (x2 - x1) / W
height = 100 × (y2 - y1) / H
```

每个字段用同一个 region ID 连接：

- `rectangle`：位置；
- `labels`：字段类型；
- `textarea`：识别文字；
- 商品字段额外用 `item_group` 保存关联编号。

`data.image` 对应模板的 `$image`。图片内嵌编码只改变传输形式，不重新压缩像素。导入前验证 SHA-256、EXIF、宽高、坐标和所有标签/控件。

## 6. 从预标注到 ground truth

当前 `predictions` 中的值可能错或漏，必须人工检查。没有检出某字段只记为 `not_detected_needs_review`。检查整张图片后确认不存在，才勾选 `confirmed_absent`。

人工导出入口：`export_reviewed_keyfields.py::convert`。只读取 `annotations`，不把 prediction 或导入时的结构化快照当作真值。这样人工改过的文字、框和分组才能进入训练集。

## 老师可能追问的三个问题

**“这是你们自己训练的模型吗？”**

现在使用预训练 PaddleOCR；项目自定义部分是字段规则、分组、数据契约和审核流程。自主模型训练是后续工作。

**“能自动判定字段不存在吗？”**

目前能记录未检出并让人工确认缺失，还不能可靠地区分“真实不存在”和“OCR 漏检”。这部分需要缺失标签、人工真值和评估。

**“效果有多好？”**

当前验证是选定演示样本的运行和格式正确性，不是全数据集准确率。需要固定测试集评估字段 precision/recall、字段值匹配、框定位和商品分组。不能用 OCR 置信度代替这些指标。

仍缺：Yuhui 方法的具体代码/论文。如果老师指的是另一套算法，我们需要材料才能逐项对比，不能把当前规则直接称为 Yuhui 的方法。
