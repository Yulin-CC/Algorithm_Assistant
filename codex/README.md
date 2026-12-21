<div align="center">

# 🧭 视觉算法助手 · Codex

**在 Codex 当前会话中按需调用项目技能，也可以用 Python 独立检查 YOLO 标签。**

| 📁 工作区 | 📚 决策入口 | 🔄 公共更新 |
| :---: | :---: | :---: |
| `codex/` | **6** 项 | [agent-sync](.agents/capabilities/management/assistant_sync/CAPABILITY.md) |

[项目首页](../README.md) · [Cursor](../cursor/README.md) · [DeepSeek Harness](../dsh/README.md) · [Codex](README.md) · [Shared](../shared/README.md)

</div>

**从这里开始**　默认分支 `main` 同时包含三个助手。首次下载后，用 Codex 打开 **`Algorithm_Assistant/codex/`**。已有仓库可直接选择该子目录，无需切换分支。

```bash
git clone https://github.com/Yulin-CC/Algorithm_Assistant.git
cd Algorithm_Assistant/codex
```

在新会话中说「请进行项目初始化，只配置本机」。数据、算法仓和算力环境按需登记。下面的路径和命令均以 `codex/` 为工作区根目录。

[AGENTS.md](AGENTS.md) 按任务选择 [母智能体和六个专业角色](.agents/README.md)，按需选择决策技能或直接查阅[工程规范](.agents/standards/README.md)、[基础能力](.agents/capabilities/README.md)和[业务操作卡](engine/workflows/README.md)。

## 目录导航

接续任务先看 `customer/`，查环境先看 [工作地图](workarea/README.md)。

| 目录 | 内容 |
| --- | --- |
| customer/ | 客户工单、需求、进度与预览 |
| workarea/ | env-local/map.json 本机地图、env-完整IP/ 远程地图、runs/ 实验结果 |
| .tmp/ | 可丢弃的临时文件和测试目录 |
| engine/ | [workflows/ 流水线索引](engine/workflows/README.md)、tools/ 视觉工具、server/ 模型服务、buildenv/ 环境说明、requirements.txt 依赖 |
| [.agents/](.agents/README.md) | 角色、决策与旧名选路 |
| [.agents/standards/](.agents/standards/README.md) | 个人工程规范与完整模板 |
| tests/ | 离线回归测试 |

## 第一次使用

说「请进行项目初始化，只配置本机」，提供常用数据根、算法仓根和可选的文档目录。助手把确认后的位置记在 `workarea/env-local/map.json`。只处理一次性任务时可直接提供路径。

| 可以直接说 | 助手会做什么 |
| --- | --- |
| 检查这个 YOLO 检测集，共 4 类，先别改文件 | 对照图像和标签，列出缺失、孤立、越界和非法类别 |
| 给这批图建客户工单，抽 12 张预标注 | 建需求和进度记录，确认模型与图片使用范围，输出样例 |
| 把这个算法仓整理成三槽，先别开训 | 核实入口，分开训练、评测和推理工作区 |
| 继续昨天那张工单 | 对照进度、日志和产物，接着上次可验证的位置执行 |
| 用同一验证集对比两个权重 | 对齐推理参数，比较指标，按类别整理误漏检 |

## 本地命令

Python 3.10+。核心命令只用标准库，以下路径为示例。初始化只创建目录和缺失的地图，不扫描磁盘或连接服务器。

```powershell
py -3 assistant.py init
py -3 assistant.py ticket road "核对道路数据的类别与标签"
py -3 assistant.py audit "D:\datasets\road" --classes 4
py -3 -m unittest discover -s tests -v
```

工单写到 `customer/日期-名称/`，同日同名会停止。检查命令按 images/ 和 labels/ 下的相对路径配对，支持子目录。每行格式为类别编号与归一化的中心点、宽高。空标签单列，最多显示 30 条异常。退出码 0 表示通过，1 表示有异常，2 表示输入错误。该检查不解码图片，也不判断语义错标。

## 工具和环境

- [环境准备](engine/buildenv/README.md)涵盖转换、看图和模型依赖。工具按需安装。
- [数据工具](engine/tools/1-DataEngine)包含格式转换、划分、分类、检测和分割。[看图工具](engine/tools/0-General/0-SmartImage)包含描述、分级、叠图和漏标检查。部分工具默认会写入数据集，先在副本上验证并显式指定输出。
- [服务配置](engine/server/README.md)按需启用。训练和评测使用目标算法仓已有入口，不附带模型、训练数据或算力。
- 私有地图、服务配置、工单、临时文件和运行结果已加入 .gitignore。本机配置与历史工单独立维护。

## 示例 · LabelMe 矩形转 YOLO 检测框

在独立样例目录放置 images/、jsons/ 和 classes.yaml，类别顺序例如 `names: [car, bus]`。确认 labels/ 是新的输出目录。

```powershell
$sample = "D:\datasets\road-sample"
py -3 engine/tools/1-DataEngine/0-Data-Organize/util/convert_json2txt.py --dataset $sample --json-dir "$sample/jsons" --txt-dir "$sample/labels" --yaml "$sample/classes.yaml" --task detect
py -3 assistant.py audit $sample --classes 2
```

转换时同时检查未知类别、跳过形状的计数和样例叠图。格式检查通过仍可能有漏标。

## 维护与公共更新

本地 .agents/standards/ 是工程规范快照，engine/workflows/ 是操作卡。日常运行不依赖 shared。公共规范在 shared/standards/ 维护，按已发布版本更新本地副本。用 `py -3 -m unittest discover -s tests` 检查路由与工具。实际依赖缺口见[操作卡维护清单](engine/workflows/README.md)。

工单使用 customer/，临时文件放 .tmp/。旧 workarea/customer/ 的票不会自动迁移。

| 目的 | 在当前工作区运行 |
| --- | --- |
| 查看本机已登记的环境 | `py -3 assistant.py map list` |
| 检查当前助手的公共组件 | `py -3 ../shared/tools/sync.py check` |
| 查看规范快照与最新版本的差异 | `py -3 ../shared/tools/sync.py diff standards` |
| 比较三端已登记组件 | `py -3 ../shared/tools/sync.py matrix` |

以上命令只读。使用公共更新时保留同级的 `shared/`，比较三端还需保留三个助手目录。新克隆的仓库可能显示“未登记”，验收与回退方法见 [Shared 协作协议](../shared/PROTOCOL.md)。

## 数据工程

[整理多源数据](engine/workflows/organize-merge/WORKFLOW.md) · [按类别审核伪框](engine/workflows/clean-class/WORKFLOW.md)。首次使用先安装 engine/requirements.txt 中的 PyYAML、Pillow。审核需指定服务并确认发送范围，导出只写新副本。

## VisualEngine 本地可视化

[操作指南](engine/tools/2-VisualEngine/GUIDE.md) · [示例报告](engine/tools/2-VisualEngine/metrics/demo.json)

在 codex 目录运行 `python engine/tools/2-VisualEngine/visual_engine.py --metrics` 查看演示，点「打开 JSON」载入本地指标。支持检测框与掩膜、开集与闭集，以及相同测试快照下的多版本对比。也可直接在浏览器中打开 `engine/tools/2-VisualEngine/metrics/index.html`。

类别清洗完成后，使用 `visual` 逐框复核或修订，锁定人工决定后用 `finalize` 导出副本。原图和原标注保持不变。
