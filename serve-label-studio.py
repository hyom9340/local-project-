"""Run the local service with a fixed project database and loopback binding."""
import sys
# 将参数交给 Label Studio 官方入口，绑定本机回环地址的 8080 端口。
# 数据目录由父启动脚本设置的环境变量决定；本文件不生成 OCR 结果。
from label_studio.server import main
sys.argv = ['label-studio', 'start', '--no-browser', '--internal-host', '127.0.0.1', '--port', '8080']
main()
