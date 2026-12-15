# 为 DataEngine 作业选择整理、分类、检测或分割后端

1. 从 engine/tools/1-DataEngine/ 分流。转换与划分用 0-Data-Organize/util/，按 vision-data 核对格式。整图分类用 1-Image-Classify/qwen。
2. 框或掩码任务检查 2-Image-DetSeg/ 下 groundingpi、sam3、wevisone、yolo26 的入口，根据提示类型、权重和实际支持的输出选后端。不要用矩形冒充分割结果。
3. 按[独立试跑卡](../leaf_run/WORKFLOW.md)试跑。核对逐图结果、空预测、失败与跳过项，再汇总类别计数、路径和重试清单。

## 后端选择

先核对 data_root、类别顺序、提示形式、框或掩码、允许使用的服务和落盘根。纯文件整理不启动模型。整图语义分类优先核对 Qwen。文字定位检查 GroundingPI，提示分割检查 SAM3，已有检测权重检查 YOLO26，视觉样例提示检查 WeVisionE。以入口实际参数和可用模型为准。先验证指定服务与模型匹配，禁止擅自切换外部服务。

交接记录后端、选择依据、样本数、耗时、失败路径和预计全量规模。框转掩码另存结果，核对实例对应关系。


## 入口与交接

分类核对 qwen/util/classify.py，YOLO26 和 SAM3 核对各自 util/batch_prelabel_json.py，GroundingPI 核对 util/detect_segment.py。服务型任务先按 engine/server/README.md 用 probe.py 检查指定服务，再以小样验证。记录原始输出、异常和计数，需定档时转 [SmartImage](../smart_image/WORKFLOW.md)。只用工单 todo.md 记录恢复入口。
