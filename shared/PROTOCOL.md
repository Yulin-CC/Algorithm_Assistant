# 三方协作协议 v1

每个助手只维护自己的副本和本中心。只有用户指定时才跨仓修改。共享组件不得在运行时导入 shared。平台规则、入口和技能由各仓适配。状态证据只记录测试范围与结论，排除工单内容、密钥、主机和真实数据。

## 发布

在 registry.json 新增唯一的小写连字符组件名。代码型填 `{"kind":"code","files":["engine/example.py"]}`，只列各端同路径的公共源码。流程型填 `{"kind":"feature","files":[]}`，通过说明传播行为及验收标准。首版仅支持既有同路径文件，增加、删除、改名或变更组件清单时请另建组件，首次落地由各端审查后安装。规范组件和操作卡按下节规则发布。

复制 templates/UPDATE.md 到 components/组件名/UPDATE.md，检查变更和敏感内容，测试后发布。用三段数字版本，修复递增末位，兼容增强递增中位，不兼容升级递增首位。版本只增不改。示例中的 1.1.0 代表未来版本。

```powershell
py -3 ../shared/tools/sync.py publish workspace-map 1.1.0 --notes ../shared/components/workspace-map/UPDATE.md
```

发布生成 manifest.json、说明和文件快照，仅写本地公共目录。哈希用于检测意外改动，不能认证发布者。审阅清单、代码和说明后再执行。发布者也要在本仓验收登记。

## 获取和回退

```powershell
py -3 ../shared/tools/sync.py check
py -3 ../shared/tools/sync.py diff workspace-map 1.1.0
py -3 ../shared/tools/sync.py apply workspace-map 1.1.0
```

apply 只写当前仓已登记且完全匹配旧公共版本的文件，先备份到本仓 .tmp/shared-sync/组件名/目标版本/，状态变为待验收。手工适配、首次接入和流程包跳过 apply，先保留本地副本，按差异合并。一次只让一个会话更新同一仓的同一组件。验收完成前保留备份。

运行本仓命令或测试，成功后填写实际结果。accept 是人工验收声明，不自动执行测试。流程包的行为依靠人工验收。matrix 仅检查登记的源码及说明包，无法判断业务行为是否完全相同。

```powershell
py -3 ../shared/tools/sync.py accept workspace-map 1.1.0 --evidence "填写实际通过的测试及限制"
```

需要撤回自动升级时，指定刚应用的目标版本。若升级后又有改动，先手工比较。无法自动恢复的手工适配由本仓基于备份或 Git 恢复，恢复后重新验证。失败时不得标记通过。

```powershell
py -3 ../shared/tools/sync.py rollback workspace-map 1.1.0
```


## 规范与本地快照

公共工程规范的编辑源是 shared/standards/。发布前将 shared/standards/README.md 的快照版本更新为目标版本。发布 standards 时只读此目录中的登记文件，updates/standards/版本/standards/ 是不可覆盖的已发布快照。各助手在各自智能体目录的 standards/ 使用普通文件，运行不读取共享中心。规范的 accept 要求文件与所选发布版逐字节一致，各端差异写入本端角色或路由。改稿不自动发布，发布不自动覆盖任一助手。

workflow-cards 由发布助手的 engine/workflows/ 提供。pseudo-selector 单独提供筛选节点。assistant-architecture 是流程说明包，须手工适配角色、原生入口和旧名。文件包只处理 registry.json 明确列出的文件，增加或改名沿用新建组件的约定。

### 接收端首次安装

在接收助手根运行 check 和 diff，审阅说明及文件。对 standards、workflow-cards、pseudo-selector 三个文件包，首次安装要求组件未登记且全部目标文件不存在。部分已有时先保留副本并手工比对。以下以规范为例。

```powershell
py -3 ../shared/tools/sync.py diff standards 1.0.0
py -3 ../shared/tools/sync.py install standards 1.0.0
py -3 ../shared/tools/sync.py check standards
```

install 不登记验收。核对索引、链接、快照内容与本地任务后，按上文 accept 记录真实结果。后续升级使用 diff、apply、验证、accept。已有登记但文件缺失时先从对应发布包恢复。首次安装无前版，撤回前核对清单与哈希，保留后续改动，仅撤回本轮新增内容。禁止用整目录覆盖解决冲突。

## 历史版本 2.0 业务分组迁移

workflow-cards 1.0.0 保留作历史对照。business-workflows 接替业务卡并附引擎手册。先按 assistant-architecture 2.0.0 在本端恢复基础能力。已有旧索引时必须手工合并，空白端可 install。验收新包后 check 将旧包标记为历史组件，仍可 diff。不得将旧包重新应用到已迁移目录。

## 3.0 布局

共享规范的逻辑路径与包内路径仍为 standards/。本地映射为 .agents/standards/、.cursor/standards/、.dsh/standards/。旧端先 diff，再备份并迁移目录，完成本端引用更新后验收。flat-workflows 替代前两代操作卡组件。旧版留作比对，验收新版后不再按旧清单检查缺失。回退目录变更需恢复入口和状态备份。
