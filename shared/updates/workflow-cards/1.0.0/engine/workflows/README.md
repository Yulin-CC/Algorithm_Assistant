# 流水线操作卡

选择任务后读取对应卡片。卡内 assistant.py、vision-* 和旧名按各端原生入口适配，示例基于 Codex。路径默认相对助手仓根，业务输入和进度保存在工单。卡片是执行说明，实际能力还取决于工具、环境和数据。

## 1 选择入口

| 任务 | 边界 |
|---|---|
| [工单创建与恢复](customer_task/WORKFLOW.md) | 先查重，进度只写本票 |
| [工作地图与服务检查](workspace/WORKFLOW.md) | 仅指定范围 |
| [隔离环境](build_env/WORKFLOW.md) | 按目标依赖验证 |
| [跨机传输](remote_transfer/WORKFLOW.md) | 校验清单与摘要 |
| [版本管理和发布](git_repository/WORKFLOW.md) | 发布按授权单独执行 |
| [上游仓整理](project_merge/WORKFLOW.md) | 核实基线与引用 |
| [启动脚本](quickstart/WORKFLOW.md) | 仅实现已有能力 |
| [建立或修复三槽](setup_demo/WORKFLOW.md) | 建槽不启动训练 |
| [功能移植](source_adapt/WORKFLOW.md) | 核实上下游版本 |
| [独立试跑](leaf_run/WORKFLOW.md) | 先核对副作用 |
| [数据后端选择](data_engine/WORKFLOW.md) | 按输入和产物分流 |
| [数据整理与合并](dataset_merge/WORKFLOW.md) | 部分外部工具待核实 |
| [预标注](prelabel/WORKFLOW.md) | 隔离结果并复核 |
| [人工裁框改类](box_relabel/WORKFLOW.md) | 人工完成后才回写副本 |
| [伪标签类别审核](pseudo_label_verify/WORKFLOW.md) | 筛选已验证，视觉判别待试跑 |
| [质量分级与查漏](smart_image/WORKFLOW.md) | 区分类别和位置 |
| [弱标签复核](gt_rectify/WORKFLOW.md) | 人审后预演 |
| [多轮标注](pyramid_label/WORKFLOW.md) | 依赖票内脚本 |
| [训练与续训](train/WORKFLOW.md) | 区分初始化与恢复 |
| [验证与推理](evaluate/WORKFLOW.md) | 无真值不算精度 |
| [已有三槽运行](train_eval_infer/WORKFLOW.md) | 只执行指定阶段 |
| [公共组件同步](assistant_sync/WORKFLOW.md) | 只在明确要求时启用 |

---

## 2 复用与验证

按[编排规范](../../standards/assistant/workflow.md)维护扁平目录。换数据集时检查格式、服务、输出位置和异常样本。复用前核实真实入口和依赖。迁移只验证文档路由及明确记录的小样，未重新运行其余业务。

## 3 维护清单

- [多轮标注](pyramid_label/WORKFLOW.md) 依赖工单内选样、预标、转标脚本，未作为通用节点提供。
- [数据整理](dataset_merge/WORKFLOW.md) 的配准、切片和补掩码入口需按环境核实。Codex 未附 cd_register.py、cd_image_tiling.py、generate_sam_masks.py。
- [伪框审核](pseudo_label_verify/WORKFLOW.md) 已验证筛选，视觉服务判别和副本同步尚未验收。实际进度只记对应工单。
- [人工改类](box_relabel/WORKFLOW.md) 已用隔离合成样本验证两种格式。跨平台重用前须复核类别表、工具版本和人审停点。
