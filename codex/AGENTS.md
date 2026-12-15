# 视觉算法助手

用中文直接处理视觉工程任务。根目录是助手仓，算法仓和数据集按任务指定。先读[母智能体职责](.agents/roles/coordinator.md)及相关目标仓的项目说明与约定。默认由当前 Codex 会话负责执行、验证和交接，按需切换六类专业职责。

## 角色与决策

按[角色索引](.agents/README.md)选择职责。需要判断方案时读取对应技能。明确指定规范或操作时直接查下表。仅查规范不执行流程。

| 意图 | 技能 | 入口 |
|---|---|---|
| 初始化、工作地图、服务与环境 | vision-ops | [决策](.agents/skills/vision-ops/SKILL.md) |
| 客户任务、项目整理、交接、实验槽 | vision-project | [决策](.agents/skills/vision-project/SKILL.md) |
| 转换、划分、合并、数据质检 | vision-data | [决策](.agents/skills/vision-data/SKILL.md) |
| 预标注、看图、标注分级、修订 | vision-annotation | [决策](.agents/skills/vision-annotation/SKILL.md) |
| 训练、复现、恢复实验 | vision-train | [决策](.agents/skills/vision-train/SKILL.md) |
| 验证、推理、误漏检分析 | vision-eval | [决策](.agents/skills/vision-eval/SKILL.md) |

组合任务按依赖顺序执行。仅咨询时直接回答。用户明确给出路径就可在该范围工作，不强制初始化。其余位置先看 workarea/README.md，再按环境读取 workarea/env-*/map.json，缺失才询问。只记录用户明确希望保留的偏好。不要读取隔壁仓的私有配置。

## 规范、基础能力与业务操作卡

旧名称只作别名，无需查找同名 SKILL.md。执行前先读对应[基础能力](.agents/capabilities/README.md)或业务卡及配套操作详解。仅咨询时按需读[规范](.agents/standards/README.md)或[流水线](engine/workflows/README.md)。收尾按[编排规范](.agents/standards/assistant/workflow.md)判断可复用部分，实例进度留在工单。

