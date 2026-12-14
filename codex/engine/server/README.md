# 配置模型服务

配置文件放在本地 engine/server/config/，只填写已获准使用的服务。地址与模型名从实际部署获取，下面的占位值需要替换。

`vllm_server.json` 供兼容接口使用。多个服务使用不同 id，指定一个默认项。未标记默认时客户端会选择第一项。

```json
{"services":[{"id":"qwen","name":"Qwen","base_url":"http://HOST:PORT/v1","model":"MODEL","default":true}]}
```

`sam.json` 使用 Triton 的 gRPC 地址和实际模型名。

```json
{"url":"HOST:PORT","encoder":"sam_vit_h_encoder","decoder":"sam_vit_h_decoder"}
```

按需分别运行以下命令。第一条只检查指定服务的 /models 响应，第二条只检查 SAM 端口。通过后仍需单独验证模型推理。

```powershell
py -3 engine/server/util/probe.py --service qwen
py -3 engine/server/util/probe.py --sam
```

需要环境变量时使用进程环境或 workarea/.env。不要在 URL、版本库、运行日志或工单中写入密钥。
