# M7B T6C 收口与清债回执

**STATUS: pass**

**结论**：三条收口债（`M7B-CLOSE-B/C/D`）与 B-07 评审债已全部清零；`DRW-0022` rev2 已通过独立只读评审与官方 `drawing amend --reason repair --of 1` 注册（账本 **seq 309**）；`codist.closure check --milestone M7B --json` 实跑 **gaps = 0 / exit 0**；`codist.closure confirm --milestone M7B` 已落账 **`milestone.closed`（seq 310）** 并覆盖生成正式 `docs/closure/M7B.json`（`status="closed"`、`not_an_event=false`）；收口后 `codist.plan --write` 与 12 道终验门禁全部实跑 **exit 0**（全量 **3455 tests OK / skipped=3**，收口后复跑 `closure check` `gaps=0`、`closed=true`、`event_digest_matches=true`）。已单次提交 **`a8957ae`**（完整哈希 `a8957ae2ec3b090236a48e616163fe467b5dfa70`）。

---

## 1. 三条收口债与 B-07 评审债处置

| 债号 | 改法 | 实测依据 | 证据命令与退出码 |
|---|---|---|---|
| **M7B-CLOSE-B**（4 条缺口） | `src/codist/closure.py` 的 `EVIDENCE_TIMEOUT` 由 `30` 调至 `120`（行号注释写明依据；文件总行 1438 ≤ 1440 上限）；`tests/test_closure_idempotent.py` 新增 `test_gate_liveness_and_suite_timeouts_cover_measured_runtime` 断言 `GateLiveness` 获 `>= int(68.7 * 1.5)` | `tests.test_gate_liveness.GateLiveness` 实测 ~68.7s，原 30s 超时致 AC-181/c5、T05/C-01、T05/C-02、T06/C-07 无退出码 | `unittest tests.test_closure_idempotent` **0**；`closure check` 4 条缺口全清 **0** |
| **M7B-CLOSE-C**（1 条缺口） | `src/codist/closure.py` 的 `SUITE_TIMEOUT` 由 `600` 调至 `1800`（注释写明全量实测秒数）；同单测补断言 `unittest discover` 获 `>= int(1132 * 1.5)` | 全量 3454–3455 tests（`unittest discover -s tests -t .`）实测 970–1203s，原 600s 超时致 T06/C-10 无退出码 | `unittest discover -s tests -t .`（3455 tests，1202.5s）**0**；`closure check` T06/C-10 **0** |
| **M7B-CLOSE-D**（1 条缺口） | 产出 `DRW-0022` rev2：仅将 T06/C-19（及 X-06 描述）从同根自指 `codist.closure check --milestone M7B` 改为非自指收口门单测 `{python} -m unittest tests.test_gate_decoupling.DebtDue.test_c3`，同步 `revision: 1→2`、`architecture.arch` 钉至已注册 `ARCH-0001 rev28`（`4f597d58...`）与 `confirmation`；保留 rev1 归档 `drawings/archive/DRW-0022.rev1.md` 并于 `dispatch/DRW-0022/dry-run.md` 追加 rev2 干跑（缺口 #8）；其余任务/scope/forbidden/wiring/handover 一律未动 | `DebtDue.test_c3` 在隔离临时根验证三表双锚与 RUN-DEBT 收口门（实跑 0.98s），过 `machine_cmd_verdict` 且无 `self_skipped` | `unittest tests.test_gate_decoupling.DebtDue.test_c3` **0**；`drawing check --stage list` **0**；`drawing amend --reason repair --of 1` **0**；`impact_cone check` **0** |
| **B-07 评审债** | 走 `codist.review request --type drawing --artifact drawings/DRW-0022.md --review-id DRW-0022-rev2`（账本 **seq 308**）→ 独立只读研究子代理复核（报告 `dispatch/M7B/T6C/drw0022-rev2-review.md`）→ 落 `reviews/DRW-0022.rev2.review.json`（`codist/review@2`，`pass-with-notes`，P0/P1/P2=0、P3=1）→ 更新 `reviews/REVIEW-DEBT.json` 中 `DRW-0022` 条目为 `reviewed`（不重排其他 25 条）→ 同步 `tests/test_review_debt.py`、`tests/test_review_debt_retro.py` 与 `tests/fixtures/slice-digest/history-golden.json`（总计 51→52 份） | 独立复核确认 rev1→rev2 仅 4 处机器块变更，REQ-153..157 / AC-179..183 / T01..T06 / `#01..#05` 全覆盖；P3 仅提示顶部散文沿用 T0 草稿措辞（非机器权威，不阻塞） | `codist.review check --type drawing` **0**；`codist.review_debt check`（26 条，未清 **0** 条）**0** |

---

## 2. `DRW-0022` rev2 注册路径与账本事件

- **注册路径**：`codist.review request`（seq 308）→ 独立评审落 `reviews/DRW-0022.rev2.review.json` → `codist.review check --type drawing`（exit 0）→ `codist.drawing check drawings/DRW-0022.md --stage list`（exit 0）→ `codist.drawing amend --reason repair --of 1 drawings/DRW-0022.md`（exit 0，自动注册并生成 `drawings/DRW-0022.rev2.json`、更新 `drawings/REGISTRY.json` 至 131 条、落 `drawing.validated` seq 309）。未触发对齐流（`PRD-0001.rev36__ARCH-0001.rev28.json` 为 `impact@1 minor` 且 M7B 授权有效、`check_hold == []`）。
- **收口账本流水（均由官方工具写入）**：
  - `seq 308`：`review.requested`（`DRW-0022-rev2`）
  - `seq 309`：`drawing.validated`（`DRW-0022` rev2，`drawing_hash=3a16d9e5...`）
  - `seq 310`：`milestone.closed`（`M7B`，`evidence_digest=b736082c40da789aa1e57fb07022196d5f1388638099fca334a389d12840ad1c`，`at=2026-11-22T15:37:11.784Z`）
