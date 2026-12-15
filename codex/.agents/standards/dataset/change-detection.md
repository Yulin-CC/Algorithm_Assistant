# 变化检测

## 校验规范

校验交付同名同尺寸的双时相切片。

```
  ├── dataset
  │   ├── A/                   # ⭐ 时相 A 子图
  │   └── B/                   # ⭐ 时相 B 子图（与 A 同名成对）
  ```

## 训练规范

  **文件夹结构**：

  ```
  ├── dataset
  │   ├── A/                   # ⭐ 时相 A[.jpg]/[.png]
  │   ├── B/                   # ⭐ 时相 B（与 A 同名）
  │   ├── label/               # ⭐ 变化 mask[.png]
  │   ├── json/                # 标注中间产物（可选）
  │   ├── `train.txt`          # ⭐
  │   └── `val.txt`            # ⭐
  ```

- 最终：`A/`、`B/`、`label/` basename 一致（label 为 `.png`）；划分列表中文件名三处均有对应 → ✅。

  **数据结构要点**：

  - **label/**：二值灰度，`0`=背景，`255`=变化。
  - **json/**：Labelme polygon；`imageHeight` / `imageWidth` / `shapes` 即可；`change_detection` 等扩展字段可选。
  - **train.txt | val.txt**：每行一个文件名（以 `A/` 侧为准，如 `xxx.jpg`）。
