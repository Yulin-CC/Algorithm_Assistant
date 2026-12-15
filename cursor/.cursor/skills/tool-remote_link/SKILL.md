---
name: tool-remote-link
description: >-
  Operate local Windows against remote Ubuntu via SSH key / BatchMode.
  Default host is whatever workarea/link.md records, currently
  user@106.75.214.73. Use when 192.0.2.10, 操作服务器, vLLM,
  上传数据, local-remote transfer, or another SSH host.
---

# 跨机执行器

编排见 [传输卡](../../capabilities/infrastructure/remote_transfer/CAPABILITY.md)。本文件只保留 Cursor 独有入口：硬超时脚本和已探测主机。`link.md` 确认列仍是待确认时，下表不算用户已经点头。

| ID | SSH | 备注 |
|---|---|---|
| `192.0.2.10` | `user@192.0.2.10` | 默认 |
| `192.0.2.10` | `user@192.0.2.10` | 4x3090。不是默认 |
| `192.0.2.10` | `user@192.0.2.10` | 仅登录，不派日常任务 |

调用：`powershell -NoProfile -File .cursor/skills/tool-remote_link/util/rssh.ps1 -Cmd '<命令>'`。新主机先 BatchMode 探测，失败则停并请用户在本机装公钥，禁止代输密码。认证失败停止传输。
