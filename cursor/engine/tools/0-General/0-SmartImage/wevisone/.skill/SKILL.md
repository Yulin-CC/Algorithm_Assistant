---
name: smart-image-wevisone
description: >-
  WeVisOne-VL leaf of SmartImage. OCR (ocr, ocr_grounding), point/count
  (point, count_box, count_point), and referring boxes. Referring masks
  are WeVisOne boxes plus Triton SAM. Writes draft/smartimage-wevisone/<task>/
  only. Never visual_prompt, never class-wide prelabel, never grading.
  Use when agent-smart-image dispatched model=wevisone, or the user says
  WeVisOne OCR, 点定位, 计数, 指代.
disable-model-invocation: true
---

# 图像理解 · WeVisOne（`0-General/0-SmartImage/wevisone`）

  - **概述**: WeVisOne-VL 三能力：文字定位/OCR、点定位/计数、指代定位。指代 `--shape mask` 与 GroundingPI 定位一样：先出框，再 Triton SAM。产物只写 `draft/`。视觉提示不做。不定档。类别整图预标不在本叶（数据引擎）。
  - **日期**: 2026-12-09

---

## 0 执行前检查

  - **触发**：点名 WeVisOne 的 OCR / 点 / 计数 / 指代；由 `agent-smart-image` 指定 `wevisone/`。
  - **本包根目录 `PKG_ROOT`**：`.skill/` 的上一级，即 `wevisone/`。
  - **数据**：单张绝对路径，或数据集目录（`images/` 或根下直接放图）。**禁止猜盘，不跑全量直到用户给路径。**
  - **落盘**（相对 `data_root`）：

    ```text
    <data_root>/
      images/
      draft/smartimage-wevisone/<task>/
        cache/skips.jsonl
        vis/{stem}.jpg             # 可选 --vis
        result/jsons/{stem}.json
    ```

    `<task>` = `ocr` | `ocr_grounding` | `point` | `count_box` | `count_point` | `referring`。不写正式 `labels/`、`jsons/`、`jsons-det-pre`、`jsons-seg-pre`。
  - **服务**：WeVisOne-VL 在 `server/config/vllm_server.json`（name=`WeVisOne-VL`，**不是** default Qwen）。联通检查由 **总调度** 先做：OCR/点/指代框 `--service WeVisOne-VL --skip-sam`；指代 `--shape mask` 另测 SAM TCP（去掉 `--skip-sam`）。本叶不再探测、**不下任何权重**。
  - **共享客户端**：`engine/server/util/wevisone_vl_client.py`（`skip_special_tokens=false`）。`--shape mask` 调 `sam_client`。
  - **环境**：Read `.cursor/capabilities/infrastructure/build_env/CAPABILITY.md`。本叶：`NEED_TORCH=no`，venv slug=`smartimage-wevisone`，`PKGS=tqdm pillow opencv-python shapely numpy tritonclient[grpc]`。Windows 控制台 `PYTHONUTF8=1`。
  - **闸门**：`.cursor/capabilities/infrastructure/leaf_run/CAPABILITY.md`。
  - **不做**：不实现 `visual_prompt`；不定档、不改原标注；不把类别整图检测/分割预标放进本叶（那是 `2-Image-DetSeg/wevisone`）；不改 `qwen/` 叶。

---

### 0.1 环境初始化（未通过不得跑）

  按 `.cursor/capabilities/infrastructure/build_env/CAPABILITY.md`：uv 建 `$WeviVisVenv`（**不装 torch**），再：

    ```bash
    uv pip install --python "$PY" tqdm pillow opencv-python shapely numpy 'tritonclient[grpc]'
    ```

  验收：`"$PY" -c "import tqdm, PIL, cv2, shapely, numpy, tritonclient; print('ok')"`。失败 → 停，交回组长装环境。命令都用 `$PY`。

---

## 1 向用户确认（未给路径不得开跑）

    ```markdown
    请确认后回复「按此开跑」：

    1. 图像：[单张绝对路径 | 数据集目录]
    2. 能力：[ocr | ocr_grounding | point | count_box | count_point | referring]
    3. 查询：[ocr 可空；ocr_grounding 给文字；其余给目标描述]
    4. 指代形状：[box | mask]（仅 referring；mask=WeVisOne 框 + Triton SAM）
    5. 规模：[先 --limit 1 | 直接全量]
    ```

  路径未给 → 只问第 1 项。不猜 `data_root`。

---

## 2 执行

  工作目录：`PKG_ROOT`（`wevisone/`）。解释器 = `$PY`。空 `--base_url` / `--model` 读 **WeVisOne-VL**，不是 default Qwen。

### 2.1 文字定位/OCR

    ```bash
    "$PY" util/locate.py ocr --dataset "<data_root>" --limit 1 --vis
    "$PY" util/locate.py ocr_grounding --dataset "<data_root>" --text "OVERSIZE LOAD" --limit 1
    ```

  官方提示：`detect all the word in the box format` / `Locate the following text in the image:`。

### 2.2 点定位/计数

    ```bash
    "$PY" util/locate.py point --dataset "<data_root>" --target "airplane" --limit 1
    "$PY" util/locate.py count_box --dataset "<data_root>" --target "airplanes" --limit 1
    "$PY" util/locate.py count_point --dataset "<data_root>" --target "people" --limit 1
    ```

### 2.3 指代定位/分割

    ```bash
    "$PY" util/locate.py referring --dataset "<data_root>" --target "the red car" --shape box --limit 1
    "$PY" util/locate.py referring --dataset "<data_root>" --target "the red car" --shape mask --limit 1
    ```

  `--shape mask`：WeVisOne 出框，Triton SAM `decode_box` 出多边形。OCR / 点 / 计数不调 SAM。

---

## 3 工具索引

  | 分类 | 工具路径 | 用途 |
  | --- | --- | --- |
  | 入口 | `util/locate.py` | `ocr` / `ocr_grounding` / `point` / `count_box` / `count_point` / `referring` |
  | 共享 | `server/util/wevisone_vl_client.py` | WeVisOne-VL 请求与框/点解析 |
  | 修边 | `server/util/sam_client.py` | 仅 referring `--shape mask` |
  | 服务 | `server/config/vllm_server.json` | name=`WeVisOne-VL` |
  | 探测 | `server/util/probe.py --service WeVisOne-VL` | 总调度用；框任务加 `--skip-sam` |

  - **注意**：`--help` 可见三块能力。补标漏检链在 `qwen/util/opt_fill.py --locate wevisone`。
