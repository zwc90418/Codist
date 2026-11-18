CONCLUSION: fail  
FINDINGS: 5

**不建议注册这份已签字的 rev3。** 签字身份、两份摘要和 51 份逐步输出均对得上；真实根 plan 未验、C-11 pending、ARCH 索引落后 15 版，也都披露属实。阻断不是这三项：回滚注册仍有无法核验历史却放行的路径；部分负例虽返回声明码，却没有经过声明的接线；两条签字机器命令仍会写真实索引。以下 `run/` 均指 `dispatch/A1-DRW-0014-rev3/run/`。本次只读，未运行测试、未写文件、未执行 Git 写命令。

| severity | id | path:line | 证据：核了什么、怎么核的 | 为什么 | 怎么修 |
|---|---|---|---|---|---|
| P0 | F01 · R02 | `src/codist/arch_impact.py:575` | 沿 `arch_register.py:427` 追到 `verify_content`：没有较早的同 ARCH 注册事件时直接返回 `[]`。`arch_schema.py:267` 只判 `rollback_of` 为较小正整数，不判该版已登记。`tests/test_arch_rollback.py:60` 一开始就登记了 rev3，未覆盖此前提缺失。 | 新 ARCH 首次以“回滚”注册时，只要其余门通过，内部自洽但未经历史正文复核的 diff 就能通过，随后写快照、追加事件。收据的“错 diff 拒绝”并非对所有新回滚成立。 | 仅在**新回滚**分支要求回滚目标已登记、比较基线可核验；缺任一项即拒，断言无快照、无新事件。保留既有幂等重放顺序。 |
| P0 | F02 · R09 | `drawings/DRW-0014.md:963`、`drawings/DRW-0014.md:1015` | `W-23.out:8` 有 `E_IMPACT_SHAPE`，但 `tests/test_arch_impact.py:47` 直接调 `validate_record`，不经 `impact.main → status`。`W-27.out:8`、`W-28.out:8` 也有声明码，但 `tests/test_review_placeholder.py:75` 直接查 **ARCH**；生产端是 `src/codist/prd.py:418` 的 `_review_gate`，图纸写的是 `prd#review_gate`。 | 即使切断这几条生产调用，负例仍可绿。35 条都观察到码，不能推出 35 条接线都得到证明。 | W-23 从 `impact status` 进入；W-27/28 用真实 PRD 注册候选触发缺记录、陈旧记录，核对无 `prd.registered`；端点改成实际符号。 |
| P1 | F03 · R10 | `drawings/DRW-0014.md:839`、`drawings/DRW-0014.md:884` | 独立读 W-15、W-18 的 `e2e.cmd`，两条都是裸 `codist.arch rebuild`。`src/codist/arch.py:53` 默认根为 `.`，`src/codist/arch_snapshot.py:228` 仅在 `dry_run` 时提前返回，否则第 237 行替换索引。 | C-03 的只读收据是真的，但照签字图纸执行这两条正例，会把真实索引从 2 条写成 17 条，改变被评对象。没有证据表明本轮已执行这两条写命令。 | 两处补 `--dry-run`；若确要验证写入，用显式临时根。 |
| P1 | F04 · R02 | `src/codist/arch_impact.py:471` | `validate_record` 第 303 行只要求 `diff` 是对象；`validate_against_record` 随后调用 `candidate_set`，直接对 `components.added` 等嵌套字段做 `set(...)`。若成员是 JSON 对象，会抛 `TypeError`，到不了第 613 行的稳定拒绝。 | 这条路径在写快照前中止，但系统异常不等于合同约定的业务拒绝。现有错 diff 夹具只覆盖可解析、内容不匹配的情况。 | 在提取候选集前校验嵌套字段类型；补真实注册入口断言：稳定拒绝码、快照不存在、事件不变。 |
| P2 | F05 · 声明一致性 | `drawings/DRW-0014.md:40`、`drawings/DRW-0014.md:86` | 正文说 `created` 只有 8 份任务收据和 `test_artifact_review.py`，机器块第 1348 行还列了 `tests/drw0014_rev3_probes.py`。正文称 22 个模块，解析 `architecture.modules` 实为 21 个。 | 正文的文件归属和计数与本次签字内容不一致。 | 按 rev3 机器块更新正文，区分原施工交付与本轮新增的验证文件。 |

