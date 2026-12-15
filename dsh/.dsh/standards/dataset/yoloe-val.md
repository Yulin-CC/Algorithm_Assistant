# YOLOE 验证集

开集验证集：DataLoader 读 YOLO `labels/`，官方 AP 读 LVIS JSON。`is_lvis` 是评测协议开关，不是公开 LVIS 数据集。

## 文件夹结构

  ```
  ├── dataset
  │   ├── images/                         # ⭐ 图像[.jpg]/[.png]，平铺
  │   ├── labels/                         # ⭐ YOLO segment txt（与图像同 basename）
  │   ├── jsons-GD_yoloe/                 # 开集源（caption + tokens_positive；可保留）
  │   ├── annotations/
  │   │   └── `lvis_v1_val.json`          # ⭐ 官方评测 GT（文件名写死）
  │   └── `val.txt`                       # ⭐ ./images/xxx.jpg，覆盖全部 val 图
  ```

  配套 yaml（如 `data/val-yolo_dataset/*.yaml`）：`path` 指向本根目录；`val: val.txt`；`names` 与 label class id 对齐（0-based）。

## 验收

训练集与验证集同名或重复图像不得交叉。LVIS 的 category_id 等于零基 cls_id 加一，整数 image_id 与文件名可互查。
- `images/` 与 `labels/` 数量、basename 一致；`val.txt` 路径均可解析
- yaml `names` 条数 = 独特短语数；label 中 `cls_id` 均落在 `0 .. nc-1`
- `lvis_v1_val.json`：`images[].file_name` 对得上 `images/`；`category_id` 从 1 起

## 数据结构要点

  - **labels/xxx.txt**（segment，归一化）：`cls x1 y1 x2 y2 ...`；`cls` 与 yaml `names` 同序。
  - **val.txt**：`./images/example-0001.jpg`
  - **`lvis_v1_val.json`**：`categories` / `images` / `annotations`；`bbox` 为 xywh 像素；`segmentation` 为绝对坐标 polygon；`categories[].frequency` 按本集出现次数标 `r`/`c`/`f`（供 APr/APc/APf）。
  - **注意**：训练 yaml 开 `is_lvis: true` 后，进图靠 `labels/`，最终 AP 靠本 JSON。改标注须两边一起更新。
