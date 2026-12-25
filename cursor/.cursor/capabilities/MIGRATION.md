# 知识迁移对照 · 2026-12-15

按旧名追踪手册。逐行比较 Cursor 与 DSH，按当前目录适配路径、示例主机和票名。Codex 旧卡全文保留并更新链接。操作示例须按目标仓复核，未进行真实训练、部署、传输或推送。

| 原技能 | 当前入口 | 来源与处理 |
|---|---|---|
| agent-auto-demo | [查看](../../engine/tools/references/experiment-train_eval_infer-details.md) | DSH 正文，保留操作分支和模板 |
| agent-customer-task | [查看](management/customer_task/CAPABILITY.md) | DSH 正文，保留操作分支和模板 |
| agent-data-engine | [查看](../../engine/tools/1-DataEngine/GUIDE.md) | DSH 正文，保留操作分支和模板 |
| agent-pyramidlabel | [查看](../../engine/tools/references/annotation-pyramid_label-details.md) | DSH 正文，保留操作分支和模板 |
| agent-smart-image | [查看](../../engine/tools/0-General/0-SmartImage/GUIDE.md) | DSH 正文，保留操作分支和模板 |
| agent-source-adapt | [查看](engineering/source_adapt/CAPABILITY.md) | DSH 正文，保留操作分支和模板 |
| agent-sync | [查看](management/assistant_sync/CAPABILITY.md) | 现行同步手册覆盖旧命令，按本地协议执行 |
| standard-create-readme | [查看](../standards/documentation/readme.md) | 比对原文并补齐通用规范，平台注册示例仅作参考 |
| standard-create-readme-git | [查看](../standards/documentation/readme-git.md) | 比对原文并补齐通用规范，平台注册示例仅作参考 |
| standard-create-script | [查看](../standards/python/script.md) | 比对原文并补齐通用规范，平台注册示例仅作参考 |
| standard-create-skills | [查看](../standards/assistant/skill.md) | 比对原文并补齐通用规范，平台注册示例仅作参考 |
| standard-dataset-merge | [查看](../../engine/workflows/organize-merge/DETAILS.md) | DSH 正文，保留操作分支和模板 |
| standard-git-repo | [查看](engineering/git_repository/CAPABILITY.md) | Cursor 正文，保留操作分支和模板 |
| standard-leaf-run | [查看](infrastructure/leaf_run/CAPABILITY.md) | DSH 正文，保留操作分支和模板 |
| standard-project-agentdemo | [查看](engineering/setup_demo/CAPABILITY.md) | Cursor 正文，保留操作分支和模板 |
| standard-project-merge | [查看](engineering/project_merge/CAPABILITY.md) | DSH 正文，保留操作分支和模板 |
| standard-quickstart | [查看](engineering/quickstart/CAPABILITY.md) | DSH 正文，保留操作分支和模板 |
| tool-annotation | [查看](../../engine/tools/references/annotation-box_relabel-details.md) | DSH 正文，保留操作分支和模板 |
| tool-build-env | [查看](infrastructure/build_env/CAPABILITY.md) | Cursor 正文，保留操作分支和模板 |
| tool-gt-rectify | [查看](../../engine/tools/references/annotation-gt_rectify-details.md) | DSH 正文，保留操作分支和模板 |
| tool-remote | [查看](infrastructure/remote_transfer/CAPABILITY.md) | Cursor 正文，保留操作分支和模板，保留原生脚本，须显式传主机并检查清理范围 |

附件随能力保存。Git 需求原文与远程脚本见对应手册。工作区、训练、评测、预标和伪框审核沿用 Codex 卡。历史版本选择与平台注册需按本端核实。

## 对照记录

- Cursor、DSH 各 21 份原始技能，另有 Git 需求和远程脚本。与 Codex 重构前同名文件逐项对应。历史源文件 SHA-256 清单在 Codex 的知识迁移备份中。原始技能目录保留在各自备份中。Cursor 远程专用技能和脚本原位保留，以该端脚本实际行为为准。
- Cursor 原文的二、三级标题逐项核对。远程 Known roots 由实例清单改为路径核对，Server IDs 与新主机确认移到本地地图流程。历史目录映射只作示例。禁止跨任务清理同主机的 SSH 进程。
- 客户端专有的技能注册、团队房间和派工机制按本端规则执行。平台工具目录采用 engine/ 前缀，缺少叶说明时先核对真实脚本。脚本与 README 写法复用已有规范，补齐差异，旧技能台账模板留在编写参考中。
- 旧卡的参数示例与主卡冲突时先看授权和本端工具。弱标签、裁图改类写隔离副本。仅验证结构、路由和本地小样，不代表各模型或平台运行已等价。
