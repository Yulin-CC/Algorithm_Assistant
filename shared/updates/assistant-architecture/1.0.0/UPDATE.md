# assistant-architecture 1.0.0

## 接收目标

面向 Cursor 与 DSH。依赖 standards、workflow-cards 1.0.0。保留各平台原生角色、调度方式、审批规则与本地路径。不要照搬 Codex 目录或覆盖本端私有配置。支持本地独立工作，跨端同步时才使用 shared。

## 分层和迁移

1. 主协调角色理解目标、分配范围、解决冲突和验收。项目判断工单、适配、建槽或运行。数据判断来源、划分和后端。标注判断预标、人审与清洗。训练判断初始化与恢复。评测判断可比性和误差。运维判断环境、设备和服务。按平台现有角色映射，不要求创建七个进程。
2. 先盘点入口、模板、附属脚本与使用者。决策技能仅保留判断依据、相邻反例和选路。旧 standard-*、tool-*、agent-* 按实际职能映射至本地规范或操作卡，移除旧文件之前核实所有引用，保留独有条件与回退副本。
3. 工程标准来自本地 standards/。执行顺序、参数传递、人审停点、失败恢复归 engine/workflows/。可执行节点在 engine/tools/。客户输入、时间线与验收只留工单，主机与服务信息只留本地环境。跨端不共享私有数据。
4. 每端保留可查的旧名表。脚本规范对应 python/script.md，数据整理对应 dataset/general.md 和 dataset_merge，三槽对应 setup_demo 与 train_eval_infer，标注对应 box_relabel、pseudo_label_verify、pyramid_label，公共更新对应 assistant_sync。

## 验收与回退

只查规范不运行流程，建槽不启动训练，审核类别不评位置，人工改类须先人审，缺后端如实报告。检查本端链接、旧名、正反例和本地测试，确认脱离 shared 后仍能处理任务。本包不改文件，按本端备份恢复角色规则和路由，不能用 accept 代替适配。
