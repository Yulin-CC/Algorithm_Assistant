# 按目标仓依赖搭建隔离 Python 环境并验证 GPU 或 CPU


1. 先读目标仓锁文件与 engine/buildenv/README.md，核对系统、Python、驱动和设备。区分驱动支持版本、编译工具链与框架运行时。
2. 优先复用指定环境。新建时按仓库约定用 uv，同步锁文件或按依赖清单安装。已有 conda 项目沿用其配置，也可在独立 venv 中用 python -m pip。避免修改系统环境。
3. 检查解释器实际位置、依赖冲突和关键导入。GPU 任务在指定设备验证最小张量运算。记录环境位置、版本、复现命令和未验证能力。

## 执行细节与验收

记录 NEED_TORCH、PKGS、环境名和验收 import。先用目标环境的 Python 检查版本与设备。需要 torch 时按目标锁定版本与硬件安装匹配构建，再装业务包，复查依赖解析没有替换该构建。用同一个解释器执行 pip check 或对应的 uv pip check、导入与设备运算。交付绝对解释器路径、包版本、可用设备和失败日志。


目标环境未指定时先查 uv 和锁文件，已有 conda 环境按其依赖处理。独立 venv 下用对应解释器执行 pip。无需 torch 的工具只安装实际依赖。环境不可用时先报告具体失败，不能默认向系统 Python 安装。

---

## 操作详解

执行前核对当前仓的 AGENTS.md 和本地工具。旧名按入口表解析。示例中的路径、版本、设备和工单须替换，外部仓脚本先核实。当前授权、原件保护和本端规范优先。

> 本端适配：文中旧名按助手入口表查找。叶包未附 .skill/SKILL.md 时，先读本目录说明及实际脚本的参数、依赖与输出逻辑，再核对 --help。无法确认覆盖行为或服务目标时暂停该分支。

**版本与设备判定** 下表是历史示例，不能凭驱动上限或不确定时默认 cu124。先查锁文件、目标 Python 与可用构建。探测失败和确认无卡分开处理。GPU 路线失败即停，CPU 路线需明确同意。命令块使用 Bash，PowerShell 使用 `& $PY` 调用解释器。

# 🔧 Tool-BuildEnv（Python 环境）

  - **概述**: 给任意任务配 Python。默认 **uv 临时/项目 venv** → 看卡 → 装 torch（若需要）→ 再装调用方点名的包。conda / 裸 pip 仅备选。不下载权重、不绑死环境名。
  - **日期**: 2026-09-11

---

## 0 执行前检查

  - **触发**：装环境、uv、venv、CUDA、装 torch、配 Python；其它技能写「按 `tool-build-env`」。
  - **调用方须给出**（未给则问，禁止猜）：
    - `VENV`：venv 路径（临时如 `%TEMP%/<slug>-uv-<pid>` / `$TMPDIR/<slug>-uv-<pid>`，或项目 `.venv`）
    - `NEED_TORCH`：`yes` | `no`
    - `PKGS`：torch 之外的包（可空；可给 `requirements.txt`）
    - 可选：`PYTHON`（如 `3.12`）、是否交付后删 venv
  - **解释器 `$PY`**：Windows `$VENV/Scripts/python.exe`；Linux/macOS `$VENV/bin/python`。之后命令只用 `$PY`。
  - **Windows**：控制台 `PYTHONUTF8=1`。
  - **不做**：不 `uv cache clean`、不 `pip uninstall`、不用系统 Python 硬跑、不扫盘下权重、不擅自改装 CPU torch（有卡失败须停；无卡须用户同意）。

  优先级：**uv → conda → pip**。上一级可用就不要用下一级。

---

## 1 探测 CUDA

探测失败先检查驱动、容器设备映射和权限，禁止直接推断无卡。

    ```bash
    nvidia-smi -L
    nvidia-smi
    ```

  | 结果 | 含义 |
  | --- | --- |
  | 有 GPU 名 | 有卡 → [§2] GPU 路线 |
  | 确认无设备 | **无卡** → 若 `NEED_TORCH=yes`，先说明将装 CPU 版（更慢），**用户明确同意后再装**；未确认不得装 |

  `nvidia-smi` 里的 **CUDA Version** 只表示驱动上限，用来选 PyTorch wheel：

  | 驱动 CUDA Version | wheel index 后缀（仅作历史示例） |
  | --- | --- |
  | 12.8+ | `cu128` |
  | 12.4 / 12.6 | `cu124` |
  | 12.1 | `cu121` |
  | 11.8 | `cu118` |

  核实目标构建后再设置 CU，例如 `CU=cu124`。`https://download.pytorch.org/whl/$CU`

---

