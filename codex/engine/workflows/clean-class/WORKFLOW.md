# 已有伪框的类别清洗

只判断目标与给定类名是否相符。位置精度、漏标和新目标检测均不在本次范围。输入为 LabelMe 矩形框，清单每行相对于数据根，例如 2026/images/a.jpg，对应 2026/jsons-bbox/a.json。仅 description 严格等于 pseudo 的框入选。先检查实际标记，遇到 describe、pesudo 等拼法先核实，避免混用。冻结验证集，单独准备训练清单。

## 从抽样到交付

使用 engine/requirements.txt 中的 Pillow 与 PyYAML。复制 [配置模板](config.yaml) 到票内，按数据集填写独立输出目录、批准的服务 /v1 地址、实际模型 ID 和可选的类别定义。配置不含凭据。先确认[提示词](prompt.md)与类表，试跑命令在本目录执行。仅 scan 不向服务发送图像。

```bash
python run.py /ticket/config.yaml scan
python run.py /ticket/config.yaml review --allow-send --limit 20
# 人工抽查红框指向、理由、正反例及遮挡样本，确认后再跑剩余目标
python run.py /ticket/config.yaml review --allow-send
# 独立复核误检，将批准删除的 reject ID 逐行写入 approved.txt
python run.py /ticket/config.yaml export --approved /ticket/approved.txt
```

1. 扫描复用 select_pseudo.py。summary.json 是所有伪框的源统计，classes 仅缩小实际送审范围。重复、坏标和缺图阻止后续步骤，查看 issues.jsonl，修正后使用新目录。
2. review/ 保存目标上下文，results.jsonl 按 ID 记录来源、原框索引、原文和结论。keep 是正检，reject 是误检，unsure 保留待人工复核。异常单列，不能记成误检。review.json 中三类加 pending 等于送审总数。重复执行只重试没有结果的目标，limit 指本次新增尝试上限。单进程运行，同一输出禁止并发。输入、配置或提示词变化须开新目录。
3. 阅读 report.md 并抽查证据。未获批准时止于报告。导出要求 pending 为零，只移除人工清单内的误检。copy/ 仅包含清单覆盖的图片、标注、重建清单和 removed.json。核对每图原对象数减移除数等于副本对象数，其他对象逐项不变。中断保留 copy.partial，核实后另存再重试。不要修改源标注、结果日志或已有副本。

已用本地模拟回答验证流程。真实模型的判断效果、类别定义和上下文比例需业务小样验收。

## 独立 VisualEngine 复核

使用 run.py review 生成独立报告时，小样抽查完成、模型全量结果齐备后可打开 [VisualEngine](../../tools/2-VisualEngine/GUIDE.md)。在助手根执行，配置换成当前工单文件。无需再次发送图像。

```powershell
py -3 engine/workflows/clean-class/run.py CONFIG.yaml visual
```

服务默认打开独立原版审阅页，可加 --no-browser。先检查报告总数、每个候选的唯一判定及理由、pending 为零和页面实际分组。双击进入视觉标注，Q 返回。人工可在任意模型分组决定保留或删除。疑似误检组选中保留项，其他待审组选中删除项，确认整页时其余项取相反决定。人工保留会标记类别确认，改框同时确认类别并标记 human_revised。未审完可以关闭再用原命令恢复。在 visual/human.json 保存决定，全部确认后点击“完成审阅”锁定。模型输出和原标注保持不变。旧版简易界面加 --compact。

用户确认继续后在另一终端或停止本次服务后执行下式。输入快照、候选和人工决定必须匹配，已存在 copy 或 copy.partial 时先查明状态。核对 removed.json、修订坐标、金标和原始数量。无剔除也可以交付已确认副本。

```powershell
py -3 engine/workflows/clean-class/run.py CONFIG.yaml finalize
```

旧版 export --approved 仍适用于独立的纯删除清单，不会应用改框，不能替代 finalize。当前只支持全量结果的最终人工复核，小样阶段仍按上文看裁图和报告。合成样例已验证，真实业务批次需按工单再次验收。

重新扫描时，带有布尔标记 human_class_confirmed=true 的已确认伪框会跳过。
