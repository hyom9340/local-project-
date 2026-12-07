# Tax Invoice OCR → Label Studio（本机演示版）

本机已配置两套独立 Python 3.10 环境：`.venv-ocr` 用于 OCR，旁边 `label-studio-local/.venv-labelstudio` 用于标注服务。启动脚本使用完整解释器路径，无需手动激活。原 `.venv` 和历史标注保留。

## 演示入口

双击 `demo/START_DEMO.bat`：启动本机 Label Studio 并打开已经导入的演示项目。

重新跑三张样本：

```powershell
& .\demo\run_demo.ps1 -Limit 3
```

默认使用 `demo/selected-input` 内的固定三张演示图片：Coles 多商品、Coles 单商品、Komart。第二张已从原效果较差的混合票据换为清晰样本。自选图片：

```powershell
& .\demo\run_demo.ps1 -InputDir 'D:\your-images' -Limit 3
```

图片依次经过标准化、PaddleOCR、字段规则提取、预览和导入格式校验。结果保存在 `demo/demo-output/run_<timestamp>/`。OCR 模型已缓存在本机；当前演示无需重新下载。

## 当前字段标准

唯一当前标准是用户本次提供的两张 Key Fields 截图；代码映射见 `docs/FIELD_SCHEMA.md`。旧的 evidence schema 脚本保留用于历史复现，不是当前演示入口。

- 当前运行器：`scripts/run_keyfields_ocr.py`
- 当前模板：`label-studio/keyfields_label_config.xml`
- 字段定义：`scripts/keyfields_schema.py`
- 格式校验：`scripts/validate_keyfields_import.py`
- 人工标注导出：`scripts/export_reviewed_keyfields.py`

OCR JSON 内嵌所用图片的同一份字节，不依赖旧图片 URL。校验涵盖 SHA-256、EXIF、尺寸、坐标、控制名称和标签。预览中的字段框有一部分是按 OCR 行内字符位置近似切分，人工审核仍必要。

## 人工审核与导出

在 Label Studio 检查字段标签、文字和框。商品描述、数量、成本使用相同的 `item_group` 编号。确认整张图片中不存在某字段后，才在 `confirmed_absent` 中勾选。OCR 没检出不等于字段不存在。

原生 JSON 导出后，将人工结果转换为结构化文件：

```powershell
& .\.venv-ocr\Scripts\python.exe .\scripts\export_reviewed_keyfields.py .\export.json .\work\reviewed.json
```

转换器读取 `annotations` 中的人工作业，不把 `predictions` 或导入时的 `meta.structured_output` 当作最终真值。缺少商品分组或同时有值又确认缺失时会报错，防止静默生成错误训练数据。

## 环境复现

```powershell
py -3.10 -m venv .venv-ocr
& .\.venv-ocr\Scripts\python.exe -m pip install -r requirements-ocr.lock.txt
py -3.10 -m venv ..\label-studio-local\.venv-labelstudio
& ..\label-studio-local\.venv-labelstudio\Scripts\python.exe -m pip install -r requirements-labelstudio.lock.txt
```

两个环境分别运行 `python -m pip check`。`requirements.txt` 只安装 OCR 所需顶层依赖，不再把 PaddleClas 与 Label Studio 混装。PaddleClas 不被当前流水线调用。

## 已知边界

当前是 PaddleOCR + 规则的预标注基线，尚不是项目自主训练完成的模型。部分商品会漏检或错字，复杂排版和买方字段仍需人工补标。三张样本的运行通过不代表全数据集准确率。启动日志可能包含第三方库的 Python 生命周期、Django 初始化和 ccache 提示；依赖冲突和运行异常需单独检查，不能用屏蔽日志代替修复。
