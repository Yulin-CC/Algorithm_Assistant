---
name: vision-project
description: 管理客户任务、拆需求、接续工单、整理算法仓、创建 0-Agent-demo 或实验三槽时使用。
---

# 项目和工单

1. 先在 customer/ 下定位工单。已有票先读 require/require.md 和 todo.md，查实际文件和最后一条日志。新客户任务用 `py -3 assistant.py ticket 名称 "目标"`。同名冲突先核对是否续作，绝不重建覆盖。
2. 在需求文件写输入、交付格式、类别约定和验收标准。将任务拆成可验证步骤，每步在 todo.md 追加时间、命令、输入输出、计数、异常和下一步。临时工具放票内 util/，预览放 draft/。
3. 整理算法仓先核对 README、版本控制状态、依赖和真实入口。需要三槽时，在目标仓 0-Agent-demo/ 下建立 _demo_train、_demo_eval、_demo_infer，每槽按实验名隔离，训练票下建 config/、data/、util/。保留现有工作，避免将权重纳入版本控制。
4. 把可复现的命令、工作目录、变量、验收方法写在 0-Agent-demo/SKILL.md。未验证入口标待验证。整理项目本身不触发训练。
