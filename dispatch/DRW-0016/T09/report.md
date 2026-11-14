STATUS: done

# DRW-0016 / T09 报告：输入绑定、coverage 与 stale

## 1. 结论

- `src/codist/review_store.py`（新）：按 `(kind, id, rev)` 读**已注册字节**并算哈希；
  “已注册”= 账本注册事实 ∪ 注册投影，孤立快照/工作稿一律拒。PRD / ARCH / 图纸的
  内容哈希与注册表、账本事件交叉核对；图纸还核 `drawing.validated.json_hash`。
- `src/codist/review_checks.py`（新）：`bind_inputs(root, report, scope)` 一处判定
  输入绑定、stale 与 coverage；`review.py` / `dispatch.py` / `prd_registration.py` /
  `closure.py` 可直接 import。AC-154 的 c1…c4 全部有真断言。
- `src/codist/review_schema.py` / `review.py`：复用 T08 的 `@2` 与同一条
  `registered_content_hash`，不在 CLI 层写第二份。
- `tests/review_checks/bind_inputs/probe.py`：永久红收据，按图纸 `expect_exit=1` 退 1，
  文案逐字 `test_c1 期待缺 input 哈希被拒，review_checks#bind_inputs 尚未实现，AC-154/c1`。
- 全量测试 **2789 tests / OK**；合批门 90k…98k 全 exit 0。

## 2. 证据（最终代码，k 系列）

| # | 命令 | 退出 | 证据 | 对应 AC |
|---|---|---|---|---|
| 01k | `py -m unittest tests.review_checks.bind_inputs.probe` | **1（期望）** | `run/01k-bind-probe.out` | AC-154/c1 红收据 |
| 02k | `py -m unittest tests.test_m6_review.ReviewInput -v` | 0 | `run/02k-review-input.out` | AC-154/c1–c4 |
| 03k | `py dispatch/DRW-0016/T09/run/_stale.py` | 0 | `run/03k-stale-repro.out` | AC-154/c2/c4 的哈希与 coverage 对照 |
| 90k | `py -m unittest discover -s tests -t .` | 0 | `T08-T09/run/90k-unittest-all.out` | `Ran 2789 tests` / `OK` |
| 98k | `py -m unittest tests.test_review_channel` | 0 | `T08-T09/run/98k-review-channel.out` | T02 兼容（28 条） |
| 91k–97k | `plan --check` / `claims check` / `drawing registry rebuild --check` / `drawing check DRW-0016` / `prd check` / `review_debt check` / `doctor --skills` | 0 | `T08-T09/run/91k…97k-*.out` | 合批门 |

评审前后制品哈希（`_stale.py`）：`2468eebe…`（479 字节，`ok=True`）→ `79a39867…`
（488 字节，`ok=False` / `stale=True` / `E_REVIEW_RECORD_STALE`）；coverage 四个面
（anchors / req_refs / ac_refs / tasks）对 `scope` 逐项覆盖、无缺项。

## 3. coverage 对照（scope 逐项核）

| scope 面 | scope 项 | 报告 coverage | 结果 |
|---|---|---|---|
| anchors | `codist/2026-11-11-m6-review#03` | 同项 | 覆盖 |
| req_refs | `REQ-128`、`REQ-129` | 同两项 | 覆盖 |
| ac_refs | `AC-153`、`AC-154` | 同两项 | 覆盖 |
| tasks | `DRW-0001/T01` | 同项 | 覆盖 |

负例：coverage 只写 `AC-153`（再加 scope 外的 `AC-999`）→ `E_FIELD_MISSING:
/coverage/ac_refs`；`scope=None`、scope 四个面全空、scope 字段显式 `null`、scope 数组
含坏项 → 分别被拒（`/scope` 或 `/scope/<field>`），不拿报告里的 coverage 自证。

## 4. 评审计数

| 轮次 | P0 | P1 | P2 | 结果 |
|---|---|---|---|---|
| r1 | 0 | 6 | 3 | 修完 |
| r2 | 0 | 4 | 2 | 修完 |
| r3 | 0 | 3 | 1 | 修完 |
| r4 | 0 | 3 | 1 | 修完 |
| r5 | 0 | 3 | 1 | 修完 |
| r6 | 0 | 1 | 1 | 修完 |
| r7 | 0 | **1** | 0 | 见 §5 |

r7 的唯一 P1 属**账本 schema 变更**（给 `milestones.confirmed` 增加与 revision 绑定的
计划正文摘要），本轮可写面不含 `ledger_shapes.py` / `ledger_core.py` / `milestones.py`；
已按 worker 规矩写 `dispatch/DRW-0016/T08-T09/propose.md` 并停在该项，不越权改合同。

## 5. 已知边界

- PRD / ARCH / 图纸：字节哈希 + 内容哈希 + 账本事件交叉核对，改内容后重绑会被拒；
  pin 必须是最新已注册 revision（历史 pin 不参与放行，与“历史图纸钉旧 PRD”是两条门）。
- 里程碑计划：pin + `milestone_count` / `requirement_count` 已对账；等量正文修改的
  独立摘要缺口见 §4 与 `propose.md`。
- `review_store` 的 ARCH 已注册字节是 `arch/<id>.rev<n>.md` 快照（任务书写的
  `arch/ARCH-0001.rev17.json` 不存在）；`milestones` 的计划是单文件
  `docs/plan.milestones.json`（id=`PLAN`）。
- `bind_inputs` 只判输入/覆盖/stale，不重算 rubric 质量；质量结论归后续评审任务。
