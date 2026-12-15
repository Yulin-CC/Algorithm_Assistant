# 业务流水线

按交付物选择流程，跨工种协作沿用同一张卡。基础能力（工单、环境、Git、建槽等）见 `.dsh/capabilities/`，旧名查根 AGENTS.md。执行前一并读取同目录存在的 DETAILS.md，核实本端工具。业务输入和进度留在工单。

## 数据集工程

| 任务 | 边界 |
|---|---|
| [数据整理与合并](dataset-merge/WORKFLOW.md) | 部分外部工具待核实 |

## 标注与清洗

| 任务 | 边界 |
|---|---|
| [预标注](annotation-prelabel/WORKFLOW.md) | 隔离结果并复核 |
| [人工裁框改类](annotation-box_relabel/WORKFLOW.md) | 人工完成后才回写副本 |
| [伪标签类别审核](annotation-pseudo_label_verify/WORKFLOW.md) | 筛选已验证，视觉判别待试跑 |
| [弱标签复核](annotation-gt_rectify/WORKFLOW.md) | 人审后预演 |
| [多轮标注](annotation-pyramid_label/WORKFLOW.md) | 依赖票内脚本 |

## 模型实验

| 任务 | 边界 |
|---|---|
| [训练与续训](experiment-train/WORKFLOW.md) | 区分初始化与恢复 |
| [验证与推理](experiment-evaluate/WORKFLOW.md) | 无真值不算精度 |
| [已有三槽运行](experiment-train_eval_infer/WORKFLOW.md) | 只执行指定阶段 |

## 引擎手册

[DataEngine](../tools/1-DataEngine/GUIDE.md) · [SmartImage](../tools/0-General/0-SmartImage/GUIDE.md)

## 2 复用与验证

参照[编排规范](../../.dsh/standards/assistant/workflow.md)，按业务前缀平铺目录。换数据集时检查格式、服务、输出位置和异常样本。复用前核实真实入口和依赖。迁移只验证文档路由及明确记录的小样，未重新运行其余业务。

## 3 维护清单

- [多轮标注](annotation-pyramid_label/WORKFLOW.md) 依赖工单内选样、预标、转标脚本，未作为通用节点提供。
- [数据整理](dataset-merge/WORKFLOW.md) 的配准、切片和补掩码入口需按环境核实。DSH 已附 cd_register.py 和 cd_image_tiling.py，未附 generate_sam_masks.py。
- [伪框审核](annotation-pseudo_label_verify/WORKFLOW.md) 已验证筛选，视觉服务判别和副本同步尚未验收。实际进度只记对应工单。
- [人工改类](annotation-box_relabel/WORKFLOW.md) 上游已用合成样本验证，DSH 尚未复测两种格式。跨平台重用前须复核类别表、工具版本和人审停点。
