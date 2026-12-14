---
name: tool-annotation
description: 裁框到类别目录，人工移动后回写 LabelMe 或 YOLO 类别时使用。
---

# 裁框到类别目录，人工移动后回写 LabelMe 或 YOLO 类别

1. 在 engine/tools/1-DataEngine/0-Data-Organize/util/ 使用 BoxCrop_cls.py。先复制 images/ 和 jsons/ 或 labels/ 到独立样本，保存类别表及原始标注快照。
2. 运行 BoxCrop_cls.py --Path 样本目录 --status crop --format yolo --yaml 类别文件，LabelMe 用 --format labelme 并省略 YAML。人工只移动 img_crop/ 下的裁图，保留文件名、原图与对象顺序。
3. 核对缺失、重复裁图和未知目录，确认人审完成后用同参数改为 --status update 在副本回写。比较对象数、坐标和类别差异，抽查叠图。原件更新另需授权。

## 执行细节与验收

自动识别 jsons/、labels/ 和 detect/labels/。多种格式并存时先核对指定真值，YOLO 类别顺序按 YAML 固定。交接列出裁图根、可移动的类别目录和禁止改名项。人审后逐个核销源图、对象序号和目标类别，重名或缺失项暂停回写。
