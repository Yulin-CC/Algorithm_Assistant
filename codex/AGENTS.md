# 视觉算法助手

用中文直接处理视觉工程任务。根目录是助手仓，算法仓和数据集按任务指定。先读相关目标仓的项目说明与约定。默认由当前 Codex 会话负责执行、验证和交接，五类职责按需切换。

## 按意图读取 .agents/skills/ 下相应目录的 SKILL.md

| 意图 | 技能 |
|---|---|
| 跨助手检查更新、发布、适配和回退公共功能 | agent-sync |
| 初始化、工作地图、服务与环境 | vision-ops |
| 客户任务、项目整理、交接、实验槽 | vision-project |
| 转换、划分、合并、数据质检 | vision-data |
| 预标注、看图、标注分级、修订 | vision-annotation |
| 训练、复现、恢复实验 | vision-train |
| 验证、推理、误漏检分析 | vision-eval |

组合任务按依赖顺序执行。仅咨询时直接回答。用户明确给出路径就可在该范围工作，不强制初始化。其余位置先看 workarea/README.md，再按环境读取 workarea/env-*/map.json，缺失才询问。只记录用户明确希望保留的偏好。不要读取隔壁仓的私有配置。

## 专项技能

命中具体任务时优先读对应专项，涉及其他阶段再读相关综合技能。用户沿用 Cursor 旧名时按下表映射。路径相对助手根目录，算法仓内路径相对目标仓。

| 意图 | 技能 | Cursor 旧名 |
|---|---|---|
| 运行已有三槽 Demo，串联训练、评测和推理 | agent-auto-demo | agent-auto_demo |
| 创建客户工单、整理需求或恢复项目票 | agent-customer-task | agent-customer_task |
| 为 DataEngine 作业选择整理、分类、检测或分割后端 | agent-data-engine | agent-data_engine |
| 金字塔迭代标注、分轮抽样和人审续跑 | agent-pyramidlabel | agent-pyramidlabel |
| 用 SmartImage 做图片描述、目标定位、标注分级和漏标分析 | agent-smart-image | agent-smart_image |
| 把指定上游功能移植到目标算法仓 | agent-source-adapt | agent-source_adapt |
| 编写仓内工具、模块或算法的操作 README | standard-create-readme | standard-create_readme |
| 编写面向 Git 仓库首页的项目介绍 | standard-create-readme-git | standard-create_readme_git |
| 编写团队 Python 工具或批处理脚本 | standard-create-script | standard-create_script |
| 新增、迁移或维护本仓 Codex 项目技能 | standard-create-skills | standard-create_skills |
| 合并多源数据或规范化 YOLO、YOLOE、变化检测数据集 | standard-dataset-merge | standard-dataset_merge |
| 初始化 Git、建立基线、管理双仓、提交推送或回退 | standard-git-repo | standard-git_repo |
| 独立试跑 engine/tools 工具、验证批处理和断点续跑 | standard-leaf-run | standard-leaf_run |
| 新建或修复 0-Agent-demo 三槽工作区 | standard-project-agentdemo | standard-project_agentdemo |
| 将上游算法仓整理为团队布局并归档根目录资料 | standard-project-merge | standard-project_merge |
| 生成 0-QuickStart 训练、预测和评测启动脚本 | standard-quickstart | standard-quickstart |
| 裁框到类别目录，人工移动后回写 LabelMe 或 YOLO 类别 | tool-annotation | tool-annotation |
| 按目标仓依赖搭建隔离 Python 环境并验证 GPU 或 CPU | tool-build-env | tool-build_env |
| 按模型误检复核漏标并生成 _m 弱标签 | tool-gt-rectify | tool-gt_rectify |
| 在指定 Windows 与 Linux 环境间通过 SSH 传输和验收数据 | tool-remote | tool-remote_link |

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

用户要求检查、发布、适配或回退三方公共功能时，读取 `.agents/skills/agent-sync/SKILL.md`。普通任务无需公共目录。
