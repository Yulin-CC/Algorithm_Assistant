# 数据工程工作流

任务按交付物选路。可以直接审核一个已经整理好的数据集。工具说明见 [DataEngine](../tools/1-DataEngine/GUIDE.md) 和 [SmartImage](../tools/0-General/0-SmartImage/GUIDE.md)。

| 目标 | 入口 | 验收 |
|---|---|---|
| 整理多源数据 | [organize-merge](organize-merge/WORKFLOW.md) | 冻结验证集，交付映射、清单与格式检查结果 |
| 生产新标注 | [标注决策](../../.agents/skills/vision-annotation/SKILL.md) | 按输入选择引擎，独立输出候选，尚未固化专用流程 |
| 清洗已有类别 | [clean-class](clean-class/WORKFLOW.md) | 正检、误检、待复核与失败逐项核销，人工批准后导出副本 |

整理、标注、清洗分别使用 organize-、annotate-、clean-。成熟的业务流程才建立目录。业务配置留在工单，源文件只读。配准、切片和补掩码依赖按目标仓核实。

矩形框人工复核可使用 [VisualEngine](../tools/2-VisualEngine/GUIDE.md)，类别清洗按操作卡的 visual 和 finalize 两步交接。

清洗资源：[类别提示词](clean-class/prompt.md) · [配置模板](clean-class/config.yaml) · [运行入口](clean-class/run.py)
