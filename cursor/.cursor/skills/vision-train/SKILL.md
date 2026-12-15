---
name: vision-train
description: >-
  区分新训练、微调、精确续训和复现实验，判断启动条件。
  Use when 训练, 开训, 续训, 复现, 跑 demo, autodemo,
  or the user names vision-train, agent-auto_demo.
---

# 训练起点与恢复判断

| 判断依据 | 参考 |
|---|---|
| 新增类别或改了检测头，先判断哪些权重可复用。使用权重初始化的新实验单独记版本 | [新训练或微调](../../../engine/workflows/experiment-train/WORKFLOW.md) |
| 希望接续原进度时核对优化器状态、轮次和配置。只有模型权重时不能保证精确续训 | [恢复实验](../../../engine/workflows/experiment-train/WORKFLOW.md) |
| 复现优先固定旧数据划分、初始权重和随机种子。缺项注明偏差，不能声称严格复现 | [实验约定](../../../.cursor/standards/project/experiments.md) |
| 需要将产出权重交给评测和推理时，明确指定批次和文件。仅要求配置时不启动 | [跨阶段衔接](../../../engine/workflows/experiment-train_eval_infer/WORKFLOW.md) |

相邻反例：派工没有「已齐」或「已构建」、或盘上对不上，停回组长，不自己建槽。未确认 `Customer.md` 不开跑。YOLOE 一轮写在槽内票目录，不在槽根补 `customer/`。Windows 本机不开训。日常三槽不改上游源码；切功能走源码适配。未人审预标不当正训 GT。
