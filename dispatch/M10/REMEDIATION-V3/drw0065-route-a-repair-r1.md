# DRW-0065 路线 A 设计链修复 r1

路线 A 的候选、配套脚本和离线验证已完成。两套测试共运行 56 项，55 项通过，1 项因 Windows 缺少创建符号链接的权限跳过（WinError 1314）。账本物理头仍为 seq 2023，活动图为 DRW-0064 rev3。DRW-0065 rev1 仍是未签字候选。

## 逐项处置与实际写集

| 项 | 处置 | 文件 |
|---|---|---|
| A1 | 新增 UTF-8 批读与字节偏移读取。宿主核对成功命令输出中的实读回执、文本、分段 SHA-256 与完整字节区间。模型答卷用相对路径数组。日志和临时答卷落 OS TEMP，官方干跑返回后才保存答卷，零缺口才写候选绑定及实读摘要。 | `.tmp/read_drw0065_material.py`、`.tmp/run_drw0065_dry_run.py`、`.tmp/build_drw0065_dry_run_prompt.py` |
| A2 | 评审启动前清理旧报告与旧绑定。宿主验证实读和输入稳定性，从已注册 rev54 装配 214 REQ、240 AC、T01 及全部输入绑定，并执行官方 schema、drawing-four、CLI 检查。G1 收据绑定候选、干跑和评审字节及时间序。注册密封评审收据、提示词和答卷，恢复分支复核干跑与评审双绑定摘要。正式校验失败时清理报告和收据。 | `.tmp/build_drw0065_review_prompt.py`、`.tmp/run_drw0065_review.py`、`.tmp/register_drw0065.py` |
| A3 | 正式扫描强制 `--require-impact-r2`，执行官方 impact 校验并要求确切 DRW-0065 rev1 注册 pin。扫描前后核对账本头与 r2 原字节。锁内首跑与窄窗口恢复共用相同扫描/r2 前置条件，包括 r2 长度和 cone SHA-256。 | `.tmp/check_drw0065_host_scan.py`、`.tmp/run_drw0065_bootstrap_with_snapshot.py` |
| A4 | 移除两份可变脚本的字面哈希，现由批准材料和上游证据绑定。更正官方 `doc_scope` 与 `review.drawing` 的限制，同步 G1/G2。四条宿主制品路径均受机器 forbidden 保护，其中评审 prompt 和干跑绑定沿用已有条目。 | `drawings/DRW-0065.md` |
| A5 | 新增时序倒置、实读覆盖/正文截断、旧报告/双绑定、扫描漂移、恢复篡改及 TEMP 路径回归。重建上游证据与干跑提示词。 | `.tmp/test_drw0065_registration_review.py`、`.tmp/test_drw0065_bootstrap_snapshot.py`、`.tmp/build_drw0065_upstream_evidence.py`、`dispatch/DRW-0065/upstream-evidence.json`、`dispatch/DRW-0065/dry-run-prompt.md` |

同步更新了 `dispatch/DRW-0065/dry-run-gap-closure.md`、`dispatch/M10/REMEDIATION-V3/status.md`、`docs/TODO.md` 和本报告。上游证据从同一批准清单取文件事实，自身摘要由干跑提示词绑定。干跑绑定升为 @2，历史恢复答卷只作调查资料。

## 验证记录

| 命令或检查 | 结果 |
|---|---|
| `python -B -X utf8 -m codist.next` 和 `python -B -X utf8 -m codist.rules check` | 当前阶段 dispatch、全局建议 DRW-0064/T01。规则版本 2 与 digest 一致。 |
| `python -B -X utf8 .tmp/test_drw0065_registration_review.py -v` | 退出 0，运行 31 项，通过 30 项，符号链接用例跳过 1 项。路径答卷经夹具实读记录装配，临时夹具中的报告通过官方 `codist.review check --type drawing`。 |
| `python -B -X utf8 .tmp/test_drw0065_bootstrap_snapshot.py -v` | 退出 0，25 项全通过。覆盖缺失/过期 r2 绑定、缺 DRW-0065 cone input、扫描中漂移、跨进程窄窗口篡改及批准字节恒定。扫描测试使用夹具。 |
| Python `ast.parse`、官方候选解析与 `ownership.is_forbidden` | 11 份改动 Python 文件均可解析。候选机器块无解析缺口，105 条 forbidden 无重复，4 个目标路径全部命中。 |
| helper CLI 批读、分段及日志消费探针 | 批读 2 份小文件，分 4 段读完 14,158 字节的 AGENTS.md。宿主验证 3 份材料全区间及其日志输出。 |
| `python -B -X utf8 .tmp/build_drw0065_upstream_evidence.py` → `python -B -X utf8 .tmp/build_drw0065_dry_run_prompt.py` | 两步退出 0。按顺序逐项复核 67 条提示词路径/长度、清单摘要、69 条上游文件事实及 66 条重叠材料。上游的只读 list 诊断仍有 `E_DRY_RUN_OPEN` 和 `E_PLACEHOLDER_MISSING`。 |
| TEMP 路径 | 假子进程捕获两条 `scripts/review.py --out` 实参，答卷及各自的 `.attempt1.log` 均位于 OS TEMP，且路径在仓外。 |

## 最终字节事实

| 对象 | 字节数 | SHA-256 或机器哈希 |
|---|---:|---|
| `drawings/DRW-0065.md` | 53,443 | `96e9efe9892ba0edc3c6b34e0a50f126c16ca584f2015788f23b32d058c044b6` |
| DRW-0065 rev1 机器块 `drawing_hash` | — | `86a23854e89e670a29985b2361824dc2a0a93a23e95747e33131d6eda050b02d` |
| 批准 `.tmp/remediation_v3_bootstrap.py` | 15,490 | `e574551f16fc280b76cf405144583ec9cf06f78925bca04db9fb9db2ab3b870c` |
| `dispatch/DRW-0065/upstream-evidence.json` | 39,429 | `e413326ce81383aa653148d2d218141aa67850fceac5245f8dc2981aed686f86` |
| `dispatch/DRW-0065/dry-run-prompt.md`（67 份材料） | 7,328 | `525088eaee3526aa0e5ef44466e9ac8231e0603de4978fd6d842161cfc87a2f9` |

## 待督导执行

正式干跑、首钉评审及注册仍待执行。真实 Codex 只读会话能否将全量实读输出完整保留到活动日志，需由正式干跑验证。注册后的 impact r2、同令牌宿主扫描、bootstrap、激活和派工也尚未执行。当前没有新候选绑定、评审答卷、正式报告或评审绑定收据。

本班保持批准 bootstrap、生产源码、官方测试、账本、注册表、PRD/ARCH、`reviews/**` 和 DRW-0064 的字节。无签字、验收或 Git 写操作。