- **收口检验计数**：`closure check --milestone M7B --json` 收口前（`dispatch/M7B/T6C/closure-check.json`）与收口后（`dispatch/M7B/T6C/gates/09-closure.json`）均 **`gaps = 0`**、**`self_skipped = []`**；收口后 **`closed = True`**、**`event_digest_matches = True`**；正式投影 `docs/closure/M7B.json` 为 `status="closed"`、`ledger_seq=310`、`not_an_event=false`。
- **同步项**：`tests/test_next_stage.py` 按 M7B 收口后的真实根事实更新为 M8 出图阶段（同 M7 收口 `c4b6e03` 做法，非放宽断言）；`docs/TODO.md` 仅更新 M7B 段（T6 勾 `[x]`）；`docs/PROGRESS.md` 由 `codist.plan --write` 刷新。

---

## 3. 12 道终验门禁实跑退出码（收口后全绿）

| 道 | 命令 | 退出码 | 证据文件 / 实跑摘要 |
|---|---|---:|---|
| 1 | `python -m unittest discover -s tests -t .` | **0** | `dispatch/M7B/T6C/gates/01-full-suite.out`（3455 tests, 1202.5s, OK, skipped=3） |
| 2 | `python -m codist.prd check prd/PRD-0001.md` | **0** | `dispatch/M7B/T6C/gates/02-prd.out` |
| 3 | `python -m codist.sources check --prd prd/PRD-0001.md` | **0** | `dispatch/M7B/T6C/gates/03-sources.out`（全部章节有判定） |
| 4 | `python -m codist.claims check --prd prd/PRD-0001.md --strict` | **0** | `dispatch/M7B/T6C/gates/04-claims.out` |
| 5 | `python -m codist.arch check arch/ARCH-0001.md` | **0** | `dispatch/M7B/T6C/gates/05-arch.out`（0 阻塞、无 `W_ARCH_PLANNED_MATERIALIZED`） |
| 6 | `python -m codist.milestones check` | **0** | `dispatch/M7B/T6C/gates/06-milestones.out` |
| 7a | `python -m codist.impact check` | **0** | `dispatch/M7B/T6C/gates/07a-impact.out`（`rev36__rev28` 可用） |
| 7b | `python -m codist.impact_cone check` | **0** | `dispatch/M7B/T6C/gates/07b-impact-cone.out`（全仓通过） |
| 8 | `python -m codist.doctor` / `--skills` | **0 / 0** | `08a-doctor.out` / `08b-doctor-skills.out`（0 `SKILL_DRIFT`） |
| 9 | `python -m codist.closure check --milestone M7B --json` | **0** | `dispatch/M7B/T6C/gates/09-closure.json`（`gaps=0, closed=true, event_digest_matches=true`） |
| 10 | `python -m codist.plan --check` | **0** | `dispatch/M7B/T6C/gates/10-plan.out`（与派生一致） |
| 11a | `python -m codist.portability check --all` | **0** | `dispatch/M7B/T6C/gates/11a-portability.out`（清理 0 / 冻结 74） |
| 11b | `python -m codist.ledger verify --full` | **0** | `dispatch/M7B/T6C/gates/11b-ledger.out`（全链验证通过） |
| 12 | `python -m codist.review_debt check` | **0** | `dispatch/M7B/T6C/gates/12-review-debt.out`（26 条，未清 **0** 条） |
| 附 | `codist.review check --type drawing` / `drawing registry rebuild --check` | **0 / 0** | `extra-review-check.out` / `extra-drawing-registry.out`（131 条一致） |

---

## 4. 提交哈希与未决项

- **单次提交**：`a8957ae`（`a8957ae2ec3b090236a48e616163fe467b5dfa70`，37 files；精确逐文件暂存，未碰 `prd/**`、`arch/**`、`drawings/DRW-0016.md`、`dispatch/M7B/OPS-LOG.md` 与 `docs/TODO.md` 非 M7B 段）。
- **工具必要附带文件（显式留痕）**：① `drawings/archive/DRW-0022.rev1.md`（逐字节归档 `HEAD:drawings/DRW-0022.md`，供 `impact_cone_inputs` 核验钉死的 `drawing:DRW-0022.rev1` 输入快照）；② `dispatch/DRW-0022/dry-run.md`（保留 rev1 全文前缀，文末追加 rev2 缺口 #8 处置以满足 `E_DRY_RUN_OPEN`）；③ `drawings/REGISTRY.json` 与 `ledger/current.jsonl`（由官方工具 `drawing amend`/`review request`/`closure confirm` 写入）。
- **未决项**：无阻塞项。`DRW-0022.md` 顶部散文沿用 T0 草稿措辞留作非阻塞 P3 提示（owner=supervisor, due=2026-12-31）；本轮改动按要求未自行发起 astra 评审，待督导派独立评审 worker 复核。
