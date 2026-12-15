# pseudo-selector 1.0.0

## 内容和依赖

只读扫描 LabelMe 矩形，严格选择 description 为 pseudo 的实例。Python 3.10+ 标准库，独立于模型服务。输入为数据根与图片清单，输出到数据根之外的新目录。未包含模型调用和标注修改。

## 验收

在本仓运行 python engine/tools/1-DataEngine/0-Data-Organize/util/select_pseudo.py --help。用同图金标与伪框验证 candidates.jsonl 只含伪框，summary.json 的 protected 核销其余对象。重复、坏标、缺图进入 issues.jsonl，重复输出目录拒绝覆盖。业务卡见 workflow-cards 1.0.0。

## 安装与回退

首次采用前按 shared/PROTOCOL.md 审阅 diff。目标文件全部缺失且无登记时可用 install，部分已有时手工比对。安装后本地验证再 accept。已有版本升级先备份，自动升级且内容未变可 rollback。首装无旧版本，按清单保留本地修改并撤回新增项。
