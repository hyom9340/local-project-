# Windows 本机配置记录（Group 74 · tello-multi-landing）

本文件记录本机（Windows 11 + 无 ROS/Gazebo）已完成的环境配置、常用命令，以及在 Windows 上**能跑**与**不能跑**的部分。

## 1. 结论：哪些部分可以在本机运行

| 部分 | 本机（Windows） | 说明 |
|---|---|---|
| fast 环境训练 / 评估（NumPy + Gymnasium） | ✅ 可用 | 纯 CPU，README 报告的数字全部来自这里 |
| 浏览器 GUI（`gui/web_server.py`） | ✅ 可用 | 仅用标准库 HTTP 服务 + numpy + Pillow |
| 预训练 checkpoint 回放 | ✅ 可用 | `runs/marl/` 内 8 个 checkpoint（MAPPO/IPPO × Tello w0/w3、M30 w0/w10） |
| 桌面 Qt GUI（`gui/app.py`） | ✅ 可用 | 已装 PyQt5 5.15.11；`gui/app.py --screenshot` 可在无显示器时出图 |
| Gazebo 相机渲染（`renderer=gazebo`） | ❌ 不可用 | 需 Ubuntu + Gazebo Harmonic + gz Python 绑定 |
| ROS 2 集成（`src/tello_sim_*`、`colcon build`） | ❌ 不可用 | 需 Ubuntu 上的 ROS 2 Jazzy |

在浏览器 GUI 里选择 **Gazebo** 渲染器会调用 `GazeboPlayer`，在没有 gz 绑定的机器上会报错；**Fast** 渲染是默认且完整可用的路径。Gazebo 部分请放到 WSL2 的 Ubuntu 里跑（见第 6 节）。

## 2. 已完成的配置

- 虚拟环境：`tello-multi-landing\.venv`（Python **3.12.7**，来自 `D:\anaconda3\python.exe`），`.venv` 约 810 MB
- 依赖（`pip freeze` 全量快照见 `windows\requirements-frozen.txt`）：torch 2.15.0+cpu、gymnasium 1.4.0、numpy 2.5.4、pillow 13.0.0、matplotlib 3.11.2、PyYAML 6.0.3、**PyQt5 5.15.11**（桌面 GUI 用，`requirements.txt` 里没有，属可选依赖）
- 路径已接好：`.venv\Lib\site-packages\tello_paths.pth` 里写死了 `src/tello_rl` 与 `vendor/mamujoco_v2` 两个绝对路径，所以**不再需要设 `PYTHONPATH`**，任何目录下直接 `import tello_rl` / `import algorithms.ippo` 都可用
- 启动脚本：`windows\run_web_gui.cmd`、`windows\run_desktop_gui.cmd`、`windows\open_shell.cmd`、`windows\verify_env.cmd`（双击即用）
- 桌面 GUI 预览图：`docs\gui_desktop_preview.png`（`gui/app.py --screenshot` 在无显示器下渲染）
- 已验证：`pip check` 无冲突；`compileall` 通过；`tools/check_ippo_alignment.py` 两个 profile 均 `state_isolation: passed` / `checkpoint: passed`；short train（2000 步）可保存 checkpoint；浏览器 GUI 的手动模式与 AI 模式均能起 episode；桌面 Qt GUI 能起 episode 并出图。

## 3. 环境变量（已不需要）

本机**不需要设 `PYTHONPATH`**：`.venv\Lib\site-packages\tello_paths.pth` 已经包含

```
<repo>\src\tello_rl
<repo>\vendor\mamujoco_v2
```

`.pth` 是解释器启动时自动导入的路径文件，因此只对**这个 venv** 生效，且写的是绝对路径——**仓库搬家后要删掉重配**（或改成设 `PYTHONPATH`）。

两个目录的分工仍然是：
- `src/tello_rl`：让 `import tello_rl` 可用（README 只写了这一段）。
- `vendor/mamujoco_v2`：`tools/check_ippo_alignment.py` 直接 `from algorithms.ippo import ...`，缺了会 `ModuleNotFoundError`。`tello_rl.train_marl` 会自己把 vendor 目录插进 `sys.path`，所以训练/评估只设 `src/tello_rl` 也能跑；工具脚本必须两段都设。

若要手动激活 venv（例如在 VS Code / PyCharm 里选解释器）：`.\.venv\Scripts\python.exe`；PowerShell 里可用 `.\.venv\Scripts\Activate.ps1`（执行策略拦截时改用 `windows\open_shell.cmd`）。

## 4. 常用命令

