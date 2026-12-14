# 视觉多模态推理

开集多模态可视化页：上传图 + 文本提示 → 框 / 掩膜。物理目录在 106 / 192 的 `0-vllm/3-review_server`（与 `2-vllm` 并列），不是 YOLOE 仓内源码树。工作区 `0-Agent-demo/`，操作卡 `0-Agent-demo/SKILL.md`。

| 项 | 值 |
| --- | --- |
| 入口 | 浏览器 `http://<host>:8088` |
| 端口 | `8088` |
| 对外名 | 视觉多模态推理 |
| GPU | 106 默认 `cuda:0`；192 默认 `cuda:2` |
| 环境 | conda `yoloe` |
| 默认 | 否 |

## 1 后端

页上模型下拉按仓内 `config/config.json` 的 `models[].backend`。三种读法（API Key / vLLM / 本地脚本）、起服、连新服务、YOLOE 部署写在该仓 **`ENV.md`**（GitHub `VLReview`）。

| backend | 说明 |
| --- | --- |
| `yoloe_local` | 本机 YOLOE 权重（review `weights/`，训练 `best.pt` 软链 YOLOE `runs/`） |
| `ultralytics` | 云端 Ultralytics VLM（与 [ultralytics-vlm.md](ultralytics-vlm.md) 同类，key 在 review `config/.env`） |
| `vllm_openai` | GroundingPI / WeVisOne 等同协议口，约定见 [groundingpi.md](groundingpi.md)、[wevisone-vl.md](wevisone-vl.md) |

WeVisOne-VL 在 192 的 `config/config.json` 可开（8083）；106 按本机配置。默认页面以后端顺序为准。

可选 SAM refine 读本仓 `config/config.json` 的 `sam.url`（192 现用 `192.0.2.11:9001`；不要默认 106 的 6621）。服务自己不起 SAM、也不起 8081 / 8082 的 vLLM。

切图：工具栏上一张 / 下一张，或键盘 **A / D**（左右方向键同样有效）。

## 2 探活

```bash
curl -sS http://127.0.0.1:8088/api/config
```

应看到 `models` 里至少有 `yoloe_local` / `ultralytics` / `vllm_openai`。只看 `ss` `:8088` 不够，还要进程 cwd 在 `0-vllm/3-review_server`。

## 3 现状

2026-12-08：两端 8088 已按 `0-QuickStart/0-start.sh` 起来。勿动 8081 的 Qwen。192 SAM 走 `192.0.2.11:9001`。
