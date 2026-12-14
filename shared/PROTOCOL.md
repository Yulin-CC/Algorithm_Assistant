# 三方协作协议 v1

每个助手只维护自己的副本和本中心。只有用户指定时才跨仓修改。共享组件不得在运行时导入 shared。平台规则、入口和技能由各仓适配。状态证据只记录测试范围与结论，排除工单内容、密钥、主机和真实数据。

## 发布

在 registry.json 新增唯一的小写连字符组件名。代码型填 `{"kind":"code","files":["engine/example.py"]}`，只列各端同路径的公共源码。流程型填 `{"kind":"feature","files":[]}`，通过说明传播行为及验收标准。首版仅支持既有同路径文件，增加、删除、改名或变更组件清单时请另建组件，首次落地由各端审查后手动安装。业务规范可在 standards 编写，发布内容须完整放入 UPDATE.md。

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
