# 创建客户工单、整理需求或恢复项目票

1. 在 customer/ 查同任务。新票执行 py -3 assistant.py ticket 名称 "目标"，以命令返回目录为准。旧票保留原名，核对 require/require.md、todo.md 最后一条日志和实际产物。
2. 按[工单规范](../../../standards/assistant/ticket.md)在 require/require.md 记录输入范围、类别顺序、忽略项、输出格式、验收样例及未决项。项目票另记目标仓版本和实验位置。复用脚本从需求或配置取类名。
3. 预览放 draft/，临时脚本放 util/。只向 todo.md 按时间追加命令、输入输出、已验证步骤、计数、阻塞点和续跑位置。交接前逐项检查需求与产物。
