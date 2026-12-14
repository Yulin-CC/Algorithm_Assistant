<div align="center">

# 🧭 AlgorithmAssistant

**在 Cursor、DeepSeek Harness 或 Codex 中，用自然语言完成视觉数据整理、标注复核、训练与评测。**

| 🖥️ 助手工作区 | 🧰 公共更新中心 | 🐍 离线工具 |
| :---: | :---: | :---: |
| **3** 个独立入口 | **1** 个 Shared 目录 | Python **3.10+** |

[Cursor](cursor/README.md) · [DeepSeek Harness](dsh/README.md) · [Codex](codex/README.md) · [Shared](shared/README.md)

</div>

## 从一个具体任务开始

> 检查这份 YOLO 检测数据集，共 4 类。列出缺失标签、孤立标签和越界框，先别改文件。

给助手提供数据集目录即可。也可以用下面的离线命令直接生成 JSON 报告。报告包含图片数、有效框数、空标签数、异常数和最多 30 条异常示例。检查只读取文件，不需要 GPU 或模型服务。

## 下载与选择工作区

```bash
git clone https://github.com/Yulin-CC/Algorithm_Assistant.git
cd Algorithm_Assistant
```

**请用对应客户端打开下表中的子目录。** 每个助手从自己的工作区加载规则、技能和工具，日常任务可以独立运行。

| 客户端 | 打开的目录 | 入口与说明 |
| --- | --- | --- |
| Cursor | [cursor/](cursor/) | [团队协作与工作流程](cursor/README.md) |
| DeepSeek Harness | [dsh/](dsh/) | [角色与任务分工](dsh/AGENTS.md) |
| Codex | [codex/](codex/) | [项目技能与离线工具](codex/README.md) |

首次使用可以直接说「请进行项目初始化，只配置本机」，再提供常用数据根和算法仓根。一次性任务也可以直接给出路径。工作地图、客户工单、密钥与运行记录留在本机。

## 第一次离线检查

在仓库根目录执行以下命令。将示例路径换成包含 `images/` 与 `labels/` 的数据集根目录，按实际类别数调整 `--classes`。Windows 可用 `py -3` 替代 `python3`。

```bash
python3 codex/assistant.py audit "/path/to/dataset" --classes 4
```

图片和标签按相对路径配对，例如 `images/train/01.jpg` 对应 `labels/train/01.txt`。退出码 0 表示通过，1 表示发现异常，2 表示输入错误。该命令只检查检测框格式和配对关系，图片损坏、漏标和语义错标仍需另行复核。

## 视觉工程流程

| 任务 | 可以这样提问 |
| --- | --- |
| 数据准备 | 抽取 12 张样例，将 LabelMe 矩形转成 YOLO 检测框，输出到新目录并叠图复核。 |
| 变化检测 | 核对 A/B 图像对的尺寸和配准情况，列出需要人工复查的样本。 |
| 模型训练 | 检查算法仓入口、数据划分和初始权重，准备一次可复现实验，暂不开训。 |
| 版本对比 | 在同一测试集上对比两个模型，按场景汇总指标和误漏检样例。 |

训练和模型推理需要自行准备算法仓、数据、权重及算力。部署前先查看对应工作区的环境和服务说明。示例地址仅供演示。

## 跨助手更新

[Shared](shared/README.md) 用于发布公共组件和业务规范。各端独立验收，保留自己的命令入口和实现。若要比较三端，请保留四个同级目录。从仓库根目录运行以下只读检查。

```bash
cd codex
python3 ../shared/tools/sync.py matrix
```

新克隆的仓库尚未登记本地验收结果。查看 [协作协议](shared/PROTOCOL.md) 了解版本登记、差异检查和回退方式。

## 开发与测试

从仓库根目录分别运行两套离线测试。部分视觉工具及转换测试需要 [Python 依赖](codex/engine/requirements.txt)。

```bash
(cd codex && python3 -m unittest discover -s tests)
(cd shared && python3 -m unittest discover -s tests)
```
