---
name: agent-customer-task
description: 创建客户工单、整理需求或恢复项目票时使用。
---

# 创建客户工单、整理需求或恢复项目票

1. 在 customer/ 查同任务。新票执行 py -3 assistant.py ticket 名称 "目标"，以命令返回目录为准。旧票保留原名，按 vision-project 核对进度。
2. 在 require/require.md 记录输入范围、类别顺序、忽略项、输出格式、验收样例及未决项。项目票另记目标仓版本和实验位置。复用脚本从需求或配置取类名。
3. 预览放 draft/，临时脚本放 util/。只向 todo.md 追加已验证步骤、计数、阻塞点和续跑位置。交接前逐项检查需求与产物。

## 需求模板

普通数据票在 require/require.md 使用以下头部，替换示例值，单数据集可省 sites。

---
leaf: engine/tools/1-DataEngine/1-Image-Classify/qwen
data_root: "<已确认绝对路径>"
images: images
classes: [类A, 类B]
sites: [子集一]
guide: "<判断口径>"
---

项目票默认一项目一票。头部用 kind: proj、goal_file（有目标文件时填实际路径）、success。正文标题为「工单 · 目标」，按 0 核对、1 范围、2 步骤、3 顺序组织。先对照已有产物，再列最多两项需要用户决定的事。每步按工种、依赖、本机、远端、技能、做法、交付、成功的顺序写字段。工种表示当前会话职责。无动作写 —，未确认路径标待确认。交接给出结论、步骤、工单链接、已齐项和待定项。
