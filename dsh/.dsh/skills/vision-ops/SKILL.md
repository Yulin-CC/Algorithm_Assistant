---
name: vision-ops
description: 判断工作地图、环境依赖、服务就绪程度和跨机传输需求。
---

# 环境与服务选择

| 判断依据 | 参考 |
|---|---|
| 已知绝对路径直接使用。只有缺少定位信息或需要登记时才查对应主机地图 | [环境定位](../../../.dsh/capabilities/infrastructure/workspace/CAPABILITY.md) |
| 端口可达、模型已加载和样例推理通过分开报告。仅核验状态时不部署服务 | [服务核验](../../../.dsh/capabilities/infrastructure/workspace/CAPABILITY.md) |
| 解释器与依赖满足要求则复用。依赖冲突时按目标锁文件隔离，纯文件操作无需 GPU | [环境搭建](../../../.dsh/capabilities/infrastructure/build_env/CAPABILITY.md) |
| 数据与目标算力不在同机时先核实是否有可复用副本，确需传输再检查空间、授权与校验方式 | [跨机传输](../../../.dsh/capabilities/infrastructure/remote_transfer/CAPABILITY.md) |
