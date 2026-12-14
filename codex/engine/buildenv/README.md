# 本机工具环境

在助手根目录创建独立环境。仅使用工单、地图和框检查时可跳过。

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r engine/requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

使用该环境时，将文档中的 py -3 换成 .\.venv\Scripts\python.exe。LabelMe 转换需要 PyYAML 和 tqdm，图像处理还会用到 NumPy、OpenCV 和 Pillow。Triton SAM 另需 tritonclient[grpc]，YOLO 和 SAM3 脚本依赖匹配的 ultralytics 与模型环境。

训练按目标仓的依赖锁、设备和驱动准备独立环境。每个已验证的仓可另建一份说明，记录源码版本、安装命令、数据布局、最小验证命令与成功判据。机器路径和设备分配留在本地地图。
