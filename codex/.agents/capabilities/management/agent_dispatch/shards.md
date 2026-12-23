# V3 伪框分片与双审

本工具只检查训练清单中已有 LabelMe 矩形框的类别。复用 [伪框筛选](../../../../engine/tools/1-DataEngine/0-Data-Organize/util/select_pseudo.py)，仅纳入 description 严格等于 pseudo 且尚未人工确认的框。金标和已确认框计入 protected。只读本地数据，不调用模型、启动服务或写回标注。

## 最小试跑

从助手根目录使用 PowerShell 和 Python 3.10+，只需标准库。下面的合成测试在 .tmp 下创建临时样例并清理，图片只用于验证清单和内容摘要，不作像素判断。

```powershell
py -3 -B -m unittest tests.test_agent_shards -v
```

其中 test_routing 的 6 个候选应产生 1 个保留、3 个人审、2 个重试。明确判断的 3 对中有 2 对一致。补交两项后重试归零，4 项待人审。

## 分配和回收

替换 DATA、train.txt 和输出路径。训练清单每行一条相对 DATA 的图片路径，例如 images/a.png，同名标注在 jsons-bbox 下。冻结验证集，先核对训练清单与审核口径。只接受数据根外的新输出文件，父目录须存在。省略 --output 时打印 JSON。

```powershell
$tool = '.agents/capabilities/management/agent_dispatch/shards.py'
py -3 -X utf8 $tool DATA --list train.txt --parts 2 --output plan.json
py -3 -X utf8 $tool DATA --list train.txt --parts 2 --reviews A.json B.json --output report.json
py -3 -X utf8 $tool DATA --list train.txt --parts 2 --reviews A.json B.json retry-A.json retry-B.json --output resumed.json
```

1. 框 ID 沿用 clean-class 对候选记录计算的 SHA-256。按 ID 排序轮流分配，shards 从 0 编号，不生成空片。清单换序不改变分配。snapshot 包含分片及图像、标注内容摘要。输入或分片变化后拒绝旧结果，审核口径变化也应另起批次。
2. 每片交给两名独立审核者，分开上下文和输出路径。两条审核线各使用固定 reviewer 名称，允许分别提交多个分片文件。仅给对应片、原始口径及 snapshot。母智能体核实两线确实独立，名称无法证明盲审。每个 JSON 文件按下例填写，替换摘要和框 ID。缺席一方交空 rows。

```json
{"reviewer":"A","snapshot":"计划中的 snapshot","rows":[{"id":"框 ID","decision":"keep"}]}
```

3. decision 可选 keep、reject、unsure、failed。retry 逐框记录 part 和待补的审核者。仅向缺失或失败的一方补派，重跑按原文件、补交文件的顺序传入。只允许有效结果补一次 failed，拒绝重复有效票、越界 ID 及过期快照。仍失败时对该项保留原失败记录。agreement 是双方均明确给出 keep 或 reject 时的一致比例，分母为零输出 null。
4. 双方均 keep 进入 keep。双方均 reject 进入 visual_rows 的 reject 组，分歧或含 unsure 进入 unsure 组。先核对 total 等于 keep、visual_rows、retry 三组数量之和，retry 清零后再交接。

## 人审交接

沿用 [本机视觉交互](../../infrastructure/platform_view/CAPABILITY.md)。复查快照和真实图像后，将非空的 visual_rows 作为 [VisualEngine](../../../../engine/tools/2-VisualEngine/GUIDE.md) 的 `Review(DATA, report["visual_rows"], NEW_OUT, report["snapshot"])` 参数。每行的 id、image、index、label、xyxy 保留来源，decision 和 reason 用于分组及展示。NEW_OUT 是数据根外的新目录。此处是 Python 数据接口，不能将报告直接当成 clean-class 的 results.jsonl。实际交接按授权使用本机服务，核验 human.json 完成状态、来源和 ID 集合，删除建议须人工批准，本工具不导出修订。

退出码 0 表示成功生成计划或全部双审保留，1 表示已输出报告但需要补审或人审，2 表示输入、重复、快照或输出错误。零候选时核实清单与伪标字段，禁止放宽条件。
