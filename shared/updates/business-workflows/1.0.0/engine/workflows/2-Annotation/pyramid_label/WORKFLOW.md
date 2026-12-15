# 金字塔迭代标注、分轮抽样和人审续跑

执行前核对本端同目录[操作详解](DETAILS.md) 的命令、模板和停点。缺失时先恢复本端操作详解。

1. 从工单确定 gold/ 金标、toclean/ 待审池、轮次规模、抽样种子、审标方式和终止条件。按相对路径排重，隔离验证集，固定每轮样本清单。
2. 仅用已通过的金标按 vision-train 训练，用指定权重对本轮未审样本预标至 pre/round-k/。保留模型版本、阈值和原始预测。
3. 人工审完才将通过项加入新版 gold，退回项留在待审池。未审完停在本轮，不启动下轮训练。保留伪标时单列 pseudo/，核对与金标无交集，按清单核销漏项。

## 审核模式

沿用票内选择。all 模式全量人审，check_frac=1，关闭 pass2。keep 模式按 check_frac 抽审，首轮预测按 conf_pass1 分流，等待人审后更新 gold，再训练校验模型。未抽审项经 pass2 达到 conf_pass2 才进入 pseudo，未达标保留待审。未明确允许伪标时不自动接纳。

每轮记「轮次 | 入选 | 抽审 | 通过 | 伪标 | 剩余 | 权重 | 状态」。all 核对 gold 覆盖，keep 核对 gold 和 pseudo 互斥且并集覆盖目标清单。未覆盖项逐条说明，默认不合入正式 labels/。


## 轮次依赖与续跑

核对 project、backend、data_root、work_root、classes、schedule_pct 和审核模式。每轮固定 datasets/项目/round-k/ 入选清单、check 抽样和权重，完成可恢复步骤即在 todo.md 写入当前阶段和下一步。重启先核对已选样本和人工处理记录，禁止重抽覆盖。

历史票内的 pyramid_build_round.py、pyramid_prelabel.py、pyramid_txt2json.py 分别负责选样、预标及转 LabelMe。当前 Codex 引擎未附这三个脚本。先检查实际票内 util/ 或验证等价工具。不能据此宣称可自动运行。末轮残留的空框策略由工单明确，不自动转金标。

## 阶段交接

[整理数据](../../1-Dataset/dataset_merge/WORKFLOW.md)固定本轮金标和验证集 → [训练](../../3-Experiment/train/WORKFLOW.md)交付明确的权重文件 → 按约定[评测](../../3-Experiment/evaluate/WORKFLOW.md) → [预标](../prelabel/WORKFLOW.md)交付候选。若只复核已有伪框类别，可加入[类别审核](../pseudo_label_verify/WORKFLOW.md)。人工签收清单是下轮合并的输入，服务失败或未判定项保留在待审池。
