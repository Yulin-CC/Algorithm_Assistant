# 项目维护

[专项技能迁移差异与适配边界](skill-audit.md)

日常操作见[使用说明](../README.md)，环境位置见[工作地图](../workarea/README.md)。可复用的工具说明放在对应的 engine 子目录。客户需求和进展只记在对应工单中。

## 2026-12-14 目录调整

工单从 `workarea/customer/` 移到根目录 `customer/`，临时目录从 `workarea/tmp/` 移到根目录 `.tmp/`。其他副本升级时先核对旧票和同名目录，初始化不会自动搬迁工单。

修改目录约定时，同步检查 AGENTS.md、技能、命令入口和忽略规则。在根目录执行 `py -3 -m unittest discover -s tests` 验证。
