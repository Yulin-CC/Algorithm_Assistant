# 按模型误检复核漏标并生成 _m 弱标签

执行前核对本端[操作详解](annotation-gt_rectify-details.md) 的命令、模板和停点。缺失时先恢复本端操作详解。

1. 使用 engine/tools/1-DataEngine/0-Data-Organize/util/gt_rectify.py。固定模型版本、类别、图像范围和 IoU 阈值。先复制 GT 到隔离目录，确保索引指向副本。
2. 执行 dump --gt-dir 真值副本 --pre-dir 预测目录 --images 图像目录 --out 新复核目录。保留 index.json，人工将确认漏标的裁图从真误检移到假误检，疑难项单列。
3. 执行 apply --out 复核目录 --dry-run 核对待追加数量和目标。人审通过后对副本执行 apply，检查 _m 新增项与重复框。重跑先核对已追加记录，保护原始真值。

## 执行细节与验收

导出前各读一份 GT 和预测，类别不一致时用 --alias 指定 YAML 对照。默认 IoU 严格大于 0.30 计匹配，按实际脚本核实。回写只追加确认的矩形，类别为映射后的类名加 _m。用同目录 weak_label_report.py 对比前后结果，优先匹配强标签，弱标签未匹配不算漏检。


dump 的 --expand 默认 2.0，--iou 默认 0.30。先核对预测和 GT 的类别映射。保留复核目录以便回查。
