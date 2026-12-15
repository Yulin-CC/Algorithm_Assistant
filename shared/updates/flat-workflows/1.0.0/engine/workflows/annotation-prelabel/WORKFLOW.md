# 预标注与视觉复核

仅判断已有 pseudo 框类别时读取[伪标签审核](../annotation-pseudo_label_verify/WORKFLOW.md)，不走定位分级。其他任务按下列规则选择。

1. 固定类别、正反例、框或掩膜标准。按用户许可选择本地模型或已配置的服务。没有可用模型时仍可整理待处理清单或人工查看用户提供的样图。
2. 从 engine/tools/1-DataEngine/ 选 1-Image-Classify/qwen 或 2-Image-DetSeg 下对应后端。GroundingPI 检测入口为 groundingpi/util/detect_segment.py。先查看脚本和依赖，核实服务地址、输出路径及断点策略。
3. 选覆盖正例、空图、小目标、遮挡的样本，写独立的 jsons-det-pre 或 jsons-seg-pre，生成叠图。给出样例并按约定确认后再批量跑。记录失败项，续跑时检查已有文件完整性。
4. 需要质量分级时，engine/tools/0-General/0-SmartImage/qwen/util/ 下 label_grade.py 做质量分级，label_miss.py 查遗漏，overlay.py 做叠图。保留原始标签、修订候选及来源，分别统计 fit、adjust、wrong 和未判定。
