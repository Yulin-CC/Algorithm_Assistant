# 裁框、人审与回写

执行前核对本端[操作详解](annotation-box_relabel-details.md) 的命令、模板和停点。缺失时先恢复本端操作详解。

适用条件见 [工具约定](../../../.cursor/standards/assistant/tool.md)。工具为 [BoxCrop_cls.py](../1-DataEngine/0-Data-Organize/util/BoxCrop_cls.py)。Python 依赖 Pillow、tqdm，使用 YAML 时另需 PyYAML，无需 torch。

## 1 裁框

在新副本保存 images/ 与标注、类别表和原始快照。拒用残留 img_crop/ 或 labels_new/ 的旧目录。核对图像 stem、类别目录名与对象顺序。auto 优先有 JSON 的 jsons/，再找 labels/、detect/labels/。YOLO 只支持五列检测行。默认读取根下 classes.yaml，未提供类表时用数字 ID。

在助手仓根用 PowerShell，$sample 指向副本绝对路径。下例为 LabelMe，YOLO 时将格式改成 yolo，若指定类表在两次调用中均追加 --yaml 和同一文件路径。

```powershell
$tool = 'engine/tools/1-DataEngine/0-Data-Organize/util/BoxCrop_cls.py'
$format = 'labelme'
py -3 $tool --Path $sample --status crop --format $format --expand_ratio 1.5
```

## 2 人工停点

交付 img_crop/类别/{stem}_{序号:02d}.jpg。只移动裁图，禁止改名或改变源对象顺序。等待人工明确完成。LabelMe 新文件夹名会成为类名，YOLO 需能映射为有效 ID。

逐对象核销裁图。缺图或放到 _drop 等下划线目录会被工具丢弃，重复文件会取第一个命中项。出现意外缺失、重名或未知类时停止，先恢复或核实。确需删除时单列授权清单。裁图失败时另建副本，不在已分拣目录重复 crop。

## 3 回写与验收

人审和核销通过后，在相同会话运行以下命令。

```powershell
py -3 $tool --Path $sample --status update --format $format
```

LabelMe 原位重写副本 jsons/。YOLO 先写 labels_new/，随后替换根目录 labels/，即使输入来自 detect/labels/。工具不备份。对照快照逐对象检查数量、坐标、类别变化和授权删除项，抽查叠图。中断后从快照恢复新副本并沿用已核销的裁图，不对部分回写的标注重复 update。


已用隔离合成样本验证 LabelMe 和五列 YOLO 的改类、缺图与 _drop 行为。每种输入 3 个框，改类的 1 框坐标不变，缺图和 _drop 两框被丢弃。实际数据仍需核对类别表和完整性。
