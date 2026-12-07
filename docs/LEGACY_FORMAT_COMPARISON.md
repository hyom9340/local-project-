# 旧文件如何适配 Label Studio

已核对：`label-studio-local/ocr_trials/make_label_studio_import.py`、`prepare_exact_image_import.py`、仓库 `embed_labelstudio_images.py`、旧/新 OCR 运行器、项目 5 的真实配置和任务 109。

| 阶段 | 旧实现 | 当前实现 |
|---|---|---|
| 图片来源 | 早期把文件名映射到 `/data/upload/2/...`；后来复制同一图片到 local-files；再后来采用 base64 内嵌图片 | 沿用同一图片字节内嵌方式并保留 SHA-256 |
| 数据键 | 原始 OCR 为 `data.ocr`，导入转换为 `data.image`；早期曾同时输出两键 | 输出直接为 `data.image`，与 `$image` 模板一致 |
| 框坐标 | PaddleOCR 像素框转换为百分比 | 沿用转换，检查有限值与 0–100 边界 |
| 关联结构 | rectangle、labels、textarea 共用 region ID | 保留，商品补充 item_group |
| 字段集合 | 项目 5 是 6 个核心字段；项目 8 是旧 evidence schema | 项目 9 使用新截图映射的字段集合 |
| 真值 | predictions 是 OCR 预标注，annotations 是提交结果 | 转换器明确只读取 annotations，并防止遗漏分组 |

坐标转换：`x = 100*x1/图宽`、`y = 100*y1/图高`、`width = 100*(x2-x1)/图宽`、`height = 100*(y2-y1)/图高`。

每个字段输出三条共享 ID 的记录：

```json
[
  {"id":"same-region","from_name":"bbox","to_name":"image","type":"rectangle","value":{"x":10,"y":20,"width":15,"height":3,"rotation":0}},
  {"id":"same-region","from_name":"label","to_name":"image","type":"labels","value":{"labels":["document_number"],"x":10,"y":20,"width":15,"height":3,"rotation":0}},
  {"id":"same-region","from_name":"transcription","to_name":"image","type":"textarea","value":{"text":["INV-001"],"x":10,"y":20,"width":15,"height":3,"rotation":0}}
]
```

真实输出还携带 `original_width`、`original_height`、`image_rotation` 和 OCR 分数。

旧执行手册曾写 `--input-json / --output-json / --manifest`，但 `prepare_exact_image_import.py` 的真实参数是位置参数 `raw_json`、`--document-root`、`--subdir`、`--output`，manifest 自动由 output 派生。按旧文档复制命令会报参数错误；当前演示入口已直接使用新版运行器和验证器。
