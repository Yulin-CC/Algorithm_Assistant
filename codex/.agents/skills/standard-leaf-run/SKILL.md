---
name: standard-leaf-run
description: 独立试跑 engine/tools 工具、验证批处理和断点续跑时使用。
---

# 独立试跑 engine/tools 工具、验证批处理和断点续跑

1. 读工具所在目录说明和参数解析，核实解释器、输入层级、默认服务、缓存及覆盖行为。用明确路径执行帮助检查，缺依赖时参考 tool-build-env。
2. 在 .tmp/ 独立副本试正常、空结果和异常样例。检测分割按图保存预测、可视化和错误索引，核对坐标、类别和掩码尺寸。
3. 放量前估算空间。续跑核对输入清单、参数和模型版本，只跳过验证完整的输出。核销成功、空结果、失败、跳过项，回写原件需明确授权。

## 3 DetSeg 落盘（四后端同形）

  相对 `data_root`。`<slug>` = `yolo26` | `sam3` | `groundingpi` | `wevisone`。

    ```text
    images/
    draft/detseg-<slug>/cache/sample/
      vis/…/{stem}.jpg
      jsons/{stem}.json
    jsons-det-pre/{stem}.json        # run + detect：rectangle
    jsons-seg-pre/{stem}.json    # run + segment：polygon
    ```

  sample 不写全量目录。`imagePath` 由脚本按 json 位置相对到原图。detect → `jsons-det-pre/`；segment → `jsons-seg-pre/`。
