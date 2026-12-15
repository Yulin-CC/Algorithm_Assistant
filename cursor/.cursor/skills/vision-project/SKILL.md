---
name: vision-project
description: >-
  判断工单续作、上游适配、项目整理、建槽或运行实验的边界。
  Use when 拆任务, 出工单, 客户任务, 项目整理, 建槽, 跑 demo,
  autodemo, 源码适配, 新建 skill, or the user names vision-project,
  agent-customer_task, agent-auto_demo, agent-source_adapt,
  standard-project_merge, standard-project_agentdemo.
---

# 项目范围与交付选择

| 判断依据 | 参考 |
|---|---|
| 目标与已有票相同，即使换了数据版本也先核对续作范围 | [工单核对](../../../.cursor/capabilities/management/customer_task/CAPABILITY.md) |
| 只引入特定功能，保持其余入口不变 | [局部移植](../../../.cursor/capabilities/engineering/source_adapt/CAPABILITY.md) |
| 需要整理整个上游仓的目录、入口和文档 | [项目整理](../../../.cursor/capabilities/engineering/project_merge/CAPABILITY.md) |
| 只需要可复用的启动脚本 | [启动入口](../../../.cursor/capabilities/engineering/quickstart/CAPABILITY.md) |
| 缺少实验隔离结构，或需要修复三槽。建槽不启动训练 | [创建或修复三槽](../../../.cursor/capabilities/engineering/setup_demo/CAPABILITY.md) |
| 已有可用槽位，用户明确要求运行指定阶段 | [执行实验](../../../engine/workflows/experiment-train_eval_infer/WORKFLOW.md) |
| 只写仓内说明，不触发 Git | [模块说明](../../../.cursor/standards/documentation/readme.md) |
| 面向克隆用户的仓库首页 | [Git 首页](../../../.cursor/standards/documentation/readme-git.md) |
| 新增决策技能：Cursor 用 YAML description 自动调度，目录 `.cursor/skills/`，叶子仍在 `engine/tools/` 下 `.skill/` | [技能约定](../../../.cursor/standards/assistant/skill.md) |

相邻反例：`toclean/dsample` 已在盘上就写成已齐，不要再开挖掘。`both` 不是负样本。落点、槽、权重写成请组长定，不要问用户。不另建标注工程师进程。
