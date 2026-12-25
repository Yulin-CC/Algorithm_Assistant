# 数据集整理与合并

```text
        多源图片、标注与已有划分
                  ↓
        逐源盘点，冻结验证集
                  ↓
        预览文件名与类别映射 ── 范围或冲突未确认 → 仅交付预览
                  ↓
        按目标格式选择转换工具
                  ↓
        分源小样检查 ───────── 不通过 → 修订映射后重跑
                  ↓
        按约定合并或分开交付，生成划分与清单
                  ↓
        核对图框配对、类别计数与训练集泄漏
                  ↓
        交付独立数据目录、映射与质检记录
```

执行前核对本端同目录[操作详解](DETAILS.md) 的命令、模板和停点。缺失时先恢复本端操作详解。

先明确交付目标和分支，交付结构查[格式示例](../../../.dsh/standards/dataset/general.md)。仅咨询格式时无需执行。

## 1 盘点和预览

核对各源目录、图片和标注数量、实例、空标、缺标、重复内容和现有划分。冻结验证集。按来源和相对路径生成文件与类别映射，多年份共用一份 names，先分源验证再合并。确认合并范围和改名意愿，未确定时只预览受影响项。

独立输出中按目标规范平铺，同名异图先解决冲突。选择改名时确认扩展名、项目名、日期及序号，默认模板 Train-[project_name]-[date]-xxxxx。同步配对文件、imagePath 和清单。源层级及中间文件保留。合规项跳过。

## 2 按目标选择节点

工具根为 [Data Organize util](../../tools/1-DataEngine/0-Data-Organize/util)。在助手仓根使用目标解释器先查脚本 --help。只在独立样本中验证，按实际环境选择设备。

| 输入或任务 | 节点与传递方式 |
|---|---|
| LabelMe、VOC、COCO | convert_json2txt.py、convert_xml2txt.py、convert_coco2txt.py 转 labels/。LabelMe 显式指定 --dataset、--json-dir、--txt-dir、--yaml、--task |
| 反向或联合标注 | convert_txt2json.py、convert_txt2xml.py 反转。merge_jsons_det_segm.py 合并检测与分割结果 |
| YOLO | 检测用 detect，多边形用 segment。split.py --layout yolo 生成划分，yolo_check_label.py 检查类别覆盖。names 从 0 连续，检查跳过的类别和形状。检测集另核对类别范围与归一化坐标 |
| 只有框但需要分割 | convert_labelme2coco.py 保留多类框，经已确认的掩码服务补 segmentation，再用 convert_coco2txt.py 转分割。无有效掩码单列，未经明确约定不用矩形代替真掩码 |
| CD 校验 | 检查同名双时相，配准取重叠区域并同步切片到新 A/、B/。核对尺寸和配对，不替换原图 |
| CD 训练 | 对已配准图用 convert_json2mask.py 将 polygon 转二值 PNG，空 shapes 对应全零。按场景分组，split.py --layout cd 后复查组间泄漏 |
| YOLOE 开集 | 旧 jsons-GD/ 仅在确认来源后映射到副本 jsons-GD_yoloe/。convert_json2coco.py 合并逐图标注，description_en 来源另核对 convert_geoai2coco.py。校验 caption、字符区间和掩码后，grounding_generate_cache.py 读取 train_segm.json 生成缓存 |
| 弱标签复核 | 由 [弱标签复核卡](../../tools/references/annotation-gt_rectify.md)处理，独立于常规转换 |

DSH 在 engine/tools/1-DataEngine/0-Data-Organize/util/ 提供 cd_register.py 和 cd_image_tiling.py，未附 generate_sam_masks.py。需要配准、切片或补掩码时先核实可用后端与输出，不假设存在同名命令。缺依赖只暂停对应分支。已有完整配对或掩码可直接核验。

## 3 YOLOE 验证集

明确开集短语或闭集类名。多集未确定是否合并时暂停写盘。分开交付各自的 JSON 与 YAML，单验证入口明确选用哪份。合并时统一 names、重排 ID、解决重名并生成一份清单。

开集按 caption 的 tokens_positive 取短语，合并同图多句并按同短语和约定的框相似度去重。闭集按既定类表。同步生成分割 labels/、val.txt、annotations/lvis_v1_val.json 和 YAML。核对零基类别与一基 category_id、整数 image_id、文件名和实例对应关系。与训练集重叠时从新训练清单排除，再重建训练 JSON 和缓存。

## 4 核验与恢复

逐源对账图片、实例、类别、缺失、去重和隔离项，保留映射、划分种子和叠图。仅复用输入、配置和计数一致的完结阶段。中断后从最近已验收的映射重跑到新目录。当前已核对入口和工具存在性，未实跑全部格式转换。
