---
name: standard-create-skills
description: 新增、迁移或维护本仓 Codex 项目技能时使用。
---

# 新增、迁移或维护本仓 Codex 项目技能

1. 对比 AGENTS.md 与 .agents/skills/ 现有触发条件。目录用小写连字符，SKILL.md 的 YAML 头包含同名 name 和说明何时使用的 description。
2. 正文写实际入口、输入、执行分支、风险和验收。路径以助手根为基准，按需链接参考资料。沿用单票 todo.md，不引入其他客户端的自动调度或私有配置。
3. 同步 AGENTS.md 路由。检查同名、链接、脚本参数和旧名映射，使用可用的 skill-creator 校验器并运行仓库测试。用正例和邻近反例检查选路。

## 迁移与验收

先列旧名、触发正反例、必填字段、模板、默认选择、例外、依赖技能、人工停点和验收。逐项标明保留、平台替换或舍弃原因。迁移前后用同一任务对比预期输出，不用摘要替代具体格式。正文中文，代码块标语言，长示例放 references/ 并写明何时读取。

工具索引用「入口 | 工作目录 | 环境依赖 | 必填参数 | 输出 | 覆盖行为 | 验收」。多阶段任务复用工单 todo.md，按「时间 | 步骤 | 状态 | 产物与计数 | 阻塞 | 下次入口」追加。仅改一份短文档无需建票。

例如新建 inference.py 必须命中 standard-create-script，修一行已有脚本不重写文件头。建槽用 standard-project-agentdemo，运行已有槽用 agent-auto-demo。检查所有引用在 Codex 内可独立解析。
