# PyCharm 运行说明

用 File → Open 打开 keyfields-update 文件夹本身。

已保存三个运行配置，均通过 SDK_HOME 明确指定项目内的 .venv-ocr/Scripts/python.exe，工作目录是项目根目录：

1. 01 Regression tests：运行 8 项规则回归。
2. 02 OCR single invoice：使用已归正的单张 Coles 样本，输出到 demo/pycharm-output。
3. 03 Validate OCR output：在第二项完成后验证图片、坐标和字段合约。

在右上角运行配置下拉框选择后点击 Run。OCR 配置使用标准化图片作为输入；自选原始图片须先运行 scripts/normalize_invoice_batch.py。

若需要编辑器补全、Python Console 和临时运行也使用此环境，在 Settings → Project → Python Interpreter 中选择 Add Interpreter → Add Local Interpreter → Existing，指定：

C:\Users\James\OneDrive\附件\Image\keyfields-update\.venv-ocr\Scripts\python.exe

保存的运行配置已经指定解释器；上述操作用于注册项目默认解释器。没有修改其他项目的全局 SDK。
