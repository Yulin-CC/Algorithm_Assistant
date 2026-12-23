# 助手基础能力

按任务读取完整手册。命令在助手根目录执行，先核实目标环境与授权。

## 基础设施

| 任务 | 边界 |
|---|---|
| [本机视觉交互](infrastructure/platform_view/CAPABILITY.md) | 人工复核和框修订 |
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

| [图书馆接入](management/library/CAPABILITY.md) | 按授权查原文、查重、复盘和准备待审稿 |

| 任务 | 边界 |
|---|---|
| [个人中心接入](management/personal/CAPABILITY.md) | 本端启用后按需读取，明确授权才维护 |
| [工单创建与恢复](management/customer_task/CAPABILITY.md) | 先查重，进度只写本票 |
| [Codex 原生调度](management/agent_dispatch/CAPABILITY.md) | 新任务分工、独立复核与恢复 |
| [工程交接](management/agent_dispatch/handoff.md) | 核对依赖、资源和产物摘要 |
| [视觉分片](management/agent_dispatch/shards.md) | 双审、补缺和争议框交接 |
| [科研评审](management/agent_dispatch/research.md) | 方案质疑、单变量消融与同条件比较 |
| [Cursor 团队调度](management/cursor_dispatch/CAPABILITY.md) | 独立副本派工和原会话返工 |
| [公共组件同步](management/assistant_sync/CAPABILITY.md) | 只在明确要求时启用 |

[知识迁移对照](MIGRATION.md) · [Git 历史需求](engineering/git_repository/requi.md)
