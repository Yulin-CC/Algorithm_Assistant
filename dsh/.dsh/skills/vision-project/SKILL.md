---
name: vision-project
description: 判断工单续作、上游适配、项目整理、建槽或运行实验的边界。
---

# 项目范围与交付选择

| 判断依据 | 参考 |
|---|---|
| 目标与已有票相同，即使换了数据版本也先核对续作范围 | [工单核对](../../../.dsh/capabilities/management/customer_task/CAPABILITY.md) |
| 只引入特定功能，保持其余入口不变 | [局部移植](../../../.dsh/capabilities/engineering/source_adapt/CAPABILITY.md) |
| 需要整理整个上游仓的目录、入口和文档 | [项目整理](../../../.dsh/capabilities/engineering/project_merge/CAPABILITY.md) |
| 只需要可复用的启动脚本 | [启动入口](../../../.dsh/capabilities/engineering/quickstart/CAPABILITY.md) |
| 缺少实验隔离结构，或需要修复三槽。建槽不启动训练 | [创建或修复三槽](../../../.dsh/capabilities/engineering/setup_demo/CAPABILITY.md) |
| 已有可用槽位，用户明确要求运行指定阶段 | [执行实验](../../../engine/workflows/experiment-train_eval_infer/WORKFLOW.md) |
