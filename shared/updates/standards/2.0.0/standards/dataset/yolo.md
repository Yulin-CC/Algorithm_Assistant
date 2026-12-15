# YOLO 检测与分割

## 文件夹结构

  ⭐ 为必须存在的项。

  ```
  ├── dataset
  │   ├── annotations/       # 标签[.xml]
  │   │   ├── `xxx.xml`
  │   │   └── ...
  │   ├── images/            # ⭐ 图像[.jpg]/[.png]
  │   │   ├── `xxx.jpg`
  │   │   └── ...
  │   ├── jsons/             # 标签[.json] 标注软件产生
  │   │   ├── `xxx.json`
  │   │   └── ...
  │   ├── labels/            # ⭐ 标签[.txt]
  │   │   ├── `xxx.txt`
  │   │   └── ...
  │   ├── `train.txt`        # ⭐ 训练读取文件
  │   └── `val.txt`          # ⭐ 验证读取文件
  ```

## 验收

检测为五列，分割使用归一化多边形。两类任务分别验收。
- `images/` 与 `labels/` 的 **数量** 和 **basename** 一致
- `train.txt` / `val.txt` 中路径均有对应图像和标签

## 数据结构示例

  - **images/**：图像为 `.jpg` / `.png`。

  - **annotations/xxx.xml**

  ```xml
    <annotation>
    <folder>DATA</folder>
    <filename>Train-Fall_elevator01-2509-0009.jpg</filename>
    <size>
       <width>1920</width>
       <height>1080</height>
       <depth>3</depth>
    </size>
    <object>
       <name>fall</name>
       <bndbox>
          <xmin>700</xmin><ymin>402</ymin>
          <xmax>898</xmax><ymax>744</ymax>
       </bndbox>
    </object>
    </annotation>
  ```

  - **jsons/xxx.json**（Labelme）

  ```json
    {
      "version": "0.1.4",
      "shapes": [
        {
          "label": "person",
          "points": [[112.0, 73.0], [175.0, 73.0], [175.0, 187.0], [112.0, 187.0]],
          "shape_type": "rectangle"
        },
        {
          "label": "person",
          "points": [[124.0, 73.0], [121.0, 75.0], ...],
          "shape_type": "polygon"
        }
      ],
      "imagePath": "..\\images\\Public_VOC_0016.jpg",
      "imageHeight": 333,
      "imageWidth": 500
    }
  ```

  - **labels/xxx.txt**

  ```markdown
    # detect
    25 0.475759 0.414523 0.951518 0.672422

    # segment
    0 0.381688 0.589417 0.341203 0.585667 0.316719 0.581896 ...
  ```

  - **train.txt | val.txt**

  ```markdown
    ./images/000000182611.jpg
    ./images/000000182612.jpg
    ...
  ```