**R01–R11 逐条裁定**

| 原项 | 结论 | 独立核验 |
|---|---|---|
| R01 | 修好 | `run/dryrun/T08-C-16.out:5` 首次新增 `dispatch.requested`、`dispatch.ended`，第 12 行返回 `duplicate(no-op)`；`T08-C-18.out:8` 是首次 `E_IMPACT_HOLD`，新增事件为空。`run/probe.py:60` 对初态和重放后的整条事件序列都有断言。 |
| R02 | 部分修好 | `src/codist/arch_register.py:418` 先返回已登记同哈希版本；新回滚第 428 行查影响面，早于第 432 行写快照和第 449 行追加事件，未拿下游 `major` 代替注册门。`tests/test_arch_rollback.py:65` 覆盖缺记录、错配、错 diff、缺签字及合法 rev4；`run/dryrun/T01-C-02.out:4` 记录 9 测通过。未覆盖 F01、F04。 |
| R03 | 修好 | `tests/test_impact_matrix.py:116` 对 15 格各为 PRD、ARCH 建同配置的独立根，先核两个下游 hold，再调真实入口；`tests/test_prd_registration.py:103` 转入 `prd.register_file`，ARCH 在矩阵第 154 行直接注册。第 157 行起核对旧事件不变及唯一新增事件的类型、revision、hash。`run/dryrun/T07-C-02.out:5` 为 39 测通过，不是只查 `POINTS`。 |
| R04 | 修好 | `run/negatives/W-25.out:3` 是合法派工请求返回 `E_IMPACT_HOLD`；`W-41.out:324` 是合法 `closure check` 的唯一 gap，`subject=impact`、`level=L0`，第 351 行记载事件不变。对照 `run/probe.py:62`、`:88` 以及 W-25/26/38–41 原始输出，正反例走的是所要求的两个入口。 |
| R05 | 修好 | 从 `prd/PRD-0001.rev33.json` 独立重算机器块哈希 `133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5`，与外层及 seq244 一致；快照字节 SHA 与 `run/dryrun/T08-C-15.out:8` 一致。`run/probe.py:145` 同时核对双层 revision，不是可变工作稿健康检查。 |
| R06 | 修好 | rev3 T07 在 `drawings/DRW-0014.md:2838` 声明 `ledger_core#verify_chain`，不再声明 `ledger#main`；两版 `handover` 完全相同。对照 `drawings/DRW-0002.md:4689`、`run/dryrun/T08-C-10.out:2`，实际执行的是外部 `ledger verify --full`；`run/negatives/W-31.out:2` 的断链位置与 `src/codist/ledger_store.py:159` 相符。 |
| R07 | 修好（注册后仍未验） | 将 `run/plan-baseline.json:3` 起的两对完整文本逐字与 `run/04-plan-diff.out:6`、`:9` 和报告比对，恰为 M4、DRW-0014 两行；第 16 行是真实根 exit 2。临时根的 0→2 和精确两行断言在 `tests/drw0014_rev3_probes.py:84`。从 `T08-C-08.out` 独立提取的 116 个 `(code,path)` 含重复项，与 claims 基线完全相同；`T08-C-14.out:27` 有四档计数。没有把夹具或 strict claims 记作真实根已绿。 |
| R08 | 修好 | 按 `run/run_negatives.py:15` 的两种输出形式，独立从 35 份 `.out` 正文提码，并核末行退出码；35 个 ID、命令、声明码及退出码均与机器块和摘要对应。`run/negatives/W-09.out:2` 确实返回 `E_CLAIM_SHAPE`。此项只判“码被观察到”，不替 R09 判接线。 |
| R09 | 部分修好 | 原点名的三条已修：`W-31.out:2` 对应 `verify_chain`；`W-34.out:324` 对应 `src/codist/closure.py:1014` 的 gap 投影；`W-35.out:88` 在正常预览后观察到 `E_PROGRESS_STALE`，经过 `src/codist/plan.py:140` 的 `derive`，不再借用 W-07 的 BOM。按同一判据审其余保留边，F02 仍不成立。 |
| R10 | 部分修好 | `run/dryrun/T08-C-03.out:394` 为 `written:false`，第 402 行为 `rebuildable=17 existing=2 equal=False`；独立数现存索引与账本同样是 2、17。**“可重建，不声称现存一致”的披露正确**；未清干净的是 F03 的另两条可执行命令。 |
| R11 | 修好 | 2026-11-18 上海时间，负例摘要 mtime 为 **15:49:56.955**，干跑摘要为 **15:50:33.982**，均早于 `confirmation.at` **15:53:20**。不仅依赖 mtime：`run/build_rev3.py:302` 先读并检查两份摘要，再写签字；`confirm.md:7` 绑定两份当前摘要。`T08-C-11.out:2` 只有 `E_PLACEHOLDER_MISSING`，实际 2、期望 0、`ok:false`，未算绿。 |

