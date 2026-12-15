# YOLOE 开集训练

## 文件夹结构

  ```
  ├── dataset
  │   ├── images/                  # ⭐ 图像[.jpg]/[.png]
  │   │   ├── `xxx.jpg`
  │   │   └── ...
  │   ├── jsons-GD_yoloe/          # ⭐ 每图一条 YOLOE grounding JSON
  │   │   ├── `xxx.json`
  │   │   └── ...
  │   ├── `train_segm.json`        # ⭐ 合并结果（YOLOE 读死这个文件名）
  │   └── `train_segm.cache`       # ⭐ 训练缓存（YOLOE 读死这个文件名）
  ```

  - **注意**：训练 yaml（`data/0-Grounding.yaml`）只需 `img_path`（指向 `images/`）；YOLOE 在数据集根目录固定读 `train_segm.json` / `train_segm.cache`。不要再写 `json_file`。新模型不要往这两个文件里写。
  - **注意**：人工 LabelMe 仍可留在 `jsons/`。那是中间格式，合入前须变成带 `caption` / `tokens_positive` 的 `jsons-GD_yoloe/`。

## 验收

训练加载最少需要 images/、train_segm.json 和 train_segm.cache。交付逐图源标注时还需 jsons-GD_yoloe/。
- `images/` 与 `jsons-GD_yoloe/` 的 **数量** 和 **basename** 一致
- `train_segm.json` 中 `images[].file_name` 对应 `images/` 实际文件
- 标注短语来自 `caption[tokens_positive]`

## 数据结构示例

  - **images/**：图像为 `.jpg` / `.png`。

  - **`train_segm.json`**

  ```json
    {
      "info": [],
      "licenses": [],
      "categories": [{"id": 1, "name": "object", "supercategory": "object"}],
      "images": [
        {
          "id": 0,
          "file_name": "3359636318.jpg",
          "height": "334",
          "width": "500",
          "original_img_id": 3359636318,
          "sentence_id": 0,
          "caption": "Two people are talking outside of the video game shop ...",
          "tokens_negative": [[0, 91]],
          "tokens_positive_eval": [[[0, 10]], [[34, 53]], ...],
          "dataset_name": "flickr"
        }
      ],
      "annotations": [
        {
          "id": 0,
          "image_id": 0,
          "category_id": 1,
          "bbox": [144.0, 166.0, 64.0, 168.0],
          "segmentation": [[163.0, 168.0, ...]],
          "tokens_positive": [[0, 10]],
          "iscrowd": 0,
          "area": 10752.0
        }
      ]
    }
  ```

  - **jsons-GD_yoloe/xxx.json**（按物理图拆分，每图多条 caption）

  ```json
    {
      "info": [],
      "categories": [{"id": 1, "name": "object", "supercategory": "object"}],
      "images": [
        {
          "id": 0,
          "file_name": "1000092795.jpg",
          "height": "500",
          "width": "333",
          "original_img_id": 1000092795,
          "sentence_id": 0,
          "caption": "Two young guys with shaggy hair look at their hands ...",
          "tokens_negative": [[0, 83]],
          "tokens_positive_eval": [[[0, 14]], [[20, 31]], ...],
          "dataset_name": "flickr"
        }
      ],
      "annotations": [
        {
          "id": 0,
          "image_id": 0,
          "category_id": 1,
          "bbox": [180.0, 125.0, 26.0, 31.0],
          "segmentation": [[192.0, 124.0, ...]],
          "tokens_positive": [[20, 31]],
          "iscrowd": 0,
          "area": 806.0
        }
      ]
    }
  ```

  - **注意**：`images[].id` 按 caption 条目编号（如 Flickr 每图 5 句 → 5 条 image 记录）。
