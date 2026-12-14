# WeVisOne-VL

视觉定位服务，给框、点，分割字段预留。不是识图默认后端。

| 项 | 值 |
| --- | --- |
| 端口 | `8083` |
| 对外模型名 | `wevisone-vl-4b` |
| 配置 | `config/vllm_server.json`（id `7`，name `WeVisOne-VL`） |
| 默认 | 否，不是识图后端 |
| GPU | 单卡。4B，一张 3090 足够 |
| 后端 | vLLM OpenAI 兼容 `/v1` |

## 1 请求必须带开关

坐标是 `<0>`…`<1000>` 量化 token（分母 **1000**，不要套 GroundingPI 的 `/999`）。请求里如果丢掉特殊 token，坐标就没了。

```json
{
  "skip_special_tokens": false,
  "spaces_between_special_tokens": false
}
```

仓里 `util/wevisone_vl_client.py` 已经带上。

## 2 返回形态

主路径是 `<ref>…</ref><box>…</box>` / `<point>`。缺目标时盒子里是 `None`，不当成框。点两个 token，框四个 token。兼容 GroundingPI 的 `<|object_ref_*|>`，但不是唯一解析路径。

chat 只出框和点。官方像素头要 `wevisone_vl` 包加载同目录 `mask_decoder.pt`，**不经** 本口 `/v1/chat/completions`。仓里的分割链路对齐 GroundingPI：WeVisOne 出框，Triton SAM `decode_box` 出多边形。

官方 TASK 口径：`detection` / `referring` / `point` / `count` / `ocr` / `segmentation`。

## 3 注意

- 不要拿它当识图默认，那是 Qwen 的活（`default: true` 仍是 Qwen3.8-27B）。
- 启动脚本与权重目录在工作地图 `workarea/link.md`，不写在这里。
- 与同机 8082 GroundingPI 分口，不要混用模型名。

## 4 现状

在哪台机器跑、PID、日志，看 `ledger/runs.md`。
