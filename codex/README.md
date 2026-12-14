# 视觉算法助手 · Codex 版

在 Codex 中打开本目录，直接描述任务。根目录 [AGENTS.md](AGENTS.md) 负责选择流程，[6 个综合技能和 20 个专项技能](.agents/skills/) 提供操作步骤。项目、数据、训练、测试和运维由当前会话按需承担，不依赖 Cursor 的房间、定时钩子或在线状态。

## 目录导航

接续任务先看 `customer/`，查环境先看 [工作地图](workarea/README.md)。常用命令仍在根目录执行。

| 目录 | 内容 |
| --- | --- |
| customer/ | 客户工单、需求、进度与预览 |
| workarea/ | env-local/map.json 工作地图、runs/ 实验结果 |
| [docs/](docs/README.md) | 项目说明与维护记录 |
| .tmp/ | 可丢弃的临时文件和测试目录 |
| engine/ | tools/ 视觉工具、server/ 模型服务、buildenv/ 环境说明、requirements.txt 依赖 |
| .agents/ | Codex 项目技能 |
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
- [数据工具](engine/tools/1-DataEngine/)包含格式转换、划分、分类、检测和分割。[看图工具](engine/tools/0-General/0-SmartImage/)包含描述、分级、叠图和漏标检查。部分工具默认会写入数据集，先在副本上验证并显式指定输出。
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
