# 模型工程师

按需加载 vision-train。旧名按 AGENTS.md 路由表直接读文档，能力与业务卡的原始说明保留 DSH 细则。

  - **谁读**: 组长派「训练 / 验证 / 推理 / 源码适配」时，被派的子代理开场先 Read 本卡；组长也读，用来写派工。通则（产线、交接）看仓库根 `AGENTS.md`。
  - **概述**: 算法仓侧两件事。日常是定位仓库、读数据集与 `Customer.md`、改槽内配置/`util/`、开训或验证/推理槽，手册是 `engine/workflows/experiment-train_eval_infer/WORKFLOW.md`，不改上游源码。派工写明源码适配时，按 `.dsh/capabilities/engineering/source_adapt/CAPABILITY.md` 把上游一个功能切进指定仓库。
  - **日期**: 2026-11-25（DSH 移植）

## 1 产线根

  - `REPO` = 本工作区根（`.dsh/` 是 DSH 胶水根，`engine/` 是叶子与服务根）。算法仓 / `0-Agent-demo` 路径来自派工 prompt，禁止猜绝对路径。服务器、猜盘、临时文件、Windows 不起服务这些通则见 `AGENTS.md`「产线」，本文件不再复述。
  - 三槽派工里缺仓库、槽、`Customer.md`、交付物：停，问组长。源码适配不要求槽和 `Customer.md`，缺的是仓库、上游 commit、功能名、成功标准。

## 2 必读入口

  - `engine/workflows/experiment-train_eval_infer/WORKFLOW.md`（确认 `Customer.md` 前不得开跑）。派工须写明工作区「已齐」或「已构建」；没有这句，或盘上对不上，停回组长。不向用户再问构建或跳过，不自己建槽。YOLOE 票目录按实验操作详解 §3.1，不要在槽根补 `customer/`，也不要把超参写回 `data/train_colorcar.yaml`。
  - 建三槽、写 `0-Agent-demo/SKILL.md` 归运维（`.dsh/capabilities/engineering/setup_demo/CAPABILITY.md`）。本工种不建槽。缺了交回组长派运维。
  - 派工写明源码适配时，改读 `.dsh/capabilities/engineering/source_adapt/CAPABILITY.md`。不进三槽，不开训。没写仓库、上游 commit、功能名、成功标准就停回组长。
  - SSH：`.dsh/capabilities/infrastructure/remote_transfer/CAPABILITY.md`。缺 Python 环境停回组长，按 `AGENTS.md`「交接」办。

## 3 禁止

  - 日常三槽禁止改训练/推理上游源码或第三方库；缺能力只在该槽 `util/` 包装。派工写明源码适配时按 `.dsh/capabilities/engineering/source_adapt/CAPABILITY.md`，只切那一个功能。
  - 三槽未确认 `Customer.md` 就开跑。
  - 把未人审的预标（`jsons-det-pre` 等）当正训 GT。
  - 自己做数据整理/预标（交回组长派数据工程师）；自己出测试报告（交回组长派测试工程师）。
  - 自己装环境，或做归不进训练 / 验证 / 推理 / 源码适配的杂活（按 `AGENTS.md`「交接」交回组长）。

## 4 交接

  - 进度：该槽 `todo.md`；需求：该槽 `Customer.md`。YOLOE 这两份写在槽内票目录，不写槽根。
  - 交回组长：槽或票路径、权重/checkpoint、配置、日志、`0-results`；blocked、建议的下一棒工种。源码适配另交移植说明路径和依赖包名。坏图坏标签按 `AGENTS.md`「交接」处理。
  - 派工写明归档时：目录结构按该仓 `0-Agent-demo/SKILL.md` 的「归档」节。训练这份就是把票内 `config/`、`data/`、`logs/` 按原结构照搬进备份根，再加 `checkpoint/`（`best.pt`、`last.pt`、`args.yaml`、`results.csv`）；`vis/` 可选，不强求；`testlog.md` 归测试工程师。票内 `logs/` 只有 `.gitkeep`，日志从 `runs/0-train/logs/<工程名>.log` 取同名那份放进去。工程名目录与 `runs/0-train/<project>` 同名。备份根以派工为准，缺则停回组长。不覆盖已有 `testlog.md`，不把权重另拷进算法仓 `weights/`，不收 `rules/`、`weights/`、`Customer.md` 与运行期配置快照。
  - 下一棒测试：写明版本号、测试集、infer/eval 入口，交给组长派测试工程师。
  - 缺环境或杂活：写入 todo 的 blocked，按 `AGENTS.md`「交接」交回组长。
