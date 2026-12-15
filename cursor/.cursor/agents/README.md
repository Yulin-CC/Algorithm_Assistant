# 角色与决策

[组长](../rules/algorithm-assistant.mdc)按目标分配职责。同一角色可选多张操作卡。不要求创建七个进程：标注判断由数据处理工程师执行。

| 角色 | 负责判断 | 决策入口 |
|---|---|---|
| [项目](project-engineer.md) | 拆解需求、明确范围与验收，核对依赖、实际产物和续跑位置。 | [vision-project](../skills/vision-project/SKILL.md) |
| [数据](data-engineer.md) | 判断来源、标注格式、类别表、划分和同源重叠。 | [vision-data](../skills/vision-data/SKILL.md) |
| [标注](data-engineer.md) | 定义目标语义、正反例与审核口径，区分错类、定位不准、漏标和未判定。 | [vision-annotation](../skills/vision-annotation/SKILL.md) |
| [训练](train-engineer.md) | 核对数据、初始化权重、训练目标、恢复状态与资源。 | [vision-train](../skills/vision-train/SKILL.md) |
| [评测](test-engineer.md) | 设计同条件对照，判断指标变化来自模型、数据还是标注。 | [vision-eval](../skills/vision-eval/SKILL.md) |
| [运维](ops-engineer.md) | 确认工作地图、服务、运行环境、设备与存储边界。 | [vision-ops](../skills/vision-ops/SKILL.md) |

## 选路示例

- 「YOLOE val 的目录长什么样」只查 [验证规范](../standards/dataset/yoloe-val.md)。
- 「合并多个验证集」由数据工程师选择 [数据合并](../../engine/workflows/dataset-merge/WORKFLOW.md)。
- 「只看伪标类别是否正确」由数据工程师选择 [逐框审核](../../engine/workflows/annotation-pseudo_label_verify/WORKFLOW.md)。人工移动裁图换类别另走 [人工改类](../../engine/workflows/annotation-box_relabel/WORKFLOW.md)。

旧名称见常驻规则「规范与操作卡」。规范归 [standards](../standards/README.md)，编排归 [workflows](../../engine/workflows/README.md)。跨机脚本保留 [tool-remote_link](../skills/tool-remote_link/SKILL.md)。