日常直接用 `windows\` 里的四个脚本（双击即可，路径都自带）：

| 脚本 | 作用 |
|---|---|
| `windows\run_web_gui.cmd` | 启动浏览器 GUI 并打开浏览器（默认 18080，可传端口：`run_web_gui.cmd 18081`） |
| `windows\run_desktop_gui.cmd` | 启动桌面 Qt GUI（可传 `gui/app.py` 的参数，如 `--screenshot out.png`） |
| `windows\open_shell.cmd` | 打开已激活 venv 的终端 |
| `windows\verify_env.cmd` | 一键自检：python 版本、`pip check`、`compileall`、IPP O/MAPPO 对齐、免 `PYTHONPATH` 导入 |

等价的手写命令：

```powershell
# 浏览器 GUI（本机已在 18080 端口运行）
.\.venv\Scripts\python.exe gui\web_server.py --port 18080
# 打开 http://127.0.0.1:18080

# 评估一个预训练 checkpoint（2 回合冒烟；正式报告用 --episodes 100）
.\.venv\Scripts\python.exe -m tello_rl.evaluate_marl `
  runs\marl\ippo\tello_w0_ippo_aligned\seed_1\20261025T065528_339108Z\latest.pt `
  --episodes 2 --winds 0

# 训练（按 README 的 reference config；CPU 上耗时很长）
.\.venv\Scripts\python.exe -m tello_rl.train_marl --algo ippo --device cpu --seed 1 `
  --reference-config configs\comparison\tello_calm.yaml `
  --profile tello --wind 0 --reward team --v-max 1 --v-max-z 1 `
  --episode-limit 400 --num-envs 16 --total-steps 1500000 `
  --set output.experiment=tello_w0_ippo

# 验证
.\.venv\Scripts\python.exe -m compileall -q src gui vendor tools
.\.venv\Scripts\python.exe tools\check_ippo_alignment.py
```

注意：`evaluate_marl` 会把结果写到 checkpoint 同目录的 `eval_<stem>.json`，会覆盖仓库里已有的评测文件。只想看数字时先把 `.pt` 复制到临时目录再评估。

## 5. 本机特有的坑：pip 建临时目录失败

这台机器上 DSH 沙箱会用 `os.mkdir` 的 mode 生成 ACL：`mode=0o700` 的目录连当前用户都打不开，而 `tempfile.mkdtemp()` 固定用 `0o700`，于是 `python -m venv`、`pip install` 都会报
`PermissionError: [Errno 13] Permission denied: ...\pip-unpack-...`。

解决方式：在 `.venv\Lib\site-packages\sitecustomize.py` 里把 `os.mkdir` / `os.makedirs` 强制成 `0o777`（只在该 venv 内生效）。重建 venv 时需要重新放回这个文件；换到普通机器/普通权限时可以直接删除。

同理，本机 pip 的临时目录与缓存被指向仓库内的 `.tmp\`（已加入 `.gitignore`），命令示例：

```powershell
$env:TEMP = "$PWD\.tmp"; $env:TMP = "$PWD\.tmp"
$env:PIP_CACHE_DIR = "$PWD\.tmp\pipcache"
```

## 6. Gazebo / ROS 部分

`gui/README.md` 和主 README 都写明 Gazebo Harmonic + Python transport/message 绑定、ROS 2 Jazzy 才是完整路径。在 Windows 上这部分只能在 WSL2 的 Ubuntu 里做：

```bash
colcon build --symlink-install
source install/setup.bash
bash src/tello_sim_description/scripts/run_sim.sh
```

浏览器 GUI 的 `renderer=gazebo` 也需要在这个 Ubuntu 环境里启动 `web_server.py`（并配好 `DISPLAY`/WSLg 或使用无头渲染）。Windows 端只用来跑 fast 环境与看浏览器界面。

## 7. 已验证的基线数值（本机 CPU）

- `evaluate_marl`，Tello w0 IPPO checkpoint，2 回合、0 m/s 风：编队成功率 100%（8/8 架次），着陆误差 0.040 m —— 与 README 表中 100% / 0.0376 m 一致。
- 训练冒烟：2000 步、2 env、episode 20 步，训练/评估/保存均正常。
- 8 个预训练 checkpoint 各 10 回合（共 320 架次），结果 JSON 在 `.tmp\evals\`；编队成功率与 README 的 100 回合表在抽样误差内一致，着陆误差逐项吻合。

## 8. 桌面 GUI 无显示器出图

`gui/app.py --screenshot out.png` 在没有 `DISPLAY` 时自动切到 Qt 的 `offscreen` 平台。本机还需要指一下字体目录，否则文字全是空白方块：

```powershell
$env:QT_QPA_PLATFORM = 'offscreen'
$env:QT_QPA_FONTDIR  = 'C:\Windows\Fonts'
.\.venv\Scripts\python.exe gui\app.py --screenshot docs\gui_desktop_preview.png --smoke-run
```

`--smoke-run` 会先自动起一个 episode，3.5 秒后截屏。仓库里的 `docs\gui_desktop_preview.png` 就是这样生成的。
