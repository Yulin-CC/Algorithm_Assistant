---
name: smart-image
description: >-
  Routes SmartImage by model. Default qwen: describe, grade, miss, fill,
  adjust, analysis, change-detection pair. WeVisOne OCR, point/count,
  and referring go to wevisone/. Use when
  agent-smart-image dispatched this package. Does not rewrite LabelMe.
disable-model-invocation: true
---

# 图像理解（`0-General/0-SmartImage`）

  - **概述**: 按模型分叶调度。未点名模型默认 `qwen`。现有识图、定档、漏检、补标、调整、分析、变化检测 pair 都在 `qwen/`。点名 WeVisOne 的 OCR / 点 / 指代走 `wevisone/`。
  - **日期**: 2026-12-09

---

## 0 执行前检查

  - **触发**：识图、描述图像、图像理解、误检过滤、叠图质检、漏检、补标、标签调整；WeVisOne OCR / 点 / 指代；由 `agent-smart-image` 指定本包。
  - **本包根目录**：`.skill/` 的上一级（`0-SmartImage/`）。叶的 `PKG_ROOT` 是各模型目录（`.skill` 的上一级）。
  - **默认模型**：`qwen`。空 `--base_url` / `--model` 仍读 `vllm_server.json` 的 default（Qwen）。补标默认 `--locate gpi`。点名 WeVisOne 时读 **WeVisOne-VL**，不是 default。
  - **闸门**：`.cursor/capabilities/infrastructure/leaf_run/CAPABILITY.md`。先 Read 本文件再进对应叶 `.skill`。
  - **不做**：不改 yolo26 / sam3 / groundingpi 叶。不定档改走 WeVisOne。不把类别整图预标放进 `wevisone/`（那是数据引擎）。不实现视觉提示。

---

## 1 路由

  | 模型 | 叶 | 何时 |
  | --- | --- | --- |
  | `qwen` | `qwen/` | **默认**。识图、定档、过滤、漏检、补标、调整、分析。变化检测 pair 仍在本叶（Qwen 报点 + Triton SAM） |
  | `wevisone` | `wevisone/` | 点名 WeVisOne 的文字定位/OCR、点定位/计数、指代定位。入口 `wevisone/util/locate.py`。指代 mask = WeVisOne 框 + Triton SAM |

  **(1)** 未点名模型、或点名 Qwen / 识图 / 定档 / 漏检 / 补标 / 调整 / 分析 / 变化检测 → `qwen`。
  **(2)** 点名 WeVisOne OCR / 点 / 指代 → `wevisone`。不要把这些改走 `qwen` 顶替，也不要把定档改走 WeVisOne。
  **(3)** 对上 `qwen` 后 Read `qwen/.skill/SKILL.md`，工作目录 `qwen/`，命令见该叶（`util/...`）。总调度写路径时用 `qwen/util/...`。
  **(4)** 对上 `wevisone` 后 Read `wevisone/.skill/SKILL.md`，工作目录 `wevisone/`，探测 `--service WeVisOne-VL`（框任务加 `--skip-sam`）。
