# Drive Review 技能与通知链路测试（2026-12-07）

结论：**鉴权、文件夹查询、DSH 通知目标与 dry-run 链路正常；技能当前不完全符合操作员的新流程，不能原样作为 accept/merge 的唯一判据。**

## 实测命令与结果

| 命令 | 结果 |
|---|---|
| `python -B -X utf8 "$env:DSH_HOME\skills\drive-review\scripts\review.py" status` | 鉴权正常；`codistreviewplan` 文件夹 0 个文件 |
| `python -B -X utf8 ... review.py find --sha 7b47672d --json` | `[]` |
| `python -B -X utf8 ... review.py read --help` | 退出 1；可用子命令只有 `status/list/latest/find`，无正文读取 |
| `python -B -X utf8 tools/drive-review-watch/watch.py --check` | gws 正常；DSH 鉴权正常；新督导会话存在 |
| `python -B -X utf8 tools/drive-review-watch/watch.py --once --dry-run` | 无变化，未发送通知 |

 watcher `config.json` 已改绑新督导会话 `session-5b18a4b7-14a6-49db-8573-6e192c497308`；该会话已确认属于 `F:\codist` 的 `codist` Workspace。

## 不符合要求之处

1. **阶段顺序相反**：技能第 14/51 行要求 accept 前必须有报告，否则不许 accept；操作员要求本地 accepted 后立即推时间戳 PR，再等云端每小时巡检报告。技能修订前以操作员流程为准。
2. **不能读取报告正文**：`review.py` 只有 status/list/latest/find，输出文件元数据；没有按 file id 读取/导出 Google Doc 正文的命令，无法逐条核对 finding 状态。
3. **sha 绑定偏弱**：文件名只解析 8 位 sha 前缀；合并前必须与 PR 最新完整 commit 严格核对。
4. **通知目标靠手工改绑**：换督导会话需修改 watcher 配置；已记入下一张图优先清理。

## 正确流程（操作员口径）

本地 accepted → 立即推带时间戳 PR、不合并 → Drive 出现报告后读取正文 → findings 派 worker 修复 → 争议裁决，二次争议不停机留痕 → 全部 findings 修复且验证通过、sha 对齐、CI 干净后合并。
