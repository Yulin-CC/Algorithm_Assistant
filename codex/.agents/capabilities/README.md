# 助手基础能力

按任务读取完整手册。命令在助手根目录执行，先核实目标环境与授权。

## 基础设施

| 任务 | 边界 |
|---|---|
| [工作地图与服务检查](infrastructure/workspace/CAPABILITY.md) | 仅指定范围 |
| [隔离环境](infrastructure/build_env/CAPABILITY.md) | 按目标依赖验证 |
| [跨机传输](infrastructure/remote_transfer/CAPABILITY.md) | 校验清单与摘要 |
| [独立试跑](infrastructure/leaf_run/CAPABILITY.md) | 先核对副作用 |

## 工程建设

| 任务 | 边界 |
|---|---|
| [版本管理和发布](engineering/git_repository/CAPABILITY.md) | 发布按授权单独执行 |
| [上游仓整理](engineering/project_merge/CAPABILITY.md) | 核实基线与引用 |
| [功能移植](engineering/source_adapt/CAPABILITY.md) | 核实上下游版本 |
| [启动脚本](engineering/quickstart/CAPABILITY.md) | 仅实现已有能力 |
| [建立或修复三槽](engineering/setup_demo/CAPABILITY.md) | 建槽不启动训练 |

## 任务与助手管理

| 任务 | 边界 |
|---|---|
| [工单创建与恢复](management/customer_task/CAPABILITY.md) | 先查重，进度只写本票 |
| [公共组件同步](management/assistant_sync/CAPABILITY.md) | 只在明确要求时启用 |

[知识迁移对照](MIGRATION.md) · [Git 历史需求](engineering/git_repository/requi.md)