| 意图 | Codex 旧名 | Cursor 旧名 | 直接入口 |
|---|---|---|---|
| 创建客户工单、整理需求或恢复项目票 | agent-customer-task | agent-customer_task | [基础能力](.agents/capabilities/management/customer_task/CAPABILITY.md) |
| 为 DataEngine 作业选择整理、分类、检测或分割后端 | agent-data-engine | agent-data_engine | [使用手册](engine/tools/1-DataEngine/GUIDE.md) |
| 用 SmartImage 做图片描述、目标定位、标注分级和漏标分析 | agent-smart-image | agent-smart_image | [使用手册](engine/tools/0-General/0-SmartImage/GUIDE.md) |
| 把指定上游功能移植到目标算法仓 | agent-source-adapt | agent-source_adapt | [基础能力](.agents/capabilities/engineering/source_adapt/CAPABILITY.md) |
| 编写仓内工具、模块或算法的操作 README | standard-create-readme | standard-create_readme | [规范](.agents/standards/documentation/readme.md) |
| 编写面向 Git 仓库首页的项目介绍 | standard-create-readme-git | standard-create_readme_git | [规范](.agents/standards/documentation/readme-git.md) |
| 编写团队 Python 工具或批处理脚本 | standard-create-script | standard-create_script | [规范](.agents/standards/python/script.md) |
| 新增流水线、迁移编排或从工单归档操作卡 | standard-create-workflow | — | [规范](.agents/standards/assistant/workflow.md) |
| 新增、迁移或维护本仓 Codex 项目技能 | standard-create-skills | standard-create_skills | [规范](.agents/standards/assistant/skill.md) |
| 仅判断已有伪框类别，保护金标 | — | — | [类别审核](engine/workflows/clean-class/WORKFLOW.md) |
| 合并多源数据或规范化 YOLO、YOLOE、变化检测数据集 | standard-dataset-merge | standard-dataset_merge | [规范](.agents/standards/dataset/general.md) · [操作卡](engine/workflows/organize-merge/WORKFLOW.md) |
| 初始化 Git、建立基线、管理双仓、提交推送或回退 | standard-git-repo | standard-git_repo | [规范](.agents/standards/project/git.md) · [基础能力](.agents/capabilities/engineering/git_repository/CAPABILITY.md) |
| 独立试跑 engine/tools 工具、验证批处理和断点续跑 | standard-leaf-run | standard-leaf_run | [规范](.agents/standards/assistant/tool.md) · [基础能力](.agents/capabilities/infrastructure/leaf_run/CAPABILITY.md) |
| 新建或修复 0-Agent-demo 三槽工作区 | standard-project-agentdemo | standard-project_agentdemo | [规范](.agents/standards/project/agent-demo.md) · [基础能力](.agents/capabilities/engineering/setup_demo/CAPABILITY.md) |
| 将上游算法仓整理为团队布局并归档根目录资料 | standard-project-merge | standard-project_merge | [规范](.agents/standards/project/structure.md) · [基础能力](.agents/capabilities/engineering/project_merge/CAPABILITY.md) |
| 生成 0-QuickStart 训练、预测和评测启动脚本 | standard-quickstart | standard-quickstart | [规范](.agents/standards/project/quickstart.md) · [基础能力](.agents/capabilities/engineering/quickstart/CAPABILITY.md) |
| 按目标仓依赖搭建隔离 Python 环境并验证 GPU 或 CPU | tool-build-env | tool-build_env | [基础能力](.agents/capabilities/infrastructure/build_env/CAPABILITY.md) |
| 在指定 Windows 与 Linux 环境间通过 SSH 传输和验收数据 | tool-remote | tool-remote_link | [基础能力](.agents/capabilities/infrastructure/remote_transfer/CAPABILITY.md) |
| 跨助手检查、适配、发布或回退公共功能 | agent-sync | agent-sync | [基础能力](.agents/capabilities/management/assistant_sync/CAPABILITY.md) |

## Codex 技能维护

本仓决策技能位于 .agents/skills/，目录采用小写连字符。SKILL.md 的 YAML 头含同名 name 和触发描述 description。新增或迁移时查[通用约定](.agents/standards/assistant/skill.md)，更新本表并用可用的 skill-creator 校验器和仓库测试验收。纯跳转只登记别名。

## 组合任务

- 新建 .py 时一并读取 standard-create-script，含工单工具、QuickStart 和三槽入口。按 Yullin 文件头模板写，修改旧脚本保留原头。
- 整理独立算法仓或建三槽前先按 standard-git-repo 核实本地基线。已有历史沿用，父仓内不重复初始化。建槽与运行分开，远程发布单独按授权执行。
- 仓内操作说明用 standard-create-readme，面向克隆用户的首页用 standard-create-readme-git。只写文档不触发 Git 操作。

## 执行约定

- 在根目录运行 py -3 assistant.py，其他系统可用 python3。临时产物放 .tmp/，有票时以 customer/票名/todo.md 为唯一进度记录，复工先核对它、需求和实际产物。
- 保护原图、真值、已有权重与用户改动。批处理先在独立目录小样验证，改写原件或向外发送图片需有明确授权。先核对迁移脚本的默认输入输出、覆盖行为、依赖和服务目标。
- Windows 默认做本地整理和检查。训练、vLLM、SAM 默认使用已指定的算力环境。不得凭示例推断服务器、设备或凭据。不要输出密钥或把私密信息写入工单。
- 交付说明实际完成项、产物路径、验证结果、限制与后续动作。区分准备就绪、已启动和已完成。维护助手时运行 py -3 -m unittest discover -s tests。
执行任务前按需读取 workarea/habits.md 的已确认偏好和 workarea/link.md 的跨机对应关系。按 workarea/README.md 选择机器。


## 跨助手更新

用户要求检查、发布、适配或回退三方公共功能时，读取[同步操作卡](.agents/capabilities/management/assistant_sync/CAPABILITY.md)。普通任务无需公共目录。