NOTES:
- **逐任务差分：** T01–T08 的步骤数分别为 `5→5、4→4、4→4、3→3、4→4、5→5、2→2、17→24`。旧 C/X/D 编号均保留，交付物仍为 48 项。T02/T04/T06 整任务不变；T01 替换了一条旧 `must_not`，把“不得声称注册会校验”改为“不得拿下游 hold 冒充注册门”，理由成立；T03 改为实际 `derive/check_scale`，T05 加收口 gap 投影，T07 改账本端点，T08 新增 C/X-18…24，保留补充回归。入口仍是原 15 个，EP-07/09/11/14/15 改了调用或解析声明，没有新增或删除入口。
- **删除的负例：** wiring `41→35`，摘要也恰为 35。W-11 原 `--bogus/E_USAGE` **没有保留**，替换为 W-31 的真断链，不是同一个负例。W-24 的 `status` 可能经 `evaluate_state → level_state → verify_content → compute_diff` 间接解析 ARCH，但旧测试只判 pair，不能证明该边（`src/codist/arch_impact.py:530`、`:1670`）。W-29/30/32/37 的原调用方也没有所声明的直接调用，分别核了 `review_placeholder.py:399`、`claims.py:94`、`ledger_core.py:919`、`prd_revision.py:852`。删这些虚假直接边有依据，不代表所有保留边成立。
- **`@7` 形状：** 51/51 步的 `do/intent/expect` 非空，全部 green、期望退出 0，没有 CLI 冒充 red 测试。26 条 `expect` 只观察退出 0，不据此认定内部行为。35 条负例使用 24 个不同拒绝码，均可定位到 `src/codist/code_registry.py:48` 的闭集来源。固定 PRD 的 17 条相关 AC 都是命令型、没有 `verify.cases[]`；因此没有遗漏的命名 case，也不能把零个命名 case 算作额外覆盖。
- **注册身份：** 依 `src/codist/declarations.py:108` 排除 `confirmation` 后规范化重算，`drawing_hash=a70b7ae1fe0da2c0541f85c10fcfc60c4a5de21f14de6424a8dbd7546d479492`。Markdown 为 129853 字节，SHA-256 `36f53c76bd11d6df0fe1b02d46f8f525891e0cecb9d18cd56a4fcb9611a8cd80`；干跑摘要 `ab00961013bcf5a2962731e2402ce25b8885aaa826b888ac34edd8c6578d4fdb`，负例摘要 `62b83df9b0608bc807169be93582a5de443c3203b7442a3d4bdbbcafb24ed35e`，均与 `confirm.md` 一致。seq277 只授权 DRW-0014 rev3，**签字不是注册**；seq274 仍是 rev2，其纠错评审为 `fail`。
- **处置：** 保留本次签字件及原始证据，不原地改写。先按 F01–F05 返工并重新绑定证据；C-11 与注册后 plan 继续分别等督导复跑，不用本次评审正文代替那两张收据。