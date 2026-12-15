# Ultralytics VLM（Platform）

托管的 VLM1 出框服务。给图 + 类名列表，返回像素坐标的检测框。用途与 [GroundingPI](groundingpi.md) 同类：预标、补标定位；**不走 vLLM**，也**不能当 Qwen 识图后端**。

| 项 | 值 |
| --- | --- |
| 入口 | `POST https://api.ultralytics.com/v1/predict` |
| 模型 ID | `vlm-4b`（精度优先）、`vlm-2b`（更快） |
| 配置 | `config/ultralytics_platform.json` |
| 鉴权 | `Authorization: Bearer <API key>`；读环境变量 `ULTRALYTICS_API_KEY` 或 `ULTRA_API_KEY` |
| 默认 | 否 |

## 与 GroundingPI 的异同

| | GroundingPI | Ultralytics VLM |
| --- | --- | --- |
| 部署 | 自有 GPU + vLLM 8082 | Ultralytics 云端 |
| 请求 | OpenAI `chat/completions` + 图 base64 | `multipart/form-data`：`model`、`file`、`classes`（可重复字段） |
| 输出 | 文本里的 `<\|box_start\|>` 量化 token | JSON：`images[0].results[].box.{x1,y1,x2,y2}` |
| 置信度 | 无稳定 conf | 通常无 conf（与 Platform 文档一致） |
| 单图大小 | 受 vLLM / 模型限制 | **≤ 4.5 MB**（超限 413） |
| 类名 | 中英均可，仓里可挂 hint | 宜自然语言描述（`car` 可以；`cls_3` 不适合） |

分割仍归 [Triton SAM](triton-sam.md)。`detect_segment.py` 用 `--locate ultra` 只换**出框**一步；`segment` + 旧版 SAM 门控仍依赖 GroundingPI/Qwen 的 `chat_image`，默认 `gate=off`。

## 客户端

`util/ultralytics_vlm_client.py`：`UltralyticsVLMClient.locate(image, classes)` → 与 `gpi_boxes` 同行的 `label` / `box` 列表。

探活（需有效 key）：

```bash
py -3 server/util/ultralytics_vlm_client.py --probe
py -3 server/util/probe.py --service UltralyticsVLM --skip-sam
```

预标叶包试跑：

```bash
py -3 tools/1-DataEngine/2-Image-DetSeg/groundingpi/util/detect_segment.py image \
  --image C:\path\a.jpg --classes car --task detect --locate ultra
```

不要把 API key 写进 `server/config/*.json` 或提交 git。与 `.cursor/capabilities/engineering/git_repository/CAPABILITY.md` 一致：**.env 进忽略列表，模板用 `.env.example`**。

### 推荐放哪（本机可改、不进库）

1. 复制 `workarea/.env.example` → **`workarea/.env`**
2. 写一行：`ULTRALYTICS_API_KEY=你的key`（等号两边不要引号也可以；有空格时用引号）
3. 保存后直接跑脚本；**不用**每次 `setx`

备选：仓库根 **`.env`**（同样被 gitignore）。列表见 `config/ultralytics_platform.json` 的 `env_files`。

### 读取优先级

1. 命令行 `--api-key`
2. 已在进程里的环境变量（含 `setx`、Cursor 用户变量）
3. `workarea/.env`、根目录 `.env`（**不覆盖**已有环境变量）

变量名：`ULTRALYTICS_API_KEY` 或 `ULTRA_API_KEY`。

### 和别的「key / 凭据」对比

| 用途 | 怎么配 | 程序怎么读 |
| --- | --- | --- |
| Qwen / GroundingPI / SAM | 无 key；地址在 `vllm_server.json`、`sam.json` | `servers_io.load_servers_config()` |
| Git push | 平台 Token | 本机 `~/.git-credentials`（见 `standard-git_repo` §4） |
| Ultralytics VLM | `workarea/.env` 或环境变量 | `platform_io.load_env_files()` → `api_key_from_env()` |

## 现状

无自建进程、无 `ledger/runs.md` 台账。计费与额度以 Platform 账号为准；`vlm-4b` / `vlm-2b` 在限时免费期内不扣 credits（以 Platform 公告为准）。
