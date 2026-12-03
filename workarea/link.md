# 本机与服务器连接

这是唯一的连接说明。操作或切换服务器时读本文件。

本文件只放**地图**：主机在哪、目录怎么对应、每个服务的启动脚本在哪。**端口、模型名、请求方式不在这里**，看 `.cursor/server/`（索引 `server/README.md`）；程序读的地址在 `server/config/vllm_server.json` 和 `sam.json`。

主机、目录、服务地址都还没确认。没确认的地址不要沿用到别的机器。

本机 API token、下载凭据等：**`workarea/.env`**（模板 `workarea/.env.example`，说明 `workarea/secrets.md`）。不进 git。

Windows 不起 vLLM / SAM。新的服务在第 3 节加一行：启动脚本绝对路径和权重目录。按次脚本也写在第 3 节。服务是否在跑看 `server/ledger/runs.md`。

---

## 1 主机

| ID | SSH | 网络 | 确认 |
| --- | --- | --- | --- |
| | | | 待确认 |

脚本目录：待确认。

---

## 2 目录对应

| 类型 | 本地 | 服务器 | 确认 |
| --- | --- | --- | --- |
| Agent | | | 待确认 |
| Data | | | 待确认 |
| Project | | | 待确认 |

`data_root` 必须由用户给出，禁止猜测。

---

## 3 服务启动

本文件只记**这台机器怎么把服务起起来**：启动脚本绝对路径、权重目录。端口、模型名、请求方式看 `.cursor/server/`（索引在 `server/README.md`），程序读的地址在 `server/config/*.json`。

Windows 不起 vLLM / SAM。

| 服务 | 主机 | 启动脚本 | 权重目录 | 确认 |
| --- | --- | --- | --- | --- |
| | | | | 待确认 |

登录用户、conda 根、权重根、数据根可以不在同一个 home。改这里之前先读 `.cursor/server/env_building.md`。

按次脚本没有常驻端口，不写进 `server/config/` 两个 json。

| 能力 | 启动脚本 | 说明 | 确认 |
| --- | --- | --- | --- |
| | | | 待确认 |
