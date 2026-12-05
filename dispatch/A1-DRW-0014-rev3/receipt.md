# DRW-0014 rev3 返工收据

证据路径均相对此目录。rev2 备份 SHA-256 为 `55e297855b4df34b72eed2a45cd1cdf1d91b4b59ac472d3a1bb279ee772ef267`，与 C3B 复评记录一致。

| id | 图纸位置 | 改法 | 证据 | 结论 |
|---|---|---|---|---|
| R01 | T08/C-16、C-18 | 每次新建临时根；首轮成功追加一次，重复短路；独立 major 首轮拒绝 | `run/dryrun/T08-C-16.out`、`run/dryrun/T08-C-18.out` | 修好 |
| R02 | T01/C-02 | 回滚注册前校验候选对的影响面；缺、错配、错 diff、缺签字均无新增事件；合法记录注册 rev4 | `run/dryrun/T01-C-02.out`、`run/02-target-tests.out` | 修好 |
| R03 | T07/C-02 | 三档 ×（四通道 + 无通道），每格验证两个下游 hold，另分别真实注册 PRD 和非回滚 ARCH 并检查新增事件 | `run/dryrun/T07-C-02.out`、`run/02-target-tests.out` | 修好 |
| R04 | EP-14/15、W-25/26/38–41 | 合法 CLI 实跑放行和受阻夹具；拒绝码与事件不变都是断言 | `run/dryrun/T08-C-16.out`、`run/dryrun/T08-C-17.out`、`run/negatives/summary.json` | 修好 |
| R05 | T08/C-15 | 固定快照的外层和机器块都是 rev33；重算内容哈希并对照已验证的 seq244 | `run/dryrun/T08-C-15.out` | 修好 |
| R06 | T07、W-31、T08/C-10 | `ledger#main` 归 DRW-0002/T09，只消费；T07 的边只认 `ledger_core#verify_chain`，不登记移交 | `run/dryrun/T08-C-10.out`、`run/negatives/W-31.out`、`run/03-schema-owner.out` | 修好 |
| R07 | T03/C-04、T08/C-05、C-08、C-14 | 临时根实跑 `plan --check` 验证注册 rev2 exit 0、未注册 rev3 exit 2、差异恰好两行。真实根：注册前 exit 2、差异恰好两行（`run/plan-baseline.json`）；注册后由督导复跑，见 `post-register.md` | `run/04-plan-diff.out`、`run/dryrun/summary.json`、`run/claims-baseline.json` | 未验（注册后复跑） |
| R08 | W-09、负例汇总 | 从真实 CLI 输出或成功断言的实际值取码，退出码和观察码须同时匹配。W-09 实际返回 `E_CLAIM_SHAPE` | `run/negatives/W-09.out`、`run/negatives/summary.json` | 修好 |
| R09 | W-31、34、35 | 坏链可到 `verify_chain`；收口 hold 经 `_hold_gap_rows` 出唯一结构化缺口；过期进度通过派生前检查后才报差异，与 W-07 的 BOM 输入分开 | `run/negatives/W-31.out`、`run/negatives/W-34.out`、`run/negatives/W-35.out` | 修好 |
| R10 | T01/C-04、T08/C-03 | 只断言可重建且不写；现存投影 2 条，派生 17 条，不声称一致 | `run/dryrun/T08-C-03.out` | 修好 |
| R11 | `confirmation`、T08/C-11 | 签字前核对 seq277 的 rev3 授权、干跑双摘要及零失败负例；只允许 C-11 因 `E_PLACEHOLDER_MISSING` 单项 pending（实际退出 2，`ok: false`）。签字时核对规范化哈希不变，写 `confirm.md` 和 `run/sign-state.json`；后续 build 先比对签后 Markdown SHA-256。评审落盘后由督导复跑并记 `run/06-post-review-check.out` | `run/build_rev3.py`、`run/dryrun/summary.json`、`run/negatives/summary.json`、`run/08-build-help.out` | 待督导签字；C-11 未验 |

## 判据与边界

