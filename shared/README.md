# AlgorithmAssistant Shared

本地更新中心。Cursor、DSH、Codex 各自运行，只有跨助手更新时才需要本目录。请在对应助手的根目录执行命令。Python 3.10+，仅使用标准库。

| 需求 | 命令 |
|---|---|
| 当前仓检查更新 | `py -3 ../shared/tools/sync.py check` |
| 三仓状态 | `py -3 ../shared/tools/sync.py matrix` |
| 看工作地图说明与代码差异 | `py -3 ../shared/tools/sync.py diff workspace-map` |

## 第一次试点

[工作地图 1.0.0](updates/workspace-map/1.0.0/UPDATE.md) 以 Codex 与 DSH 一致的采集、刷新脚本为参考。Cursor 保留独立实现。首次核对三端 list 的四个环境及条目计数。后续以 matrix 实时输出为准。

- [协作协议](PROTOCOL.md) 管理发布、适配、回退。
- [注册表](registry.json) 指定受管文件，components 放草稿，updates 放不可覆盖的发布快照，status 按平台、组件保存本地基线。
- [更新说明模板](templates/UPDATE.md) 适用于代码包和流程包。[standards](standards/README.md) 是工程规范编辑源，各端运行使用独立快照。
- 在本目录运行 `py -3 -B -m unittest discover -s tests` 做隔离演练。

本地文件检查按需触发，不联网、不轮询。尚无 Git 或远程发布依赖。

统一仓发布与组件同步分开执行。发布到 GitHub 前请阅读 [106 发布手册](RELEASE.md)。


## 工程规范与助手架构

首版按[协作协议](PROTOCOL.md)在各助手根审阅并安装。更新中心不主动写入其他团队工作区。

| 组件 | 内容 |
|---|---|
| [standards](updates/standards/3.0.0/UPDATE.md) | 公共规范与本地快照 |
| [workflow-cards](updates/workflow-cards/1.0.0/UPDATE.md) | 历史平铺包，供对照 |
| [pseudo-selector](updates/pseudo-selector/1.0.0/UPDATE.md) | 逐框筛选工具 |
| [assistant-architecture](updates/assistant-architecture/3.0.0/UPDATE.md) | 角色、决策与选路适配要求 |
| [business-workflows](updates/business-workflows/1.0.0/UPDATE.md) | 历史分组版，供对照 |
| [flat-workflows](updates/flat-workflows/1.0.0/UPDATE.md) | 前缀平铺的业务卡、操作详解与引擎手册 |
