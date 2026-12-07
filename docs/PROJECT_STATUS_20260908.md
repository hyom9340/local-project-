# 项目整理与本机演示状态

截至 2026-09-08，本次核对了历史任务、D 盘项目文件和本机 Label Studio API/UI。范围是本税务凭证识别项目的各条工作线。

## 总目标与当前阶段

既定目标是帮助企业处理税务统计，收集、标注训练数据并自主训练模型。当前已部署的部分是 **PaddleOCR + 字段提取规则 + Label Studio 人工审核**，并未证明自主训练模型或最终税务统计系统已完成。

本次用户的两张 Key Fields 截图覆盖 Tax Invoice 和通用字段，替代旧 22 字段作为当前演示标准。`uts-general` 仓库事项按用户确认记为已完成，本次没有向远端推送。

## 各工作线

| 工作线 | 已有成果/当前状态 | 尚待完成或确认 |
|---|---|---|
| 项目目标与文件分类 | 历史讨论涵盖 Tax Invoice/Bill、Receipt、Bank/Credit Card Statement | 本阶段除 Tax Invoice 外的范围与最新版字段文件 |
| Key Fields 规范 | 新截图已映射到当前代码和 Label Studio 模板 | 无标题类型推断、缺失/模糊/不适用编码、应税范围的行级结构 |
| 数据收集 | 当前 Image 文件夹有 23 张图片；D 盘另有原图和标准化图 | 可用于训练的数据总量、来源许可、去重、各类型配额 |
| OCR 预标注 | 新环境中连续处理 3 张真实票据成功 | 复杂版式、残边、多行商品和部分字段仍漏检/错字 |
| 图片坐标处理 | EXIF 转正、同图字节、尺寸、坐标、模板检查已跑通 | 未检查整个历史数据集是否全部使用同一标准图片 |
| Label Studio | 旧项目保留；项目 9 导入 3 任务/3 predictions，浏览器可显示编辑 | 演示数据尚未人工提交为 ground truth |
| 训练数据导出 | 新转换器只读取 annotations；按 item_group 重建行项目 | 最终训练模型所需格式、训练/验证/测试划分 |
| 参考数据集 | 历史任务已讨论 SROIE、CORD 及其原始字段结构 | 演示时要采用的具体样本、版本和与新字段的映射 |
| Yuhui 方法 | 老师希望说明其关键字段识别能力 | 对应代码、论文或算法说明；未证明当前规则就是该方法 |
| 自主模型训练 | 历史目标已明确 | 基础模型、训练方式、算力、指标、验收门槛、时间表 |
| Azure 相关尝试 | 历史规划涉及 Azure | 当前账户/服务状态及其是否属于最终方案未在本次核验 |
| 代码仓库 | 用户确认 `uts-general` 仓库事项完成 | 本次本机更改未进行远端同步 |

## Label Studio 项目清单（API 实时核对）

下表的“有 annotation 的任务”只代表数据库中存在记录，不自动代表经过最终人工质量审核。

| ID | 项目名称 | 任务数 | 有 annotation 的任务 |
|---|---|---:|---:|
| 1 | 原始项目（API 返回名称乱码） | 25 | 0 |
| 2 | Tax Invoice | 56 | 56 |
| 3 | Tax Invoice OCR Trial | 22 | 0 |
| 4 | Tax Invoice OCR Optimized Regions | 5 | 0 |
| 5 | Tax Invoice OCR - Simple Core | 10 | 0 |
| 6 | Tax Invoice OCR - Complex Reviewed | 4 | 0 |
| 7 | Tax Invoice Evidence Schema - Training 1 | 1 | 1 |
| 8 | Tax Invoice Evidence Schema - OCR Preview 1 | 1 | 0 |
| 9 | Tax Invoice - Key Fields Demo 20260908 | 3 | 0 |

项目 4 的历史工作流记录过图片版本不一致问题；项目 6 的名称含 Reviewed，也不能据此视为已人工提交。项目 2、7 的 annotation 来源和当前字段兼容性需要在正式训练前审核。

## 本次修复与验证

- 旧环境 pip check 报 NumPy 与 Label Studio/SDK/OpenCV 依赖冲突；当前 `.venv-ocr` 已恢复，`pip check` 通过。
- 新建 `.venv-ocr` 与 `.venv-labelstudio`，两个环境 pip check 均无冲突；旧环境保留。
- 服务已切换到新环境，监听 `127.0.0.1:8080`，沿用已有数据库。
- 演示脚本修正了不存在的 `.venv` 路径和旧模板引用，当前明确使用新环境/新字段；标准化入口也已补回。
- 移除工作人员文本误作卖方、Item Count 误作商品的规则输出；补充同行分离日期和 GST 值定位。
- 保留原文 ABN、日期、金额；字段缺失不自动猜测。商品值保留分组。
- 最终演示将第二张替换为清晰 Coles 小票后完整重跑；三张真实票据共 61 个字段区域，3 个 predictions；SHA-256、尺寸、EXIF、坐标、控件和标签检查通过。
- Label Studio 导入、项目/任务读取、JSON 导出返回成功；导出图片字节与 OCR 输入一致。
- 8 个回归测试通过，包含日期/到期日区分、原文 ABN、GST/总额区分、工作人员误识别、空输入、包装规格不误作续行/购买数量、禁止 prediction 冒充真值、人工修改值导出。
- 浏览器核对图片方向、区域框和可编辑文字。演示项目尚无人工 annotation，导出转换器因此正确输出 0 条人工真值。

第三方库仍有 ccache、Python 生命周期、Django 初始化提示；当前验证未发生崩溃或接口 500。不能将有限样本通过表述为所有文档都识别准确或今后绝不会报错。

## 演示步骤

1. 双击 `demo/START_DEMO.bat`，打开项目 9。
2. 先展示已有三张结果，说明 prediction 与人工 annotation 的区别。
3. 使用 `demo/run_demo.ps1 -Limit 3` 演示本机 OCR 执行；无须手动激活环境。
4. 讲解 `run_keyfields_ocr.py` 的 OCR、规则提取、区域分组、百分比坐标与输出。
5. 在界面修改错误文字、补漏框，为同一商品设置相同 item_group，检查缺失状态后提交。
6. 导出原生 JSON，再用 `export_reviewed_keyfields.py` 获取人工真值。

## 最需要用户补充的信息

1. **Yuhui 的方法材料**：老师指的是哪份代码、仓库、论文或算法。
2. **正式训练目标**：最终是字段抽取、文档分类，还是二者同时；指定基础模型和验收指标。
3. **其他文件类型新版规范**：Receipt、Bank Statement 等是否继续纳入，若纳入需当前 Key Fields。
4. **数据和真值范围**：哪些样本允许训练，项目 2/7 的标注是否已审核，计划的数据量与划分。
5. **标注细则**：缺失/模糊/不适用如何编码，多页和逐行应税范围如何组织，document_type 推断是否允许。

本机 Python、依赖路径、Label Studio 启动和现有导入格式已经能够自行核验，不再需要用户补这些信息。
