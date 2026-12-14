# AlgorithmAssistant · 视觉算法助手

选择对应子目录作为工作区根目录打开。三端可以分别使用，同级 shared 提供可选的跨助手组件更新。

| 工作区 | 入口 |
| --- | --- |
| [Cursor](cursor/README.md) | 用 Cursor 打开 cursor/ |
| [DeepSeek Harness](dsh/README.md) | 在 dsh/ 启动 DSH |
| [Codex](codex/README.md) | 用 Codex 打开 codex/，执行 `py -3 assistant.py init` |
| [Shared](shared/README.md) | 在助手目录中执行 `py -3 ../shared/tools/sync.py check` |

## 首次使用

在所选助手中请求项目初始化，按本机实际情况登记目录、模型服务和算力环境。仓库不包含客户工单、个人偏好、运行状态、模型、密钥或真实地图。文档里的路径和主机仅作示例。

## 开发

单团队改动限定在对应目录。跨端能力先发布到 shared，再按各端的验证结果分别提交。见[协作协议](shared/PROTOCOL.md)。Python 3.10+，在 codex/ 与 shared/ 分别执行 `python -m unittest discover -s tests`。
