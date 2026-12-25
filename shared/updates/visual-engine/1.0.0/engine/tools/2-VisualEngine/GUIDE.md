# VisualEngine 本机矩形框审阅

Python 3.10 以上和 Pillow，使用桌面浏览器。无需外部平台、模型或 GPU。在助手根运行，替换下面的路径。输入是 images/ 和 jsons-bbox/ 下同名的图像和 LabelMe 文件。支持 jpg、jpeg、png、bmp、webp 和 rectangle，图像坐标以文件像素为准。

```powershell
py -3 engine/tools/2-VisualEngine/visual_engine.py --help
py -3 engine/tools/2-VisualEngine/visual_engine.py --dataset DATA --output OUT
```

OUT 为数据集之外的独立目录。只在本机随机端口提供单批次服务，默认打开浏览器。加 --no-browser 可自行打开终端输出的地址。Ctrl+C 停止。在本机可信环境使用，服务运行期间本机其他进程也可访问。预览按图读取，不要在审阅中修改输入。

## 操作

按建议筛选，用上一条、下一条逐项检查。保留表示接受类别，改框后需在图上拖拽并保存。改框也确认该目标类别。只有清洗流程传入的误检候选可剔除。侧栏前三个计数是模型建议，已审数来自人工操作。每次保存更新 OUT/human.json。逐项完成后点完成复核并确认，锁定本批决定。

重新执行同一命令可恢复，刷新页面可核实已保存结果。空输入、文件缺失或批次改变需重新核实，使用新目录开始另一轮。中断产生 .partial 或 .lock 时先确认无活动写入，保留原目录核查，避免直接覆盖。独立模式仅记录操作，不改原标签或导出数据。接入方调用 Review 和 serve 时提供图像根、带唯一 ID 的行、输出目录和可序列化的输入快照。行字段包含 id、image、label、xyxy、decision、reason。decision 可取 keep、reject、unsure。

## 验收

用一张图片和一个矩形框检查显示、反向拖拽、保存、刷新和完成锁定。确认原 JSON 未变化且 human.json 中 action 为 revise，xyxy 按左上、右下排列。清洗导出由各端业务流程负责，独立模式不能据此删除原框。
