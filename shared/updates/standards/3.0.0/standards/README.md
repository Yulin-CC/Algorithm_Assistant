# 工程规范

快照版本 `3.0.0`。

按交付物选择。这里只维护跨任务复用的标准与模板。各助手在角色和技能同级的 standards/ 使用本地快照。公共源保留在 shared/standards/。共享版本由更新中心发布，执行步骤和角色选路见当前助手的本地入口。

## 1 Python 开发

- [编写团队 Python 工具或批处理脚本](python/script.md)

## 2 文档

- [编写面向 Git 仓库首页的项目介绍](documentation/readme-git.md)
- [编写仓内工具、模块或算法的操作 README](documentation/readme.md)

## 3 项目与实验

- [三槽工作区](project/agent-demo.md)
- [训练、验证与归档](project/experiments.md)
- [版本和交付边界](project/git.md)
- [QuickStart 入口规范](project/quickstart.md)
- [算法仓布局](project/structure.md)

## 4 数据集

- [变化检测](dataset/change-detection.md)
- [数据集通用规范](dataset/general.md)
- [YOLO 检测与分割](dataset/yolo.md)
- [YOLOE 验证集](dataset/yoloe-val.md)
- [YOLOE 开集训练](dataset/yoloe.md)

## 5 助手开发

- [决策技能与迁移](assistant/skill.md)
- [工单规范](assistant/ticket.md)
- [独立工具约定](assistant/tool.md)
- [流水线边界与验收规范](assistant/workflow.md)
