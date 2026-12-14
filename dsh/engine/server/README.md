# 🛰️ 服务

本目录放两样东西：**服务本身**（端口、模型名、请求方式）、**客户端**（脚本读的配置与调用代码）。

装法不在本目录，在 `engine/buildenv/0-VLM/`。启动脚本也不在这里。哪台机器用哪个脚本起、权重放哪个目录，写在工作地图的 `workarea/link.md`。

- [1 服务](#1-服务)
- [2 边界](#2-边界)
- [3 探活](#3-探活)
- [4 目录](#4-目录)

---

## 1 服务

| 服务 | 端口 | 对外模型名 | 客户端配置 | 影响哪一块 |
| --- | --- | --- | --- | --- |
| [Qwen VLM](services/qwen.md) | 8081 | `qwen3.8-27b`（默认）、`qwen3.6-35b-a3b`、`qwen4-35b-a3b` | `config/vllm_server.json` | 识图、分类、定档后的描述 |
| [GroundingPI](services/groundingpi.md) | 8082 | `groundingpi` | `config/vllm_server.json` | 预标默认后端、补标定位 |
| [WeVisOne-VL](services/wevisone-vl.md) | 8083 | `wevisone-vl-4b` | `config/vllm_server.json` | 检测/分割可选后端、OCR/点/指代；**不是 default**；请求须 `skip_special_tokens=false` |
| [Ultralytics VLM](services/ultralytics-vlm.md) | HTTPS | `vlm-4b` / `vlm-2b` | `config/ultralytics_platform.json` | 云端托管出框（类 GroundingPI，要 API key） |
| [Triton SAM](services/triton-sam.md) | 6621 (gRPC) | `sam_vit_h_encoder` / `sam_vit_h_decoder` | `config/sam.json` | 分割补边、变化检测报点加 SAM |
| [视觉多模态推理](services/review-platform.md) | 8088 | 页标题「视觉多模态推理」 | review `config/config.json`（不进本目录 json） | 上传图 + 文本出框；后端 YOLOE 本地 / Ultralytics / GroundingPI |

默认识图模型是 Qwen3.8-27B，即 `vllm_server.json` 里 `default: true` 那条。GroundingPI 与 WeVisOne-VL 都不是默认。

GroundingPI 有两个入口：`GroundingPI`（`192.0.2.10:8082`，优先）和 `GroundingPI-106`（`192.0.2.10:8082`，备用）。同名服务不同主机，详见 [services/groundingpi.md](services/groundingpi.md) §0。

## 2 边界

一句话：**服务怎么装归 `engine/buildenv/`，服务本身归这里，启动脚本归地图。**

| 位置 | 写什么 | 不写什么 |
| --- | --- | --- |
| `engine/buildenv/0-VLM/vllm.md` | vLLM 装法与版本约束、Qwen / GroundingPI 的权重来源与启动参数 | 端口、在跑状态、启动脚本路径 |
| `engine/buildenv/0-VLM/triton-sam.md` | Triton 镜像、ONNX 权重、起容器 | 端口、在跑状态、启动脚本路径 |
| `workarea/link.md` | 主机、目录对应、每个服务的启动脚本绝对路径与权重目录 | 端口、URL、模型名 |
| `services/*.md` | 端口、模型名、GPU 需求、请求注意点、当前状态 | 启动脚本、权重路径、安装步骤 |
| `config/*.json` | 程序读的地址，唯一权威 | — |
| `ledger/runs.md` | 谁何时起了哪个服务、PID、日志、何时停 | 搭建方法、端口定义 |

同一套服务换一台机器：`services/` 一个字都不用改，只改 `link.md` 里的脚本路径；如果端口也变了，改 `config/` 里的地址。装法在两个蓝图里，与机器无关，换机器也不动。

## 3 探活

在 `engine/` 下跑：

```bash
py -3 util/probe.py              # vLLM 全表 + SAM
py -3 util/probe.py --skip-sam   # 只探 vLLM
py -3 util/probe.py --service GroundingPI --skip-sam
```

`PASS` 表示默认服务与 SAM 都通。目标不通时会列出其它可达条目，供你决定要不要换。

## 4 目录

```
server/
├── README.md          # 本文件
├── services/          # 一服务一篇：端口、模型名、注意点、现状
├── config/            # vllm_server.json、local_env.json、ultralytics_platform.json、sam.json
├── util/              # 客户端与探活
│   ├── probe.py
│   ├── servers_io.py
│   ├── vllm_client.py
│   ├── groundingpi_client.py
│   ├── wevisone_vl_client.py
│   ├── ultralytics_vlm_client.py
│   ├── local_env.py
│   ├── platform_io.py
│   ├── sam_client.py
│   └── common.py
└── ledger/
    └── runs.md        # 起停台账
```

装法不在本目录，在 `engine/buildenv/0-VLM/`：`vllm.md`（Qwen / GroundingPI）、`triton-sam.md`（Triton）。视觉多模态推理的迁址与软链见 `engine/buildenv/0-VLM/yoloe.md`。

## 5 加一个服务

1. `services/<name>.md` 写清端口、模型名、GPU 需求、请求注意点。
2. `config/vllm_server.json` 加一条（vLLM 系）或改 `sam.json`（Triton 系）。
3. `workarea/link.md` 记这台机器的启动脚本与权重目录。
4. `engine/buildenv/0-VLM/` 补一份装法蓝图：vLLM 系并进 `vllm.md`，其它后端另开一份。
5. 本文件第 1 节加一行。
