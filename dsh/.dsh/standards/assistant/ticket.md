# 工单规范

每票以 todo.md 为唯一进度记录，保留时间、步骤、状态、产物与计数、阻塞、续跑入口。需求与验收写入 require/require.md。

## 需求模板

普通数据票在 require/require.md 使用以下头部，替换示例值，单数据集可省 sites。

```yaml
---
leaf: engine/tools/1-DataEngine/1-Image-Classify/qwen
data_root: "<已确认绝对路径>"
images: images
classes: [类A, 类B]
sites: [子集一]
guide: "<判断口径>"
---
```

项目票默认一项目一票。头部用 kind: proj、goal_file（有目标文件时填实际路径）、success。正文标题为「工单 · 目标」，按 0 核对、1 范围、2 步骤、3 顺序组织。先对照已有产物，再列最多两项需要用户决定的事。每步按工种、依赖、本机、远端、技能、做法、交付、成功的顺序写字段。工种表示当前会话职责。无动作写 —，未确认路径标待确认。交接给出结论、步骤、工单链接、已齐项和待定项。
