# 角色、决策与基础能力

[基础能力索引](capabilities/README.md)收录环境、工程、工单与同步手册。[迁移对照](capabilities/MIGRATION.md)记录历史资料的去向。

[母智能体](roles/coordinator.md)按目标分配职责。同一角色可选多张操作卡，角色不绑定模型或进程。

| 角色 | 负责判断 | 决策入口 |
|---|---|---|
| [项目](roles/project.md) | 拆解需求、明确范围与验收，核对依赖、实际产物和续跑位置。 | [vision-project](skills/vision-project/SKILL.md) |
| [数据](roles/data.md) | 判断来源、标注格式、类别表、划分和同源重叠。 | [vision-data](skills/vision-data/SKILL.md) |
| [标注](roles/annotation.md) | 定义目标语义、正反例与审核口径，区分错类、定位不准、漏标和未判定。 | [vision-annotation](skills/vision-annotation/SKILL.md) |
| [训练](roles/train.md) | 核对数据、初始化权重、训练目标、恢复状态与资源。 | [vision-train](skills/vision-train/SKILL.md) |
| [评测](roles/eval.md) | 设计同条件对照，判断指标变化来自模型、数据还是标注。 | [vision-eval](skills/vision-eval/SKILL.md) |
| [运维](roles/ops.md) | 确认工作地图、服务、运行环境、设备与存储边界。 | [vision-ops](skills/vision-ops/SKILL.md) |

## 选路示例

- “YOLOE val 的目录长什么样”只查[验证规范](standards/dataset/yoloe-val.md)。
- “合并多个验证集”由数据角色选择[数据合并](../engine/workflows/organize-merge/WORKFLOW.md)。

完整触发条件及旧名见 [AGENTS.md](../AGENTS.md)。skills/ 仅保留六类方案判断。旧名称由总入口映射，不再单独注册。规范归 [standards](standards/README.md)，编排归 [workflows](../engine/workflows/README.md)。
