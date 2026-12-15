# 三槽工作区

建槽前按[版本约定](git.md) 核实至少一次提交。建槽不启动训练。训练、评测、推理结果按实验隔离，不覆盖历史。

## 训练票布局

```text
0-Agent-demo/
├── SKILL.md
├── _demo_train/image-YYMMDD-<场景>-<模型>/
│   ├── Customer.md
│   ├── config/default.yaml
│   ├── data/
│   ├── util/0-train.sh
│   ├── logs/
│   └── 0-results/
├── _demo_eval/
└── _demo_infer/
```

Customer.md 记实验输入和验收，已有票沿用原名。进度统一记助手工单 todo.md。复制真实训练配置并注明来源，保留字段分组，禁止空配置或套用其他票的超参。数据文件按加载器生成。逐槽记录 QuickStart 到原生入口的参数映射，缺失能力标 skipped。仓内说明依次写环境、数据、脚本、训练注意项、评估推理、归档、停止条件。设备被占、权重不明、路径冲突时不启动。