## 2 主路径：uv

  `uv` 不在 PATH → 告诉用户先装 uv（https://docs.astral.sh/uv/），**不要**立刻改 conda/pip，除非用户说用备选。

### 2.1 建 venv

    ```bash
    uv venv "$VENV"                    # 指定版本：uv venv --python 3.12 "$VENV"
    PY="$VENV/Scripts/python.exe"      # Linux/macOS: $VENV/bin/python
    ```

  已有 venv 且用户要沿用 → 跳过 create，仍用该 `$PY`。

### 2.2 装 torch（仅 `NEED_TORCH=yes`）

  **有卡**（先 GPU torch，再装其它包，避免 PyPI 把 torch 盖成 CPU）：

    ```bash
    uv pip install --python "$PY" torch torchvision --index-url "https://download.pytorch.org/whl/$CU"
    # 调用方要 torchaudio 再追加 torchaudio
    ```

  **无卡（须已确认）**：

    ```bash
    uv pip install --python "$PY" torch torchvision --index-url https://download.pytorch.org/whl/cpu
    ```

  调用方若说「无卡也先别装 torch、只装 $PKGS」→ 跳过本节。

### 2.3 其它包

    ```bash
    uv pip install --python "$PY" <pkg1> <pkg2>
    # 或
    uv pip install --python "$PY" -r requirements.txt
    ```

  - **注意**：有卡时 **torch 已用 CUDA index 装完后再装** `$PKGS`。不要一条命令把 `torch` 和业务包混在默认 PyPI 里装。

### 2.4 验收（必须用 `$PY`）

    ```bash
    "$PY" -c "import sys; print(sys.executable)"
    # NEED_TORCH=yes：
    "$PY" -c "import torch; print('torch', torch.__version__); print('cuda', torch.cuda.is_available()); print(torch.cuda.get_device_name(0) if torch.cuda.is_available() else '-')"
    # 再 import 调用方点名的包
    ```

  - 有卡但 `cuda` 为 `False` → **停**，核对 `$CU` 与驱动；不要擅自改 CPU 轮，除非用户再次确认。
  - 无卡且已同意 → 后续设备参数用 `cpu`。
  - `$PKGS` import 失败 → **停**，不要用系统 `python` 顶上。

  本任务命令都用 `$PY`。调用方要求交付后清理 → **只删 `$VENV`**。禁止 `uv cache clean`。

---

## 3 备选：conda（仅 uv 不可用，或用户点名已有 conda env）

  先向用户确认 env 名；**禁止**默认 `example` / 任何仓库里的旧名。

    ```bash
    conda create -n "<env>" python=3.12 -y    # 沿用已有则跳过
    conda run -n "<env>" python -c "import sys; print(sys.executable)"
    PY="$(conda run -n "<env>" python -c "import sys; print(sys.executable)")"
    ```

  torch（有卡，版本仅作示例）：

    ```bash
    conda install -n "<env>" pytorch torchvision pytorch-cuda=12.4 -c pytorch -c nvidia
    ```

  其它包优先：`conda run -n "<env>" python -m pip install <pkgs>`（仍属备选链里的 pip）。验收同 [§2.4]。

---

## 4 备选：pip（仅 uv、conda 都不可用，且用户同意）

  必须先有**专用** venv（`python -m venv "$VENV"`），禁止往系统/用户 site-packages 装 torch。

    ```bash
    "$PY" -m pip install torch torchvision --index-url "https://download.pytorch.org/whl/$CU"
    "$PY" -m pip install <pkgs>
    ```

  无卡须已确认后改用 `.../whl/cpu`。验收同 [§2.4]。

---

## 5 交给调用方

  回写（口头或调用方台账均可）：`$PY`、有卡与否、`$CU` 或 `cpu`、已装包。之后 CLI 的 `--device`：有卡且验收 `True` → `0`（或多卡由调用方指定）；否则 `cpu`。

## Windows 小样与交付

已有环境跳过创建。只在新路径执行前两行，命令失败立即停止。仅安装已核对的依赖，GPU 路线先按上文确定构建。最后一行仅在目标为 GPU 且已确认可见设备编号时运行。

```powershell
$env:PYTHONUTF8 = '1'
uv venv --python $PYTHON $VENV
$PY = Join-Path $VENV 'Scripts/python.exe'
& $PY -c "import sys; print(sys.executable)"
uv pip check --python $PY
& $PY -c "import torch; assert torch.cuda.is_available(); print(torch.ones(1, device='cuda').sum().item())"
```

交付时列出解释器绝对路径、依赖锁或安装命令、导入结果、设备与实际验证范围。保留失败环境以便诊断，清理仅限获准删除的本次临时 venv。
