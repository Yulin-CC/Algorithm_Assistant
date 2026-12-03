# 本机密钥（不进 git）

| 项 | 说明 |
| --- | --- |
| **放哪** | `workarea/.env`（首选）或仓库根 `.env` |
| **模板** | `workarea/.env.example` |
| **忽略** | 根目录 `.gitignore` 已挡 `.env`、`workarea/.env` |
| **谁读** | `server/util/local_env.py`；`import servers_io` 或跑 `server/util/*` 时自动加载 |
| **清单** | `server/config/local_env.json` 的 `groups`（变量名 + 用途） |

## 优先级

1. 命令行参数（如 `--api-key`）
2. 进程里已有的环境变量（`setx`、系统设置、当前 `$env:`）
3. `.env` 文件里的行（**不覆盖**上面已有变量）

## 目前已接线的 key

| 用途 | 变量名（任填一个即可） |
| --- | --- |
| Ultralytics VLM 出框 | `ULTRALYTICS_API_KEY`、`ULTRA_API_KEY` |

其它组（HF、ModelScope、GitHub/GitLab token）写在 `.env` 里即可，供 `huggingface-cli`、`modelscope`、`gh` 等工具读取；产线脚本以后需要时会按 `local_env.json` 同名变量取。

## 不放进 `.env` 的

| 项 | 放哪 |
| --- | --- |
| Git push 凭据 | `~/.git-credentials` + `git credential helper`（见 `skills/standard-git-repo` §4） |
| SSH 私钥 | 系统 `~/.ssh/`，不进仓库 |
| Qwen / GroundingPI / SAM 地址 | `server/config/vllm_server.json`、`sam.json`（无 key） |