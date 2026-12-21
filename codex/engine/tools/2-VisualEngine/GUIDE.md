# VisualEngine 本机指标查看与矩形框审阅

Python 3.10 以上和 Pillow，使用桌面浏览器。无需外部平台、模型或 GPU。以下命令在助手根目录的 PowerShell 中运行。

## 算法指标

```powershell
py -3 engine/tools/2-VisualEngine/visual_engine.py --metrics
py -3 engine/tools/2-VisualEngine/visual_engine.py --metrics "D:\实验 A\metrics.json" "D:\实验 B\metrics.json"
```

不传文件会显示[虚构示例](metrics/demo.json)。传文件时请替换示例路径。服务只监听本机随机端口，加 --no-browser 可手动打开地址，Ctrl+C 停止。命令行传入的 JSON 会完整提供给本机浏览器，请只选指标文件。也可直接用浏览器打开 [metrics/index.html](metrics/index.html)，点「打开 JSON」多选并替换当前数据。浏览器选取的文件仅在页面内读取，刷新后恢复初始状态。

支持 VLLabel 评测输出的 metrics.json，例如 `{"B":{"P":0.81,"R":0.76,"mAP50":0.79,"mAP50-95":0.56}}`。B 是检测框，M 是可选掩膜。闭集展示 P、R、mAP50、mAP50-95，开集展示 AP、AP50、APr、APc、APf。分数为 0～1，缺失、null 或 -1 显示为 —。无版本信息时每条独立展示。

多版本数据用 `{"reports":[...]}`，也支持单条报告或数组。每条包含 metrics、model（唯一版本名或用 mid 区分）、protocol（open 或 closed）、dataset、batch、total（张数）、snapshot（测试数据与标注的快照标识）。平台有 did、bid 时优先按 ID 匹配。created 可用 ISO 时间，小样标记 sample 为 true，省略视为正式结果。快照由报告提供，查看器不读取原始测试集核验。请勿用相同占位符代替不同快照。

「指标概览」在同一协议内每个批次取最新记录，时间相同时取首条，各批次等权平均。有正式结果时排除小样。「版本对比」可选 2～5 个版本，按协议、测试集、批次、张数和快照匹配正式记录。每项只计算所有版本都有有效值的共同测试集。切换基准版本可查看百分点差。演示数据闭集检测框 Atlas v1 的平均 P 应为 0.7880，Atlas v2 高 2.55 个百分点。

指标页面独立放在 metrics/，复用 web/theme.css，不依赖平台任务库，也不在下方审阅界面的发布包内。

## 矩形框审阅

输入是 images/ 和 jsons-bbox/ 下同名的图像和 LabelMe 文件。支持 jpg、jpeg、png、bmp、webp 和 rectangle，图像坐标以文件像素为准。

```powershell
py -3 engine/tools/2-VisualEngine/visual_engine.py --help
py -3 engine/tools/2-VisualEngine/visual_engine.py --dataset DATA --output OUT
```

OUT 为数据集之外的独立目录。只在本机随机端口提供单批次服务，默认打开浏览器。加 --no-browser 可自行打开终端输出的地址。Ctrl+C 停止。在本机可信环境使用，服务运行期间本机其他进程也可访问。预览按图读取，不要在审阅中修改输入。

## 清洗后的独立视觉审阅和视觉标注

从助手根执行 `py -3 engine/workflows/clean-class/run.py CONFIG.yaml visual --no-browser`。先按 [类别清洗](../../workflows/clean-class/WORKFLOW.md) 完成模型判定。服务只读本批候选和图像，打开打印出的 /review。无需 VLLabel、平台任务库或另一项目的服务。

按 Space 查原图与理由。疑似误检组选中要保留的框，其余删除。其他待审组选中要删除的框，其余保留。核对按钮上的数量后确认整页。删除项进入待剔除清单，导出时仅从副本移除。双击可拖动选中框、拖角点或按 R 重画，Q 返回。此入口仅修订已有候选，不增删金标或修改类别。完成后点“完成审阅”锁定，再按操作卡导出副本。修框即确认类别。撤回确认会撤销该项修订。

## 简易界面操作

按建议筛选，用上一条、下一条逐项检查。保留表示接受类别，改框后需在图上拖拽并保存。改框也确认该目标类别。只有清洗流程传入的误检候选可剔除。侧栏前三个计数是模型建议，已审数来自人工操作。每次保存更新 OUT/human.json。逐项完成后点完成复核并确认，锁定本批决定。

重新执行同一命令可恢复，刷新页面可核实已保存结果。空输入、文件缺失或批次改变需重新核实，使用新目录开始另一轮。中断产生 .partial 或 .lock 时先确认无活动写入，保留原目录核查，避免直接覆盖。独立模式仅记录操作，不改原标签或导出数据。接入方调用 Review 和 serve 时提供图像根、带唯一 ID 的行、输出目录和可序列化的输入快照。行字段包含 id、image、label、xyxy、decision、reason。decision 可取 keep、reject、unsure。

## 验收

用一张图片和一个矩形框检查显示、反向拖拽、保存、刷新和完成锁定。确认原 JSON 未变化且 human.json 中 action 为 revise，xyxy 按左上、右下排列。清洗导出由各端业务流程负责，独立模式不能据此删除原框。

## 静态界面版本发布

公共源在 release/templates/。未标注的行供两端复用，@@assistant 和 @@platform 各自持续到 @@end。只在构建时选择对应片段。模板按行解析，@@no-newline 用于保留末行无换行的旧文件。修改模板后构建新版本，提交前核对两端差异。web/ 为运行资源，业务接口和人工决定由各端自行维护。

在本目录用 Python 3.10 以上执行，OUT.zip 必须尚不存在。记录构建输出的 SHA-256，分发时同时提供 bundle.py 与校验值。仅安装可信来源包。安装前停止目标目录的编辑，保留旧包。以下命令默认预览，核对后追加 --apply。

    py -3 release/bundle.py build 1.0.1 OUT.zip
    py -3 release/bundle.py install OUT.zip assistant web SHA256
    py -3 release/bundle.py install OUT.zip platform PLATFORM_WEB SHA256

首次安装用空目录或与版本一致的目录。后续按 visual-version.json 验证本地文件，存在未合并改动时停止。回退用同一安装命令指定旧包及旧校验值。保留 web/.visual-history/ 以恢复原始换行。API 1 仅管理两套界面的本地静态资源，不覆盖服务配置、模型、标注或数据库。升级后验证对应角色界面和接口。发布工具及源模板不参与运行。
