# 训练、验证与归档

- 新版本从仓库说明指定的官方初始权重起训。找不到就记录并核实。明确续训时用对应检查点。
- 同一测试集并排比较上一版和新版，除非明确只测新版或无上一版。旧权重不匹配时暂停对比。多场景等权平均 P、R、F1，变化检测加 mIoU。
- 变化检测 Testdir 和点名的 Feedback 输出 bcd_map 下的 samcd_bcd、edgeopt_bcd，以及 vismask、crop/0-samcd_crop、crop/1-edgeopt_crop。Testdir 加指标。仅出报告时用修边裁图调用已授权的 Qwen。

## 交付
- 可视化进数据集 repro/，实验 0-results/ 存指标和报告。交付保留原图、最终标签、一张总表和少量对比图。过程文件集中在 _work/，清理前核对归属和授权。
- 归档原样复制 config/、data/、logs/，空日志目录从 runs/0-train/logs/ 补同名日志。checkpoint/ 收两份权重、args.yaml、results.csv，另收 testlog.md，vis/ 按需保留。
