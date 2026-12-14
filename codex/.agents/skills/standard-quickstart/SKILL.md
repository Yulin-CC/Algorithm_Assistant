---
name: standard-quickstart
description: 生成 0-QuickStart 训练、预测和评测启动脚本时使用。
---

# 生成 0-QuickStart 训练、预测和评测启动脚本

1. 按实际支持的功能创建 0-train.sh、1-predict.sh、2-eval.sh，对应 scripts/train.py、inference.py、eval.py。优先复用原生 CLI，共享处理与可视化放 utils/。
2. 脚本按自身位置解析仓根。顶部集中列出数据、配置、权重、设备和输出变量，区分默认值与用户覆盖项。引用路径加引号，透传参数并保留错误退出码。
3. 在匹配终端做语法检查，从不同工作目录验证帮助和路径。预测小样检查保存结果，未要求训练时只检查参数。

先读下方对应入口模板。新建 Python 入口同时执行 standard-create-script。沿用已有文件名，示例的 defual.yaml 是旧拼写，已有 default.yaml 时统一引用实际文件。示例参数、模型和环境只展示格式，按目标仓替换。

执行前读[对应格式和完整示例](references/formats.md)，只选本次涉及的部分。
