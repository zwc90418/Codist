STATUS: done

# DRW-0065 第十三轮干跑宿主修复

8192 字节硬上限、失败流仓外保留、候选正文摘要和八份作者链已完成离线核验。DRW-0065 rev1 候选仍未签字，待官方零缺口干跑及本版候选绑定。

## 失败与探针

首次完整 agy neon 官方干跑退出 1，报 `E_DRY_RUN_BINDING: bad material read receipt: missing or truncated tool output for dispatch/M10/operator-authorizations.md`，该次未形成放行记录。8 KiB 真实探针完整返回同一文件的 0–8192 字节，工具输出 8,430 字节，首段回执通过。宿主随后因只覆盖 8,192/45,132 字节而拒绝放行。两项均为派工提供的已证实结果，本班使用离线夹具复验对应行为。

## 作者链

| 顺序 | 原始日志 | `workspace-write` 会话 |
|---:|---|---|
| 1 | `dispatch/M10/REMEDIATION-V3/drw0065-route-a-repair-r1.log` | `01a24c6d-d7a8-7ef2-9c5c-ee1e6cd39aa5` |
| 2 | `dispatch/M10/REMEDIATION-V3/drw0065-review-r1-repair.log` | `01a24c96-9f83-7a11-86b1-3e86c1d541d5` |
| 3 | `dispatch/M10/REMEDIATION-V3/drw0065-dry-run-r9-repair.log` | `01a24cb4-7e93-7381-abca-9da823e760d9` |
| 4 | `dispatch/M10/REMEDIATION-V3/drw0065-r9-followup.log` | `01a24cc3-a154-7f10-940a-f0b011da60da` |
| 5 | `dispatch/M10/REMEDIATION-V3/drw0065-dry-run-r10-repair.log` | `01a24cdf-0b45-7d73-92bf-ad42d7533258` |
| 6 | `dispatch/M10/REMEDIATION-V3/drw0065-author-chain-r11.log` | `01a24ced-9084-71c3-8692-3349d4fc1ae4` |
| 7 | `dispatch/M10/REMEDIATION-V3/drw0065-author-chain-r12.log` | `01a24cf3-df99-7162-9243-77c57e391dd2` |
| 8 | `dispatch/M10/REMEDIATION-V3/drw0065-dry-run-r13.log` | `01a24d2b-6dc7-7b01-a5be-348e0c244104` |

注册入口的首部解析器验证八个真实会话均非空且互异。本班日志由宿主采集，首部记录 `gpt-6.2-sol` / `high`。

## 改动

- 实读 helper 以 `OUTPUT_BUDGET` 拒绝大于 8192 的 `--limit`，错误指示从回执 `end` 续读。回执格式、字节切片和批量上限沿用原逻辑。`READ_INSTRUCTIONS` 同步单段硬上限和每批原始字节合计上限。 [实读 helper](../../../.tmp/read_drw0065_material.py#L76) · [读取指令](../../../.tmp/register_drw0065.py#L66)
- 宿主在 agy 非零退出、终态或 CLI 模式校验失败、实读回执校验失败时，把原始 stream-json 写到仓外 OS TEMP 的唯一文件，stderr 报路径与字节数。非零退出时原始流尾转由留存文件提供，stderr 继续打印 CLI 诊断。成功路径清理临时输出。 [干跑宿主](../../../.tmp/run_drw0065_dry_run.py#L24)
- `AUTHOR_LOGS` 和图级 `forbidden` 末尾追加本班原始日志。评审绑定及注册封装消费同一有序作者链。先定稿机器块，再更新候选正文第 24 行的 `drawing_hash`。候选解析无 findings 或 `confirmation`。 [作者链](../../../.tmp/register_drw0065.py#L48) · [候选](../../../drawings/DRW-0065.md#L24)
- 离线夹具使用八个互异的 `workspace-write` 会话，注册封装用例逐项核验全部 `AUTHOR_LOGS`。干跑进程夹具在真实仓外 OS TEMP 使用继承 ACL 的目录，避开当前 Windows 沙箱对 Python 私有临时目录的子文件写入限制。日志保留用例检查真实文件字节、路径、唯一性与 stderr。 [封装用例](../../../.tmp/test_drw0065_registration_review.py#L601) · [失败流用例](../../../.tmp/test_drw0065_registration_review.py#L1312)
- 状态页追加失败、探针及八份闭包。先重建上游证据，再重建绑定其字节的干跑提示词。提示词列出八份日志、8192 硬上限和仓外失败流保留规则。 [状态](status.md#L88) · [上游证据](../../DRW-0065/upstream-evidence.json) · [提示词](../../DRW-0065/dry-run-prompt.md)

## 离线验证

| 检查 | 实测 |
|---|---|
| 修前回归用例 | 退出 1。8193 被接受，终态、CLI 模式、非零退出及截断回执均未留下原始流。 |
| `python -B -X utf8 .tmp/test_drw0065_registration_review.py -v` | 退出 0。48 项中 47 通过，1 项因 Windows symlink 权限跳过（WinError 1314）。 |
| `python -B -X utf8 .tmp/test_drw0065_bootstrap_snapshot.py -v` | 退出 0，40 项全通过。 |
| `python -B -X utf8 .tmp/build_drw0065_upstream_evidence.py` 和 `python -B -X utf8 .tmp/build_drw0065_dry_run_prompt.py` | 均退出 0。 |
| 静态复核 | 36 份 Python 材料 AST 通过。候选解析通过，正文摘要与机器块一致。113 条 `forbidden` 全部唯一，八份作者日志的相对顺序一致。67 份材料逐项核对路径、长度和 SHA-256，69 项上游文件事实、13 段源码摘录和提示词清单均与现有字节一致。 |

## 候选与证据摘要

| 对象 | 字节 | SHA-256 或机器摘要 |
|---|---:|---|
| DRW-0065 rev1 候选全文 | 64,452 | `7020b15fcb5678a35b7dc6b14ee4afee7ac5e5616fd668c55f940239ebd48b99` |
| 候选 `drawing_hash` | — | `b362aeff924ce96e6e76a56afa10a289ccb16b4435c55b82dd875fb75b757e42` |
| 67 份批准材料的清单摘要 | 4,121,135（材料合计） | `a1411dc377473f9b94f48ba3aa35eb6ea646682882475ba7e0ef35de52e8ffb6` |
| 上游证据 | 44,817 | `82925228cf0297a169b92edd9a6a56cdbb028fd2f6333a73e795c8a4f6743a54` |
| 干跑提示词 | 10,545 | `6290f98648559b56529b449a9adef831a43a3cf2e7569f0c574c5ff65505af11` |
| 批准 bootstrap 原字节 | 15,490 | `e574551f16fc280b76cf405144583ec9cf06f78925bca04db9fb9db2ab3b870c` |

账本头为 seq 2023，活动图为 DRW-0064 rev3。注册门当前仍有 `E_DRY_RUN_OPEN` 和 `E_PLACEHOLDER_MISSING`。本版正式干跑候选绑定和独立首钉评审报告均待生成。

## 未执行项

官方干跑、真实首钉评审、签字、注册、impact r2、正式宿主扫描、bootstrap、激活、验收、督导派工和 Git 写操作均未执行。开工时读取过 `git status --short`，复核 `.git/index` 写入时间早于本班。账本、注册表、评审报告、历史报告和原始作者日志均未手改。
