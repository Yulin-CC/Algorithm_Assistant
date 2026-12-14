---
name: standard-project-agentdemo
description: 新建或修复 0-Agent-demo 三槽工作区时使用。
---

# 新建或修复 0-Agent-demo 三槽工作区

1. 核实目标仓真实训练、评估、预测入口和配置继承关系。建立 _demo_train、_demo_eval、_demo_infer 三个独立槽，按实验名隔离，已有实验不覆盖。
2. 训练票 config/ 放配置与覆盖项，data/ 放数据描述、划分和类别映射，util/ 放启动与核验脚本。评测和推理显式引用训练票权重，输出各自隔离。
3. 在 0-Agent-demo/SKILL.md 写明工作目录、变量、命令、产物和验收方式。检查路径解析与参数帮助，建槽不启动训练。

## 写入之前

先按 standard-git-repo 检查目标仓根和至少一次提交。没有基线时先在授权范围内建立本地基线，缺少必要授权时说明缺口。检查 0-Agent-demo/ 的忽略与已跟踪状态，避免把本机实验写进已跟踪文件。无需推送。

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
