---
name: vision-ops
description: >-
  判断工作地图、环境依赖、服务就绪程度和跨机传输需求。
  Use when 初始化, 工作地图, 装环境, 操作服务器, 上传数据,
  vLLM, 192.0.2.10, 卡点, 起服务, 整理项目, 跨助手,
  git 仓库, 提交到远程, or the user names vision-ops,
  tool-build_env, tool-remote_link, agent-sync, standard-git_repo,
  standard-leaf_run.
---

# 环境与服务选择

| 判断依据 | 参考 |
|---|---|
| 已知绝对路径直接使用。只有缺少定位信息或需要登记时才查对应主机地图 | [环境定位](../../../.cursor/capabilities/infrastructure/workspace/CAPABILITY.md) |
| 端口可达、模型已加载和样例推理通过分开报告。仅核验状态时不部署服务 | [服务核验](../../../.cursor/capabilities/infrastructure/workspace/CAPABILITY.md) |
| 解释器与依赖满足要求则复用。依赖冲突时按目标锁文件隔离，纯文件操作无需 GPU | [环境搭建](../../../.cursor/capabilities/infrastructure/build_env/CAPABILITY.md) |
| 数据与目标算力不在同机时先核实是否有可复用副本，确需传输再检查空间、授权与校验方式 | [跨机传输](../../../.cursor/capabilities/infrastructure/remote_transfer/CAPABILITY.md) |
| 独立试跑叶子，先核对覆盖和断点 | [叶子闸门](../../../.cursor/capabilities/infrastructure/leaf_run/CAPABILITY.md) |
| 基线、双仓、脱敏与推送须单独授权 | [版本管理](../../../.cursor/capabilities/engineering/git_repository/CAPABILITY.md) · [Git 规范](../../../.cursor/standards/project/git.md) |
| 用户明确要求检查、发布、适配或回退公共功能 | [公共更新](../../../.cursor/capabilities/management/assistant_sync/CAPABILITY.md) |

相邻反例：Windows 本机不起 vLLM、SAM、训练服务。远程命令走 `.cursor/skills/tool-remote_link/util/rssh.ps1`，不要裸 ssh。`link.md` 确认列为空时，技能表 Server IDs 不算已经点头。门铃 `READY` 不是服务就绪。8081 接着 generate 须端口、`/v1/models`、业务 PID 和日志就绪字齐全。GitLab 推 `example-dev`，GitHub 只推 `main`；禁止在对话收 Token；日常提交按文件名加入。
