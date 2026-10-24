# R15 批次：DRW-0002 rev15（合同修订）

> 结论：**rev15 已注册**（账本 seq 61，`drawing_hash = 3e0cc28cdeb65ac312fd7c3eb487e94c150538a5a664f225d61a7847b744e336`，`schema = codist/drawing@2`），PRD 仍 **rev11**（不改的理由见 §4）。
> 时间：2026-10-25 00:05 +08。执行：督导（`drawings/**` 只由督导写；本批次没有派工）。

## 1. 这一批改了什么（8 处，全部是口径与账）

| # | 改动 | 为什么 |
|---|---|---|
| 1 | T07 D-01：三条关系判据的口径写进 `shape`（签名=模块+首个非选项 token；闭包=depends_on 与 task_accepted 传递；触达=wiring 端点 `module#attr` 左半） | T07 的口径原先只在任务书里，合同没写 → "一个事实一个权威"缺位 |
| 2 | T07 D-02：干跑记录的机器格式（缺口编号行、处置表、多表汇总从严、稿次 token/前 8 位） | 同上；且 `rev1` 曾命中 `rev10` |
| 3 | T07 D-03：baseline 约束**对 @1/@2 都判** | T07 曾擅自给 `@1` 开豁免（第 11 轮 p1） |
| 4 | T06 `writes` += `docs/PORTABILITY-EXEMPTIONS.json` | T06 每轮重算豁免表都会在自审里留一条"授权但声明不到" |
| 5 | `ceilings.ratchet_exceptions`（4 条：`ownership.py` 898、`prd_revision.py` 455、`tests/test_prd_revision.py` 1130、`tests/test_ownership.py` 417；owner=supervisor，due=rev16）+ `ratchet_semantics` | R1 要求越线例外必须有 owner 与到期日；此前只是散记在收据里 |
| 6 | DEC-23…DEC-28 六条五段记录 | 把 G-29/G-31/G-32/G-33/G-34/G-35/G-37 与 `dispatch/**` 属主口径逐条定死，实现统一归 rev16 |
| 7 | `schema` 由 `@1` 改 `@2` | 注册门禁要求：任何新 `(drawing_id, revision)` 首次注册必须 `@2`（DEC-03 的"顺序"） |
| 8 | 计数与版本字面量：`本图 28 条记录`、`DEC 28`、`rev1…rev14（历史版本，不含 rev15）` | 干跑第 14/15 条 p1 |

## 2. 干跑与门禁（全部实证）

- 干跑：**独立只读评审**（codex，无出图上下文）对 rev15 候选稿报 **8 条 p1 + 3 条 p2**；逐条处置写在 `dispatch/DRW-0002/dry-run.md` §七（缺口编号 14–24，处置表 11 行）。
- 处置结果：3 条直接改文本；5 条把"现状与要求的偏差"登记成 **G-39…G-42**（owner=supervisor、到期 rev16），**不在合同里声称已满足**。
- 门禁：`--stage list` → `pass`；`drawing check drawings/DRW-0002.md` → `pass`（注册）；`drawings/DRW-0001.md` → `pass`；`ledger verify --full` → 0（**61 条事件**）；`plan --write` 后 `plan --check` → 一致；`portability --all` → `清理 0 处，冻结 69 处`；`prd_revision scan --root .` → `pass`；`prd check` / `sources check` / `milestones check` → 0。

## 3. 处置后仍开着的（诚实清单）

| 项 | 说明 | 归属 |
|---|---|---|
| G-39 | 模块触达按 `path_prefix` 归并，REQ-43 要求逐模块 | rev16（T01/T07 范畴） |
| G-40 | 干跑门禁不判"记录先于 `confirmation.at`"（无可信时间源） | rev16 |
| G-41 | "缺口与记录一起遗漏"时没有对象可判（缺缺口清单的稳定 id） | rev16 |
| G-42 | `ratchet_exceptions` 只有记录，没有消费方（增长/到期不自动拒） | rev16 |
| #16 / #33 | `ownership#check_registration`、`ownership#write_owners`、`prd_revision` 对 registry/ledger 的调用边仍未以 `authority_of`/wiring 形式登记（代码在调、合同没写） | rev16 |
| G-29/G-31/G-33/G-34/G-35 | 口径已定（DEC-23…DEC-25），实现未跟上 | rev16 |
| G-32 | 首版是否强制钉最新：DEC-26 定"要判"，实现仍收窄 | rev16 |
| G-37 | `drawing_checks._portable` 缺左边界（文档仍是原句，不许为过门禁改事实） | rev16 |

## 4. 为什么 PRD 不动（rev12 不做的理由）

这轮攒下的缺口逐条看**都不是需求变更**：

- **G-30（10 个必填字段没认领）**：REQ-42 原文已写"图纸的每个必填字段必须有至少一条 REQ 认领，否则报 `E_FIELD_NO_REQUIREMENT`"——缺的是 `checklist.FIELD_REQUIREMENTS` 这张表（实现），不是需求。
- **AC-79 无判据（G-31）**：AC-79 的 `verify` 已指向 `tests.test_decision_record`，是判定面不够宽，不是判据不存在。
- **G-33/G-34/G-35**：REQ-20 的验收口径已覆盖"版本绑定与失效"，缺的是输入完整性与字段投影。
- **G-37**：REQ-05 要求"命令一律 `{python} -m …`、内容不得出现盘符"——URL 不是盘符，这是 `_portable` 正则过宽。

按"改 PRD 会把实现缺口写成需求变更"的原则，rev12 不做；若后面发现某条确实要改需求，再单开一次 PRD 修订并走 `sources`/`prd` 门禁。

## 5. 现场状态

- 测试：**735 tests OK / 0 skip**（rev15 注册未改代码）。
- 账本：61 条事件；`drawings/REGISTRY.json` 已含 rev15；产物 `drawings/DRW-0002.rev15.json`。
- 下一步：T08（PRD 侧契约）→ T09（账本封套）→ T10（收口）；DRW-0001 rev24 与 M1 收口仍等 AC-05 `capability.denied` 与 operator 签名。
