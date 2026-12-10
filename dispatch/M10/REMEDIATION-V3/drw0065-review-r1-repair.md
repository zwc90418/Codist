# DRW-0065 首钉评审 r1 缺陷修复

已按 F1–F7 修订候选、宿主脚本和验收声明。两套离线测试共运行 63 项，62 项通过，1 项因 Windows 符号链接权限跳过。当前图纸为未签字候选，正式干跑和首钉复审待执行。历史 r1 答卷仍为 fail，含 6 项 P1 和 1 项 P2。

## 逐项处置

| 项 | 改动与验证 |
|---|---|
| F1 | bootstrap 锁外验链和采集宿主令牌，锁内核对段元数据、官方 HEAD 和物理尾，批准脚本的官方 `gate_view()` 消费同一已验历史。保留租约、授权、零在途、hold 和 override/activation 因果复核。评审原子发布待核报告，释锁执行官方检查，再取锁比对账本、输入、报告与答卷，随后发布绑定。离线覆盖锁内验链调用计数、检查失败清理及报告漂移。见 `.tmp/run_drw0065_bootstrap_with_snapshot.py:84`、`.tmp/run_drw0065_review.py:97`。 |
| F2 | 重试以官方账本历史证明快照物理前缀和唯一未消费的授权 override 尾项。HEAD 的 segment、last_seq、last_hash 必须与实际物理尾一致。其余保护指纹严格比对，陈旧 HEAD 交督导使用官方账本入口处置。离线切段夹具使用非 1 的首序号元数据，另验证错误段名、陈旧 HEAD、后继事件与归档漂移拒绝。见 `.tmp/run_drw0065_bootstrap_with_snapshot.py:242`。 |
| F3 | 宿主按注册 PRD rev54 精确核验 214 条 REQ 和 240 条 AC 的逐项键、判定、理由和批准材料行号。覆盖数组只取已验键。四问和 AC-238 判级各自校验。离线覆盖两组映射内的缺项、多项、重复键、非法判定、空理由、无效证据及 pass 答卷中存在冲突。见 `.tmp/register_drw0065.py:410`。 |
| F4 | 从真实 Codex 日志首部取得评审 session 和 read-only 策略。作者链使用路线 A 日志和本班缺陷修复日志，本班 session 作为最新作者。绑定收据 @2 记录两类身份、策略、候选/答卷/报告哈希及时间序。注册密封两份作者日志及评审制品后复核。缺失、同 session、非只读和收据改写均有离线负例。见 `.tmp/register_drw0065.py:437`。 |
| F5 | D-09、W-02、C-06/C-10/C-17 及关联红探针和完成判据均覆盖缺失与不可解析两个文件分支。分别约定退出 2、stderr 首行及文件专属 fix，普通和 `--json` 保留原 stdout 文本。离线真实 CLI 夹具确认两类既有 stdout 与退出码，新 stderr 合同由 T01 实现和验证。AC-238 五条绿命令和退出码已逐项对照注册 PRD。见 `drawings/DRW-0065.md:508`。 |
| F6 | reviewer 单次执行预算 900 秒，收据记录 `review_budget_s=900` 及单调时钟实测耗时。离线验证启动参数、超预算拒绝及无报告绑定残留。T01 code worker 的 3600 秒实验预算独立。见 `.tmp/run_drw0065_review.py:23`。 |
| F7 | X-07/C-16 只证明 W-01，X-08/C-17 只证明 W-02，X-09/C-15 单独证明整模块复跑。离线核对三条断言与命令归属。见 `drawings/DRW-0065.md:559`。 |

## 验证记录

| 命令或检查 | 结果 |
|---|---|
| `python -B -X utf8 .tmp/test_drw0065_registration_review.py -v` | 退出 0，运行 35 项，34 项通过。Windows 缺少创建符号链接的权限（WinError 1314），跳过 1 项。官方 review check 仅用于离线夹具。 |
| `python -B -X utf8 .tmp/test_drw0065_bootstrap_snapshot.py -v` | 退出 0，28 项全通过。账本追加、切段和保护扫描测试使用夹具。 |
| `ast.parse`、静态锁边界及候选解析 | 8 份改动 Python 均通过。检查确认包装器在锁外采集身份和全量验链，官方评审 subprocess 在锁外，包装器无直接打开账本段或固定首序号。候选机器块可解析，107 条 forbidden 无重复。 |
| 上游证据与干跑提示词重建 | 两个生成器均退出 0。逐项比对了 67 份材料清单的路径、字节长度和摘要，以及上游证据的 69 条文件事实。只读 list 诊断为 `E_DRY_RUN_OPEN` 和 `E_PLACEHOLDER_MISSING`。 |

## 最终字节事实

| 对象 | SHA-256 或机器哈希 |
|---|---|
| `drawings/DRW-0065.md`，60,936 字节 | `f744399d7afe1bc2cc0d785fdba360b34ca56dab9ef4ec81e4286edbcd8b5331` |
| 候选机器块 `drawing_hash` | `2306f4bc3eeb85d125b13a3f80daabec857fa3ecd05097c580dcce9dd6bee527` |
| 批准 bootstrap，15,490 字节 | `e574551f16fc280b76cf405144583ec9cf06f78925bca04db9fb9db2ab3b870c` |
| 67 份材料的清单摘要 | `a9a0fe7b9c81c3f91e3766a180b2c0edecd5ab09739cd871016e447aa97f54e0` |
| `dispatch/DRW-0065/upstream-evidence.json` | `567337846939f895cc8981eb6643050dcd35ab7f967bb3eefad9334275e34366` |
| `dispatch/DRW-0065/dry-run-prompt.md` | `7c2a597dfec75d2a138ee703d2040116fed0aaee9f87ddb10badd6bca8a87221` |

已同步缺口记录、V3 状态及 TODO，并更新了两份生成器的核对口径。账本物理头仍为 seq 2023，活动图仍为 DRW-0064 rev3。正式干跑、首钉评审、注册、激活、派工和宿主全量扫描自测均未执行，无 Git 写操作。

## 待督导执行

先对新候选完成官方只读干跑并生成当次零缺口绑定，再生成首钉评审提示词，启动 900 秒预算的独立评审。评审超时或失败即停。通过正式评审和绑定门后，依次推进注册、impact r2、同令牌宿主扫描和 bootstrap。
