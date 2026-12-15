# 环境与工作地图

1. 按 .cursor/rules/algorithm-assistant.mdc 和 workarea/README.md 初始化，只登记确认过的资源。地图命令在工作区根执行 py -3 -m engine.workspace_map list。
2. 仅检查用户指定范围，根目录下只列到数据集或仓库一级。保留已有键和偏好，路径用绝对路径，按主机区分。把可访问、缺失、未检查分别汇报。只把已确认位置写入地图。
3. 需要模型服务时先看 engine/server/README.md，按指定服务配置。没有地址就保留离线能力。仅对明确指定的服务做连通性验证，区分端口可用、模型加载和样例推理成功。
4. 搭环境时先找目标仓依赖锁和 engine/buildenv/ 下对应说明，隔离环境，记录解释器、版本、设备、复现命令和验证结果。未要求部署时不启动服务。
5. 刷新地图用 py -3 -m engine.workspace_map refresh local 或把 local 换成已授权的目标 IP。只对登记范围做只读核对。
