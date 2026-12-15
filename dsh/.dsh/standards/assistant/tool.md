# 独立工具约定

入口须明确工作目录、解释器、依赖、输入输出、覆盖范围、空结果、错误与可恢复条件。样例与全量产物分离。

## DetSeg 落盘（四后端同形）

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


## 人工改类

人工改类用对象顺序与 stem 定位，纯改类交付必须保持坐标、对象顺序和总数，类别变化可追溯到移动记录。
