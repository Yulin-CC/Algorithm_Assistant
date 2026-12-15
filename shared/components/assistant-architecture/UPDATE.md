# 助手架构 3.0.0

流程说明包，需手工适配，保留客户端原生角色与协作。迁移前备份现有入口、附页、技能原文和附件，逐节对照。原始知识不可用概述替代。若拿不到原稿，先恢复备份，标记缺口并暂停相应验收。

在角色和决策同级建立 capabilities/<分类>/<名称>/CAPABILITY.md。保留基础操作的输入、命令、默认值、平台差异、确认、异常、恢复和验收。逐条迁入以下旧卡及对应原始技能，旧名由入口表直达。

- infrastructure — workspace build_env remote_transfer leaf_run
- engineering — git_repository project_merge source_adapt quickstart setup_demo
- management — customer_task assistant_sync

build_env 核对 VENV、NEED_TORCH、PKGS、PYTHON、uv 主路径、GPU 与 CPU 授权、conda 与 pip 备选、清理及交接。历史 wheel 表须按仓库版本重核。保留 Git 需求和远程硬超时附件，主机须显式指定，只结束本次作业。工作地图和建票使用本端命令。

与 standards 3.0.0、flat-workflows 1.0.0 联合迁移。旧 data_engine 和 smart_image 迁至各工具 GUIDE.md。更新指向旧路径的角色、技能、入口表和测试。确认仅查规范不执行、建槽不开训、人工改类先人审、伪框只判类别。原稿和新稿逐项验收后登记，回退恢复本端备份与旧版入口，勿覆盖后续改动。

将规范快照移至角色与技能同级。业务卡按前缀平铺，强制检查旧名映射和所有相对链接。读取本端原始技能备份，逐节核对 21 项历史技能与两个附件。保留原生角色、平台专用技能和脚本。未恢复原文时不得仅凭新版摘要登记验收。