- **AC-115 / REQ-96、REQ-97**：旧正例在缺记录时允许注册，与已注册 AC 的“缺签字或影响面即拒”冲突。现在 `arch_register.register_file` 在写快照和事件前调用 `arch_impact.check_rollback_record`，从已验证事件定位上一件 ARCH，以候选正文校验 diff，不把下游 `major` hold 当作注册门。幂等重放不追加，也不追溯新规则。其它 `rollback_of` 用例是形状或已注册状态夹具，不走新回滚注册。
- **码表**：`E_CLAIM_SHAPE`、`E_PROGRESS_STALE` 是既有 CLI 输出，之前不在 wiring 闭集。`claims.py`、`plan.py` 公开各自实际发码常量，`code_registry.py` 纳入闭集，未发明拒绝码、未改变 CLI 退出码。只改测试无法让图纸合法引用这两个实际码。
- **固定 PRD**：seq244 登记的是 `prd_hash`，不是快照文件字节 SHA。对快照的 `machine` 去掉 `confirmation`，调用仓库 `canonical.prd_hash` 作规范化 JSON SHA-256；结果须等于快照外层 `prd_hash` 和 seq244 的 `payload.prd_hash`。同时记录独立文件字节 SHA-256。
- **真实根 strict claims**：CLI 退出 `2`，恰为 `E_CLAIM_SHAPE`、`E_CLAIM_STALE`、`E_REQ_NO_CLAIM`；116 条 `(code, path)`（含重复计数）也须精确匹配同轮改图前基线。涉及 REQ-140–152 的旧债，不声称 strict 通过。基线 SHA-256：`60352463f66654ff86a5556c9d5f2948d4c4b32b0b6e69b889c16814ecc38d07`。
- **接线口径**：W-11 并入 W-31；W-24/29/30/32/37 无真实调用链，删除其虚假覆盖。W-36 改指实际 `scan_report` 并读取 CLI JSON，不再拿 hash mismatch 冒充 `scan_impact`。入口仍为 15，wiring 41 → 35。保留的单测型负例只有实际值和该测试断言值相交的码能被记录；不读取图纸码决定测试输出。
- **不做 / 顺延**：全量 `unittest discover`、独立评审、正式注册由督导另做。`docs/PROGRESS.md` 判据不放宽、不写回；ARCH 索引差异仅报告，维护不在本轮。M2 缺口清单中的历史收口、属主移交与 PRD/ARCH 契约不重开。本轮未验项及下一步见 `report.md`。

## C3C-4 独立复评 r1 返工（F01–F05）

| 项 | 改法 | 证据 | 结论 |
|---|---|---|---|
| F01 | 只在**新回滚**的快照写入前，从账本定位回滚目标和最近的已注册比较基线，核验两者快照及哈希，再按历史正文与当前候选重算 diff。 | `run/dryrun/T01-C-02.out`、`run/02-target-tests.out`：首个 ARCH 即回滚、目标有文件但无事件、目标缺快照或损坏、基线缺快照，均报 `E_IMPACT_HOLD`，无候选快照、无新增事件；目标有效后新回滚成功。删旧目标快照后，已登记同内容的**幂等重放**仍返回原事件，不追加。 | 已修并实测；新回滚与重放分开验证。 |
| F02 | W-23 从实际 `impact status` CLI 进入 `arch_impact#status`；W-27/W-28 用可注册 PRD 候选走 `prd register`，端点与属主声明对齐 `prd#_review_gate`，W-28 经 legacy `require_record`。 | `run/negatives/W-23.out`：CLI exit 2、`E_IMPACT_SHAPE`；`W-27.out`、`W-28.out`：各断言 PRD CLI exit 2、账本事件不变，依次观察到 `E_PLACEHOLDER_MISSING`、`E_REVIEW_RECORD_STALE`。后两条的外层断言脚本 exit 0。三条观察码均在输出与 `run/negatives/summary.json` 对得上。 | 已修并实测；拒绝均不新增 `prd.registered`。 |
| F03 | W-15/W-18 的 `e2e.cmd` 都改为 `codist.arch rebuild --dry-run`。 | `run/dryrun/W-15-e2e.out`、`run/dryrun/W-18-e2e.out` 各实跑一次，均 exit 0、输出可重建 17 个版本；真实 `arch/REGISTRY.json` 前后 SHA-256 均为 `cbbc59ef86eb72d2f6c6d7753b550744189d00a448f3472529436eaad55e7576`。 | 已验证**只读，不改真实索引**；未声称现存 2 条与派生 17 条一致。 |
| F04 | 提取候选集前校验嵌套 diff：增删与受影响集合必须是字符串数组，`relayered` 必须是带字符串 `id` 的对象数组。 | `run/dryrun/T01-C-02.out`、`run/02-target-tests.out`：真实新回滚入口收到 `components.added=[{"id":"review"}]`，稳定返回 `E_IMPACT_HOLD`，无异常、无候选快照、无新事件。 | 已修并实测。 |
| F05 | 正文 `created` 区分原有 8 份任务收据、`tests/test_artifact_review.py` 和 rev3 新增的 `tests/drw0014_rev3_probes.py`；模块数按机器块生成。 | `drawings/DRW-0014.md` §2、§2.1 对照 `declarations.created`（10 项）和 `architecture.modules`（21 项）。 | 正文与机器块一致。 |

旧签字、对应 Markdown 及其绑定的两份摘要和逐项输出保留在 `superseded-r1/`，三份原始摘要哈希已复核。当前稿**未签、未注册**。`T08-C-11` 仍因缺同版评审而 pending；真实根 `plan` 注册后未验，均未计作通过。
