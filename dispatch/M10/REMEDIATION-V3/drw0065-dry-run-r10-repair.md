# DRW-0065 第十轮官方干跑缺口修复

第十轮官方干跑提出的两项 P1 已修复并通过离线验证。DRW-0065 rev1 仍为未签字候选。现有正式干跑记录属于修复前候选，保留其两项缺口。

## 逐项处置

| 缺口 | 修复与证据 |
|---|---|
| F1（P1）遗漏 F3 后续修复会话 | `AUTHOR_LOGS` 依次读取路线 A、首钉评审 r1、第九轮干跑修复和第九轮 F3 后续修复。注册在四份原始日志均密封时重读会话，并对照评审绑定收据。四个作者会话须非空、互异且为 workspace-write，与 read-only 评审会话也须互异。已从四份真实日志核对策略与会话互异。候选机器块将后续修复日志加入图级 `forbidden`。离线夹具逐个作者检查日志缺失、空会话、非写策略、作者重复及与评审重合。[作者链](../../../.tmp/register_drw0065.py#L48) · [注册封装](../../../.tmp/register_drw0065.py#L859) · [离线夹具](../../../.tmp/test_drw0065_registration_review.py#L809) |
| F2（P1）官方 CLI 读取与绑定之间报告可变 | 发布报告后释账本锁，调用 `sealed_path(REPORT, readonly_ancestors={ROOT / "reviews"})` 密封实际报告与父目录。先复核已发布报告与答卷的身份和原字节，再在锁外运行官方 CLI。封装持续到复取账本锁、输入复核和绑定原子发布。锁内释封后再次核对实际路径身份与字节。检查或绑定失败时由外层在封装释放后清理本次报告和已发布的本次失败绑定，保留诊断答卷。离线夹具使用真实 Windows 共享句柄和本地 CLI 校验，验证改写、删除、替换报告及改名父目录被拒，并验证失败清理及释封后同字节替换仍被识别。[发布边界](../../../.tmp/run_drw0065_review.py#L307) · [离线夹具](../../../.tmp/test_drw0065_registration_review.py#L566) |

## 验证结果

| 命令或检查 | 结果 |
|---|---|
| `python -B -X utf8 .tmp/test_drw0065_registration_review.py -v` | 退出 0。共 40 项，39 通过，1 项因 Windows 符号链接权限不足（WinError 1314）跳过。F1/F2 正负例均实际执行并通过。 |
| `python -B -X utf8 .tmp/test_drw0065_bootstrap_snapshot.py -v` | 退出 0。40 项全通过。 |
| `ast.parse`、候选解析与静态核对 | 5 份本轮修改的 Python 文件均通过 AST 解析。候选无 confirmation，109 条 `forbidden` 无重复。四份作者日志全部进入绑定和注册封装，报告封装覆盖 CLI 至绑定，清理在封装外。 |
| `python -B -X utf8 .tmp/build_drw0065_upstream_evidence.py` 后接 `python -B -X utf8 .tmp/build_drw0065_dry_run_prompt.py` | 均退出 0。逐项核对批准清单 67 份、上游证据 69 项文件事实及 13 段源码摘录。提示词绑定逐文件字节长度和 SHA-256。账本头 seq 2023，活动图为 DRW-0064 rev3。 |

## 候选与生成物

| 对象 | 字节数 | SHA-256 |
|---|---:|---|
| [DRW-0065 rev1 候选全文](../../../drawings/DRW-0065.md) | 63,318 | `3da5507477cfe09ba2cf4212463982601b011b7067424c30d1906552ef86ec81` |
| 候选 `drawing_hash` | — | `0020f0a862cb71256d93c911eb122bd63604e36040c3a195bfae2eeaca0a290c` |
| 67 份批准材料清单摘要 | — | `655da006de4489f9dfe203d12f08f0a903ed7ae6df7e4b294e5875074f69a0d7` |
| [上游证据](../../DRW-0065/upstream-evidence.json) | 44,498 | `87327a0a061ec0f902aa885fcd228506850562e9827ef23df735c67932f3c356` |
| [干跑提示词](../../DRW-0065/dry-run-prompt.md) | 9,449 | `d00ebafe5297fa324ca4446eeeefb22d4f60f2ee79b12de08f79173a0eda9339` |
| 批准 bootstrap 原字节 | 15,490 | `e574551f16fc280b76cf405144583ec9cf06f78925bca04db9fb9db2ab3b870c` |

## 待执行

1. 督导先用 agy `gemini-4-neon-high` 的 plan 与 terminal sandbox 验证最小真实实读回执。当前干跑入口仍为既有 Codex 路由。探针通过后再切换执行器，保留官方双工作区零写入核对、材料覆盖及候选绑定。
2. 对新候选完成官方干跑，取得 `gaps=[]` 与当次候选绑定后，再使用 codex `gpt-6.2-astra` / high / 900 秒执行独立首钉评审。当前只读 list 诊断仍有 `E_DRY_RUN_OPEN` 和 `E_PLACEHOLDER_MISSING`。
3. 督导按前置门依次推进注册、impact r2、同令牌宿主扫描和批准 bootstrap。修复 V3 合法化基线向 `main` 创建 GitHub PR 后即停。

本班未运行官方干跑、真实 Codex 或首钉评审、注册、激活、派工及宿主全量扫描。未写 Git。答卷、历史记录、作者原始日志和批准 bootstrap 字节均保留。
