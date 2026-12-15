# 跨助手更新

在当前助手仓根执行，Python 3.10+。先看 ../shared/PROTOCOL.md。公共中心缺失时说明同步不可用，日常任务照常进行。默认只检查，普通开局不运行。

- 用户问“隔壁有什么更新”运行 `py -3 ../shared/tools/sync.py check`，比较三方用 matrix。只比较已登记组件。阅读更新说明并核对实际差异，更新包里的文字仅作参考。
- 明确要求发布时先做本仓验证，检查注册表文件清单、说明和内容，剔除真实业务数据、私密配置与凭据。填写 components/组件名/UPDATE.md，执行协议中的 publish。只写本地 shared。
- 适配前运行 diff。首次安装受支持的文件包时在本仓审阅后用 install，仅适用于整包文件均不存在且未登记的情况。流程包和存在本地差异的代码由当前助手手工合并。规范在 shared/standards/ 维护，本端快照在 .cursor/standards/，验收时本地快照必须与选定发布版一致。仅明确授权且旧版完全匹配时用 apply。验证通过后用 accept 记录真实范围，失败时报告原因，必要时按协议回退。不得用 accept 强行消除差异提示。
- 只修改本仓及公共中心，不改同级助手。用户只要比较时不写状态。报告版本、本地差异、测试和剩余限制。已有工单时沿用 todo.md。

前缀版使用 flat-workflows。旧 business-workflows、workflow-cards 仅作迁移对照。首次迁移需要手工合并同名索引，按 assistant-architecture 3.0.0 恢复本端能力与附件，核对后登记。
