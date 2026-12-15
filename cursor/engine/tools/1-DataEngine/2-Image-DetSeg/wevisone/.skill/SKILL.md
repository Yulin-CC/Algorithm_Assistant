---
name: image-detseg-wevisone
description: >-
  WeVisOne-VL boxes; segment is those boxes plus Triton SAM polygons.
  detect writes jsons-det-pre rectangles; segment writes jsons-seg-pre
  from SAM. sample writes vis. Does not download weights. Use when
  agent-dataengine dispatched backend=wevisone, or the user says
  WeVisOne 检测, WeVisOne 分割.
disable-model-invocation: true
---

# 检测/分割 · WeVisOne（`2-Image-DetSeg/wevisone`）

  - **概述**: WeVisOne-VL 出框。`detect` 写矩形；`segment` 与 GroundingPI 相同：框再交 Triton SAM 写多边形。`sample` 写叠图给人看；`run` 按任务写盘。不写回正式 `jsons/` / `labels/`。不下模型。流程：`confirm → sample（看 vis）→ run`。本叶不质检。
  - **日期**: 2026-12-09

---

## 0 执行前检查

  - **触发**：WeVisOne 检测/分割、点名 WeVisOne 预标；由 `agent-dataengine` 指定 `backend=wevisone`。
  - **本包根目录 `PKG_ROOT`**：`.skill/` 的上一级。
  - **数据根目录 `data_root`**：必须由用户给出；须有 `images/`（或根下直接放图）。**禁止猜盘，不跑全量直到用户看过 sample。**
  - **落盘**（相对 `data_root`）：

    ```text
    <data_root>/
      images/
      draft/detseg-wevisone/cache/sample/
        vis/<类>/{stem}.jpg     # sample 叠图（给人看）
        jsons/{stem}.json       # sample LabelMe；imagePath 相对该 json
      jsons-det-pre/{stem}.json     # run + detect：rectangle 两点
      jsons-seg-pre/{stem}.json # run + segment：SAM 多边形
    ```

    不写正式 `jsons/`、`labels/`。sample 不写全量目录。`imagePath` 由脚本按 json 位置相对到原图。
  - **服务**：WeVisOne-VL 在 `server/config/vllm_server.json`（name=`WeVisOne-VL`，**不是** default Qwen）。联通检查由 **总调度** 先做：detect `--service WeVisOne-VL --skip-sam`；segment `--service WeVisOne-VL`（测 SAM TCP）。本叶不再探测、**不下任何权重**。
  - **共享客户端**：`engine/server/util/wevisone_vl_client.py`。`segment` 调 `sam_client`（Triton SAM `decode_box`）。8083 chat 不出像素掩膜。
  - **任务**：`detect`（detection 提示，解析框写 rectangle）或 `segment`（同一套 detection 提示出框，再 Triton SAM 转 polygon）。
  - **环境**：Read `.cursor/capabilities/infrastructure/build_env/CAPABILITY.md`。本叶：`NEED_TORCH=no`，临时 venv slug=`detseg-wevisone`，`PKGS=tqdm opencv-python shapely numpy pillow tritonclient[grpc]`。Windows 控制台 `PYTHONUTF8=1`。
  - **闸门**：`.cursor/capabilities/infrastructure/leaf_run/CAPABILITY.md`。
  - **不做**：不质检不定档、不用 HQ-SAM、不训练、不跑金字塔、不下载权重。不执行 `uv cache clean` / `pip uninstall`。不要把本叶拷进客户票。不改 `groundingpi` / `yolo26` / `sam3` 叶。

---

### 0.1 环境初始化（未通过不得跑）

  按 `.cursor/capabilities/infrastructure/build_env/CAPABILITY.md`：uv 建 `$WeviDetVenv`（**不装 torch**），再：

    ```bash
    uv pip install --python "$PY" tqdm opencv-python shapely numpy pillow 'tritonclient[grpc]'
    ```

  验收用 `$PY`：

    ```bash
    "$PY" -c "import cv2, shapely, tqdm, PIL, numpy, tritonclient; print('ok')"
    ```

  失败 → 停，交回组长装环境。本任务命令都用 `$PY`。交付后或失败退出前只删 `$WeviDetVenv`。

---

## 1 向用户确认（未确认不得 sample）

    ```markdown
    请确认后回复「按此开跑」（改括号即可）：

    1. 数据集目录：[绝对路径；含 images/]
    2. 任务：[detect | segment]
    3. 类别名：[name1, name2, ...]（给模型，可中文）
    4. 英文标签（写入 jsons，必须英文）：
       - name1：[LampPost]
       - name2：[Person]
    5. 每类 hint（Agent 已起草；请改括号，尽量不要留空）：
       - name1：[一句形态/尺度/易混物]
       - name2：[…]
    6. 写出：随 task（detect→jsons-det-pre | segment→jsons-seg-pre）
    7. 试跑样本数：[12]
    ```

  英文标签未起草或仍是中文、hint 括号仍空 → **不得 sample**。类名已是英文则第 4 项填相同字符串。未给 `data_root` → 停，不问盘。

---

## 2 执行

  工作目录：`PKG_ROOT`。解释器 = [§0.1] 的 `$PY`。空 `--base_url` / `--model` 读 `vllm_server.json` 的 **WeVisOne-VL** 条目，不是 default Qwen。

### 2.1 sample 叠图检阅

    ```bash
    "$PY" util/detect_segment.py sample --dataset "<data_root>" --task detect --classes "类A,类B" --en-label "类A=ClassA" --en-label "类B=ClassB" --hint "类A=……" --hint "类B=……" --n 12 --seed 0 --workers 2
    ```

  完成后把 **`draft/detseg-wevisone/cache/sample/vis/`** 给用户看。细彩框 + 框顶色条 = detect；segment 半透明彩膜。

  - **注意**：**此处必须停止**。用户说「直接全量」→ §2.2。vis 不像样 → 说明后停，不要硬 run。

### 2.2 全量写盘

    ```bash
    "$PY" util/detect_segment.py run --dataset "<data_root>" --task detect --classes "类A,类B" --workers 2 --timeout 600
    "$PY" util/detect_segment.py run --dataset "<data_root>" --task segment --classes "类A,类B" --workers 2 --timeout 600
    ```

  可带确认清单里的 `--en-label` / `--hint`。detect → `jsons-det-pre/`；segment → `jsons-seg-pre/`。已有非空 json 默认跳过；覆盖须 `--force`。出框后交回组长走智慧图像定档，本叶不质检。

---

## 3 工具索引

  | 分类 | 工具路径 | 用途 |
  | --- | --- | --- |
  | 入口 | `util/detect_segment.py` | `sample` / `run` / `image` |
  | 共享 | `server/util/wevisone_vl_client.py` | WeVisOne-VL 请求与框解析 |
  | 修边 | `server/util/sam_client.py` | segment：框 → Triton SAM 多边形 |
  | 服务 | `server/config/vllm_server.json` | name=`WeVisOne-VL` |
  | 探测 | `server/util/probe.py --service WeVisOne-VL` | 总调度用；detect 加 `--skip-sam` |

  - **注意**：8083 chat 只出框。segment 链路对齐 GroundingPI：定位 WeVisOne，修边 Triton SAM。
