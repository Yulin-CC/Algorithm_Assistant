# Cursor → Codex 专项技能差异审计 · 2026-12-14

审计对象为两端项目级 SKILL.md。行数取修改前快照，仅用于定位。逐项核对触发、默认行为、模板和验收，不计入工具目录内的独立说明。

| Cursor | Codex | 原版行数 | 适配前行数 | 主要差异 |
|---|---|---:|---:|---|
| agent-auto_demo | [agent-auto-demo](../.agents/skills/agent-auto-demo/SKILL.md) | 358 | 10 | 运行阶段和权重检查已有，缺批次、槽位、结果归档模板 |
| agent-customer_task | [agent-customer-task](../.agents/skills/agent-customer-task/SKILL.md) | 279 | 10 | 已有建票命令，缺需求头、项目步骤字段和核对清单 |
| agent-data_engine | [agent-data-engine](../.agents/skills/agent-data-engine/SKILL.md) | 224 | 10 | 已有后端列表，缺提示类型、服务可用性和分流依据 |
| agent-pyramidlabel | [agent-pyramidlabel](../.agents/skills/agent-pyramidlabel/SKILL.md) | 136 | 10 | 保留人审，缺 keep 分流、二次预测与轮次统计 |
| agent-smart_image | [agent-smart-image](../.agents/skills/agent-smart-image/SKILL.md) | 70 | 10 | 保留定档和漏标，缺过滤步骤及模型目录 |
| agent-source_adapt | [agent-source-adapt](../.agents/skills/agent-source-adapt/SKILL.md) | 57 | 10 | 保留接口适配，缺指定提交和冒烟验收清单 |
| standard-create_readme | [standard-create-readme](../.agents/skills/standard-create-readme/SKILL.md) | 110 | 10 | 有章节概括，缺标题、目录树与命令示范 |
| standard-create_readme_git | [standard-create-readme-git](../.agents/skills/standard-create-readme-git/SKILL.md) | 55 | 10 | 有首页摘要，缺居中页头和正文样式 |
| standard-create_script | [standard-create-script](../.agents/skills/standard-create-script/SKILL.md) | 107 | 10 | 作者规则冲突，缺三引号、运行命令和注释样例 |
| standard-create_skills | [standard-create-skills](../.agents/skills/standard-create-skills/SKILL.md) | 292 | 10 | 保留路由检查，缺工具索引、进度模板和迁移检查 |
| standard-dataset_merge | [standard-dataset-merge](../.agents/skills/standard-dataset-merge/SKILL.md) | 432 | 10 | 保留去重和格式，缺重命名选择与四套数据布局 |
| standard-git_repo | [standard-git-repo](../.agents/skills/standard-git-repo/SKILL.md) | 681 | 10 | 保留逐路径审查，缺本地建仓、双仓和恢复分级 |
| standard-leaf_run | [standard-leaf-run](../.agents/skills/standard-leaf-run/SKILL.md) | 52 | 10 | 保留试跑，缺四后端统一输出约定 |
| standard-project_agentdemo | [standard-project-agentdemo](../.agents/skills/standard-project-agentdemo/SKILL.md) | 148 | 10 | 建槽缺 Git 前置、训练票布局和仓内说明模板 |
| standard-project_merge | [standard-project-merge](../.agents/skills/standard-project-merge/SKILL.md) | 349 | 10 | 保留资料归档，缺入口映射、安装文件处理和建槽衔接 |
| standard-quickstart | [standard-quickstart](../.agents/skills/standard-quickstart/SKILL.md) | 399 | 10 | 保留三个入口，缺变量、配置优先级、备份和完整示例 |
| tool-annotation | [tool-annotation](../.agents/skills/tool-annotation/SKILL.md) | 87 | 10 | 保留裁图回写，缺格式识别与人审交接 |
| tool-build_env | [tool-build-env](../.agents/skills/tool-build-env/SKILL.md) | 150 | 10 | 保留环境隔离，缺 torch 安装顺序和解释器验收 |
| tool-gt_rectify | [tool-gt-rectify](../.agents/skills/tool-gt-rectify/SKILL.md) | 108 | 10 | 保留 dump/apply，缺 alias 及弱标签评测 |
| tool-remote_link | [tool-remote](../.agents/skills/tool-remote/SKILL.md) | 228 | 10 | 保留传输校验，缺分包、空间峰值和超时策略 |

## 适配边界

保留六个 vision 综合入口、单票 todo.md、原件保护和验证要求。恢复用户可见格式与工作顺序。旧版角色调度、主机清单、凭据及附属文件 requi.md、rssh.ps1 不直接移植。建槽检查 Git 基线，普通咨询和数据处理不自动建仓。
