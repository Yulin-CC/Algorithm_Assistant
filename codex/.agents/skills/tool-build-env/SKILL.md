---
name: tool-build-env
description: 按目标仓依赖搭建隔离 Python 环境并验证 GPU 或 CPU时使用。
---

# 按目标仓依赖搭建隔离 Python 环境并验证 GPU 或 CPU

1. 先读目标仓锁文件与 engine/buildenv/README.md，核对系统、Python、驱动和设备。区分驱动支持版本、编译工具链与框架运行时。
2. 优先复用指定环境。新建时按仓库约定用 uv，同步锁文件或按依赖清单安装。已有 conda 项目沿用其配置，也可在独立 venv 中用 python -m pip。避免修改系统环境。
3. 检查解释器实际位置、依赖冲突和关键导入。GPU 任务在指定设备验证最小张量运算。记录环境位置、版本、复现命令和未验证能力。

## 执行细节与验收

记录 NEED_TORCH、PKGS、环境名和验收 import。先用目标环境的 Python 检查版本与设备。需要 torch 时按目标锁定版本与硬件安装匹配构建，再装业务包，复查依赖解析没有替换该构建。用同一个解释器执行 pip check 或对应的 uv pip check、导入与设备运算。交付绝对解释器路径、包版本、可用设备和失败日志。
