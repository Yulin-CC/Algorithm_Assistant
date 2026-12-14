# AlgorithmAssistant 发布手册

在四个目录的父目录运行本机命令。在 106 的统一 Git 仓根运行服务器命令。使用已经确认的工作地图和 SSH 身份。脚本仅面向 Yulin-CC/Algorithm_Assistant 的 github/main。Python 3.10+ 和 Git 即可。普通项目继续走各自 Git 流程。

## 1 确认基线

106 上执行 `python3 -B shared/tools/release.py verify` 查询远端，再运行 `python3 -B shared/tools/release.py index > /仓外临时目录/base.json`。用 SCP 取回索引。首次部署时将审核过的脚本单独传到 106 临时位置，把命令中的脚本路径改为该位置。索引只含 Git 版本与路径对象号。

## 2 本机按清单生成增量

先确认本次允许发布的团队和文件。以更新 Codex 和 Shared 文档为例，事先创建临时目录。

```powershell
py -3 shared/tools/release.py pack codex/.tmp/base.json codex/.tmp/docs.zip codex/README.md shared/README.md
```

清单以仓库根为准，逐文件列出。相同内容跳过，拒绝原地覆盖、链接、工作地图、客户目录和运行配置。默认接收文档、脚本、公共注册表和 Codex 依赖清单。特殊资产、删除、重命名和发布包清单需另行评审。只对明确选中的文件做模式检查，人工复核客户名称、路径、链接和示例仍然必要。对照 106 的已发布版本保留原有脱敏，发现意外差异时在临时副本合并再打包。

## 3 只在候选副本测试

只传 ZIP 到 106 仓外临时目录。核对本地打印的 SHA-256，指定不存在的候选路径。以下变量在服务器设置，脚本需要从发布仓根运行。

```bash
python3 -B shared/tools/release.py prepare "$BUNDLE" "$SHA256" "$STAGE" "docs: update guides"
git -C "$STAGE" diff HEAD^ HEAD --stat
git -C "$STAGE" diff HEAD^ HEAD
```

prepare 在副本中创建一个普通提交，执行 Codex 和 Shared 测试、三端地图 list 和同步矩阵。测试通过后记录候选提交号。逐团队检查全部差异，尤其留意同一路径的上游独立改动。只要求演练时到此为止。

## 4 正式发布和验收

获得发布授权并审核候选后才运行。COMMIT 使用完整候选提交号。默认只更新 main。需要新版本时追加 `--tag vX.Y.Z`，修复递增末位、兼容功能递增中位、破坏性变更递增首位。建议用 `notes` 生成上一个版本以来的提交摘要，再补充本次候选变更。

```bash
python3 -B shared/tools/release.py notes
python3 -B shared/tools/release.py publish "$STAGE" "$COMMIT"
python3 -B shared/tools/release.py verify
```

发布前比对候选父提交、106 和远端。推送采用普通快进和原子更新。核对远端 main 与标签指向后才快进发布仓。网络中断先 verify，已推送则按远端提交核对并快进，不重复打标签。分支受保护时改走审核流程。发布后保留验收记录，GitHub Release 页面另行创建。

## 5 撤回

仅支持当前 main 顶部普通提交。先在新目录运行 `python3 -B shared/tools/release.py revert "$BAD_COMMIT" "$NEW_STAGE"`，产生反向提交并重新测试。审核后使用新目录与新提交号执行发布步骤。保留旧标签。跨版本回退、合并提交和冲突交由人工审查。
