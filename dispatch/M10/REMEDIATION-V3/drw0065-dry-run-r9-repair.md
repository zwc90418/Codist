# DRW-0065 第九轮官方干跑缺口修复

第九轮 3 项 P1 已实现并完成离线验证。DRW-0065 rev1 仍为未签字候选。正式干跑记录保留原答卷的 3 项缺口，当前候选继续受 `E_DRY_RUN_OPEN` 和 `E_PLACEHOLDER_MISSING` 阻断。

## 逐项处置

| 缺口 | 实现与验证 |
|---|---|
| F1 首钉提示词路径竞态 | `.tmp/run_drw0065_review.py:142` 从已校验的 UTF-8 LF 原字节写出 OS TEMP 副本。`.tmp/register_drw0065.py:673` 扩展封装接收显式安全根，Windows 只读共享拒写拒删。执行器只读副本，返回后复核文件身份与字节。宿主在清理临时目录前已读出答卷和活动日志。测试覆盖真实 Windows 短进程读取、替换后字节相同、改写、拒写拒删和仓库提示词运行中漂移。既有注册封装回归通过。 |
| F2 900 秒预算 | `.tmp/run_drw0065_review.py:86` 从执行器启动前计绝对单调 deadline。执行器挂起并加入 Windows Job 后才恢复。超时终止整个 Job，关闭 kill-on-close 句柄，再以最多 5 秒等待收尾。保留 `--timeout 900 --retries 1` 和实测耗时门禁。离线夹具覆盖正常退出、期限到期、终止失败、回收等待超时及零报告、答卷和绑定残留。评审预算为 900 秒，code worker 的 3600 秒实验仍单独适用。 |
| F3 bootstrap 原始字节 | `.tmp/run_drw0065_bootstrap_with_snapshot.py:127` 保留首次 @3 扫描的 current `file:<sha256>`。窄窗口由存储层 `matches_append_bytes` 按物理段序验证原始前缀和唯一精确授权 override 的规范单行后缀。其余既有保护路径和指纹逐项核对。轮转至多新增一个末尾归档段及必要目录。官方 HEAD 的 segment/last_seq/last_hash 单独与物理尾比对。真实临时账本覆盖无轮转追加、一次轮转追加、HEAD `first_seq=2`、等价 JSON 前缀改写、额外事件或字节后缀、两个新归档段、既有归档漂移及错误 override。 |

候选机器禁写集纳入第九轮修复的真实宿主日志。注册入口把它加入作者链，离线已读取三份作者日志首部。后续评审会话的独立性仍由正式运行时核验。

## 验证

| 命令或检查 | 结果 |
|---|---|
| `python -B -X utf8 .tmp/test_drw0065_registration_review.py -v` | 退出 0，40 项中 39 项通过。已有 symlink 用例因 Windows 缺少创建符号链接权限跳过 1 项。 |
| `python -B -X utf8 .tmp/test_drw0065_bootstrap_snapshot.py -v` | 退出 0，37 项全通过。 |
| AST 与静态接线 | 7 份改动 Python 文件通过 `ast.parse`。确认 TEMP 密封路径传给评审执行器，外层 deadline 为 900 秒，包装器调用存储层追加证明且未直接打开账本段，HEAD 核验未钉 `first_seq=1`。 |
| 候选与证据重建 | 先运行 `python -B -X utf8 .tmp/build_drw0065_upstream_evidence.py`，再运行 `python -B -X utf8 .tmp/build_drw0065_dry_run_prompt.py`，均退出 0。逐项核对 67 份批准材料、69 条上游文件事实和 13 段源码摘录。候选通过机器块解析，108 条 `forbidden` 无重复。 |

修前离线回归断言已分别复现 F1 将仓库路径交给子进程、F3 在缺少存储层证明时接纳 current 指纹漂移。本轮使用 Windows 短进程和离线超时夹具，未启动真实 Codex。只读上游证据复核的账本头为 seq 2023，活动图仍为 DRW-0064 rev3。

| 文件或字段 | SHA-256 |
|---|---|
| DRW-0065 候选全文（62,240 字节） | `df0ad981ede7990ecc552e88a9bfef32b96e52124d5d1263974d264f6b880128` |
| DRW-0065 机器块 `drawing_hash` | `f71ba818d046606f83d85ee49e2db26fe9606049c4b24316526de8080db9f5b5` |
| 批准 bootstrap 原脚本（15,490 字节，哈希未变） | `e574551f16fc280b76cf405144583ec9cf06f78925bca04db9fb9db2ab3b870c` |
| `dispatch/DRW-0065/upstream-evidence.json` | `7b88244c1ab4b5ffe8d51846fdd98defdd9f29024fa9ba083fa12ed447214a17` |
| `dispatch/DRW-0065/dry-run-prompt.md` | `a83b1f742d28a3792164ccd1651fdc2e36a7ee61470fbdebe5dbd87ade234cca` |

## 待执行

1. 督导对当前候选执行新的官方只读干跑，取得 `gaps=[]` 后封存候选绑定。随后生成当次首钉评审提示词、执行独立全量评审并复核正式报告与绑定。
2. 门禁放行后，由督导按顺序办理签字注册、impact r2、同令牌正式宿主扫描与一次性 bootstrap。
3. 合法化基线向 `main` 创建 GitHub PR 后立即停手。合并、继续 T01 与恢复 DRW-0064/T01 留待后续授权。

本班未运行官方干跑、首钉评审、注册、激活、派工或宿主全量扫描自测，未写 Git。正式干跑答卷、记录和批准 bootstrap 保留原字节。
