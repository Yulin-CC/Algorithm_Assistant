# 独立试跑 engine/tools 工具、验证批处理和断点续跑


1. 读工具所在目录说明和参数解析，核实解释器、输入层级、默认服务、缓存及覆盖行为。用明确路径执行帮助检查，缺依赖时参考 tool-build-env。
2. 在 .tmp/ 独立副本试正常、空结果和异常样例。检测分割按图保存预测、可视化和错误索引，核对坐标、类别和掩码尺寸。
3. 放量前估算空间。续跑核对输入清单、参数和模型版本，只跳过验证完整的输出。核销成功、空结果、失败、跳过项，回写原件需明确授权。






服务型工具核实模型名与服务入口，先探测再跑小样。断点恢复核验缓存与模型、数据、参数一致性，禁止默认用 --force 覆盖。检测和分割产物见[工具约定](../../../../.dsh/standards/assistant/tool.md)。

---

## 操作详解

执行前核对当前仓的 AGENTS.md 和本地工具。旧名按入口表解析。示例中的路径、版本、设备和工单须替换，外部仓脚本先核实。当前授权、原件保护和本端规范优先。

> 本端适配：文中旧名按助手入口表查找。叶包未附 .skill/SKILL.md 时，先读本目录说明及实际脚本的参数、依赖与输出逻辑，再核对 --help。无法确认覆盖行为或服务目标时暂停该分支。

# 📜 叶执行闸门（共用）

  - **概述**: `engine/tools/` 叶子的默认纪律。调度和叶 skill **先 Read 本文**；叶文件只写本叶落盘、确认项、命令、环境包名。
  - **日期**: 2026-09-11

---

## 1 默认（不要在叶里再抄一遍）

  - **`PKG_ROOT`**：该叶 `.skill/` 的上一级。命令的工作目录就是它。
  - **`REPO`（叶口径）**：叶 skill 里写 `REPO/...` 指 **`engine/`**，与脚本里的 `_REPO` 是同一个东西（脚本从 `PKG_ROOT` 上溯四层得到），**不是**工作区根。所以共享客户端写 `REPO/server/util/`，权重写 `REPO/tools/1-DataEngine/_weights/`。文档和派工里说 `REPO` 时指工作区根，两边别混。
  - **路径**：`data_root` / 单张图必须用户给（或客户票 `require/`），**禁止猜盘**。
  - **环境**：Read `.dsh/capabilities/infrastructure/build_env/CAPABILITY.md`。Windows `PYTHONUTF8=1`。命令只用 `$PY`。不执行 `uv cache clean` / `pip uninstall`。临时 venv 交付后或失败退出前删除。
  - **Qwen 分类 / 图像理解 / 误检过滤**（classify / describe / overlay）：vLLM 联通由**调度**用 `engine/server/util/probe.py`（加 `--skip-sam`）。空 `--base_url` / `--model` 读 default。预标过滤写 `draft/<slug>/`（`model/` 给模型，`vis/` 给人，`result/` 是 json）。`wrong` 和 `adjust` 的裁图另抄到 `draft/to_check/<类别>/`，不改原标注。变化检测 `--masks` 另抄 `fit`。结果分析：变化检测写 `repro/<版本>/analysis/`，目标框写 `draft/analysis/`。定档 `adjust` 由 `opt_adjust.py` 按补标链重出，只写 `draft/adjust/`。**预标链的质检和落盘全在 `agent-smart-image`**：`label_grade.py` 定档 → `label_filter.py` 去掉 `wrong` 写 `jsons-det-pre` / `jsons-seg-pre`。`agent-data-engine` 出框即止。
  - **GroundingPI 检测叶**（detseg-groundingpi）：调度用 `probe.py --service GroundingPI`（detect 加 `--skip-sam`；segment 测 SAM）。空 `--base_url` / `--model` 读 name=`GroundingPI`，**不是** default Qwen。客户端 `groundingpi_client.py`（`skip_special_tokens=false`）。不下权重。
  - **WeVisOne 检测叶**（detseg-wevisone）：调度用 `probe.py --service WeVisOne-VL`（detect 加 `--skip-sam`；segment 测 SAM）。空 `--base_url` / `--model` 读 name=`WeVisOne-VL`，**不是** default Qwen。客户端 `wevisone_vl_client.py`。segment 调 `sam_client`（框 → Triton SAM）。不下权重。
  - **WeVisOne 智慧图像叶**（smartimage-wevisone）：调度用 `probe.py --service WeVisOne-VL`（OCR/点/指代框加 `--skip-sam`；指代 mask 测 SAM）。空 `--base_url` / `--model` 读 name=`WeVisOne-VL`，**不是** default Qwen。产物 `draft/smartimage-wevisone/<task>/`。不定档。不下权重。
  - **写回**：预标 / 分类 / 识图只写叶声明的 `draft/`、`jsons-det-pre`、`jsons-seg-pre` 等，**不写**正式 `jsons/`、`labels/`。整理叶（organize）按规范可以写 `labels/`、`train.txt` 等。
  - **先小后全**：预标 / 分类未看 sample（或 vis）不得 `run`。organize 不走 sample。已有非空结果默认跳过；覆盖须用户说 force / `--force`。失败占位续跑不加 `--force`。
  - **台账**：有客户票 → 该票 `todo.md`；无票的数据引擎任务 → `<data_root>/draft/todo-dataengine.md`。数据集 `draft/` 不另写第二份 todo。
  - **禁止**：未经同意动 `Y:\sample-library\`。不落地过时的 `4-Agent-label/`。

  叶 skill 用一行引用即可：`闸门：.dsh/capabilities/infrastructure/leaf_run/CAPABILITY.md`。只写**例外**（例如 organize 允许写 labels）。

---

## 2 环境怎么填（叶只保留这一小段）

  叶 skill 只给出：`NEED_TORCH`、`PKGS`、venv slug、验收 import。安装步骤不要复制 `tool-build-env` 全文。

---

## 3 DetSeg 落盘（四后端同形）

  相对 `data_root`。`<slug>` = `yolo26` | `sam3` | `groundingpi` | `wevisone`。

    ```text
    images/
    draft/detseg-<slug>/cache/sample/
      vis/…/{stem}.jpg
      jsons/{stem}.json
    jsons-det-pre/{stem}.json        # run + detect：rectangle
    jsons-seg-pre/{stem}.json    # run + segment：polygon
    ```

  sample 不写全量目录。`imagePath` 由脚本按 json 位置相对到原图。detect → `jsons-det-pre/`；segment → `jsons-seg-pre/`。
