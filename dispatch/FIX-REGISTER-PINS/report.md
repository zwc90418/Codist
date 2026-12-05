STATUS: done

# FIX-REGISTER-PINS 回执：统一注册门的 `@2` 判定 + 解开「先评审后注册」死锁

## 0. 结论

- `arch` / `milestones` / `drawing` 三处注册门现在接受 `codist/review@2` 报告；判定
  只有 `review_checks.gates` 一处。
- 死锁由 `gates(required_pins=...)` 解开：新版本注册前，必需上游 pin 来自**本次机器块
  自己声明的 pins**，不再读“还没写出来的已注册快照”。
- PRD 注册门改为调用共享模块，行为不变；`tests/test_prd_register_review_gate.py`
  t1–t7 原断言全绿（28 tests OK，含另两个 PRD 套件）。
- 新增 `tests/test_review_record_gate.py`：24 条，覆盖 t1–t12 与 7 条自评审反例。
- 全量：2918 tests / 20 failures（406.187s）。逐条归因见 §4：19 条是**并发操作员
  工作树状态**或既有 `@2` 迁移遗留；1 条（`test_audit_fixes.test_c6`）是本轮行为的
  直接结果——它的夹具是一份**假** `@2` 报告，按合同被正确拒绝；硬规矩 1 不允许改该
  测试。
- 自评审 6 轮（r1–r6）；按督导指示不再新增轮次，验收以 **r5** 为基准——r5 的唯一
  P1（整类无事件回退）已在白名单内修复并加 `t4g`，`codex-r6.md` 是修复后复核
  （0/0/0）。r4 的第 2、3 条（投影/事件冲突的统一裁决）作为**已知边界**单列 §6，
  未越界实现。

## 1. 改动清单（file:line）

| 文件 | 改动 |
|---|---|
| `src/codist/review_record_gate.py`（新） | `gate()`（:135）唯一入口：`@2` 造独立 artifact → `review_checks.gates(...)["registration"]`；legacy → `require_record`（:194）。`_artifact()`（:78）用调用方首次读入的 `snapshot` 或读 `path`，根外路径 fail-closed。`pins` / `scope` / `snapshot` 支持零参函数，**只在 `@2` 路径求值**；`GateInputsUnreadable`（:53）把读取失败转 findings。 |
| `src/codist/review_checks.py` | `gates(..., required_pins=None)`（:1416/:1423）；`_check_claimed_binding(..., required_pins=None)`（:1651），显式 list 逐条走 `_required_pin_missing`（:1740–1755），不再调 `registered_upstream_pins`；`_check_pins(..., require_events=False)`（:239）以账本事件为真值、投影只交叉核对，注册门路径 `require_events=True`（:1733）；新增 `_event_registrations()`（:159，同 rev 冲突 hash 拒绝）、`_event_kind_present()`（:222）、`_explicit_pin_problem()`（:453）；`_check_artifact_content()`（:372）加被评制品自身的冲突检查；`binding_report()`（:1784）对“本次要确认、还没有 `milestones.confirmed`”的 plan rev 跳过计划绑定（已注册 rev 不变）。 |
| `src/codist/arch_register.py` | `load()` 拆出 `load_text()`（:64），注册入口一次 `read_bytes()`（:45/:228/:373），同一份 bytes 既校验又交门；`_placeholder_findings()`（:241）改调共享门；`_upstream_pins()`（:274）取 `block["prd"]`；`_review_scope()`（:297）= 本版 components 并集 − **账本事件确认的**上一已注册 revision 并集（投影只交叉核对、上一版快照按事件 hash 重算、冲突事件拒绝）。 |
| `src/codist/milestones.py` | `_review_gate()`（:579）改调共享门；`_upstream_pins()`（:618）= `block["prd"]` + `block["arch"]`；`_review_scope()`（:634）= 所有里程碑 `req_refs` 并集；`confirm` 一次 `read_bytes()`（:827）并把原始 bytes 传门；打印 findings 时容忍无 `fix` 的 `@2` 结果（:851/:883）。 |
| `src/codist/drawing_arch_pin.py` | `check_impact_gate` 的评审占位段改调 `_review_findings()`（:555）；`_review_pins()`（:649）= 顶层 `prd` + `architecture.arch`（沿用 `{arch_id,revision,hash}`）；`_review_scope()`（:669）= 任务 `traces` 的 REQ/AC 并集 + `task_id` 列表；`_reviewed_drawing_bytes()`（:593）在 `@2` 路径读 `drawings/<id>.md` 并要求其机器块与提交块 `drawing_hash` 相同（评审 A、提交 B 被拒）。 |
| `src/codist/prd.py` | `_review_gate()`（:418）改调共享门；`_review_scope()`（:466）保留原 REQ/AC 范围、`now=confirmation.at`；删除被共享模块取代的 `_review_artifact` / `_review_checks_gate`；`hashlib` import 移除。 |
| `tests/test_review_record_gate.py`（新） | 24 条（t1–t12 + t1b–t1e / t2b / t4b–t4g / t8b）。 |
| `dispatch/FIX-REGISTER-PINS/**` | `review-task-r1..r6.md`、`codex-r1..r6.md`、`gates.log`、`run/full-suite.txt`、`run/real-gate-probe.py`、`run/closure-probe.py`。 |

## 2. `required_pins` 如何解开死锁（关键 diff）

`review_checks._check_claimed_binding`（:1740 起）：

```python
if required_pins is not None:
    for pin in required_pins:              # 本次机器块自己声明的上游
        _required_pin_missing(pin, input_value.get("pins"), findings)
elif kind != "prd":
    required = review_store.registered_upstream_pins(   # 旧口径：只读已注册快照
        root, str(kind), str(identifier), int(revision or 0),
    )
    ...
```

四处接线（全部由本次机器块算，不猜、不读未写出的快照）：

```python
# arch: block["prd"]
pins = [{"kind": "prd", "id": p["id"], "rev": p["rev"], "hash": p["hash"]}]
# milestones: block["prd"] + block["arch"]
pins = [{... "prd"}, {... "arch"}]
# drawing: block["prd"] + architecture.arch
pins = [{... "prd"}, {"kind": "arch", "id": arch["arch_id"],
                      "rev": arch["revision"], "hash": arch["hash"]}]
# prd: 没有上游
pins = []
```

`review_record_gate.gate` 把 `pins` 透传为 `required_pins`；`review_checks` 在
`required_pins is not None` 时同时启用 `_check_pins(require_events=True)`：注册门的
每个上游 pin 必须有账本注册事件，投影不能补造（`test_t4g`）。这样新版本（ARCH rev18 /
MILESTONES rev23 / 新图）在注册前就能用自己的机器块声明通过 pin 完整性，不再回落到
“读已注册快照 → 没有记录 → 先注册该版本再评审”的死锁。

只读探针（`run/real-gate-probe.py`，不注册、不写盘）在真实仓库上的结果：

```
load_blocking: []
scope_req_count: 13
scope_req_refs: ['REQ-140', ..., 'REQ-152']
pins: [{'kind': 'prd', 'id': 'PRD-0001', 'rev': 32, 'hash': 'ce1a57...'}]
gate_findings: []
```

即 `reviews/ARCH-0001.rev18.review.json` 的真实内容可通过共享门；操作员随后在
账本里落了 `arch.registered`（rev18，`at=2026-11-15T18:16:27Z`）——这条是操作员跑的，
不是 worker 跑的。

## 3. 测试结果（真跑；`gates.log` 已按命令追加）

### t1–t12（`tests/test_review_record_gate.py`，24 tests OK）

| 用例 | 断言 | 结果 |
|---|---|---|
| t1 | `@2` pass、rev18 类新版本未注册、pin 指向已注册 PRD → `arch_register.register_file` 成功，账本恰好多一条 `arch.registered`，出现 rev2 快照 | OK |
| t1b | CRLF 源文件的原始 bytes 就是报告绑定字节 → 不误报 stale（r1 P2） | OK |
| t1c | 上一版 ARCH 快照只改 `title`（`req_refs` 不变）→ 差集复核拒绝、无事件（r1 P1） | OK |
| t1d | 投影+快照伪造 rev2（账本无事件）→ 不能缩小差集；拒绝 `/coverage/req_refs`（r2 P1） | OK |
| t1e | 同一 rev 两条不同 `arch_hash` 事件 → 拒绝、无事件（r3 P1-A） | OK |
| t2 | `@2` 带未闭环 P1 → `E_MILESTONE_NOT_READY`（来自 gates），无 `E_REVIEW_RECORD_INCOMPLETE`，无事件 | OK |
| t2b | `@2` 带未闭环 P0 → 同一张档位表 `E_MILESTONE_NOT_READY`，无事件 | OK |
| t3 | `input.artifact.sha256` 与文件字节不符 → `E_REVIEW_RECORD_STALE`，无事件 | OK |
| t4 | 报告缺 prd pin / hash 与已注册 PRD 不符 → pin 判定拒绝（`/input/pins*`），无事件 | OK |
| t4b | 显式必需 pin `rev=True` / `hash=[]` / `kind=[]` / `kind={}` / 缺键 → 结构化拒绝，不抛 `TypeError`（r1/r2 P2） | OK |
| t4c | 报告侧坏 pin（`hash=[]`）→ 结构化拒绝、不 crash、无事件（r2 P2） | OK |
| t4d | 账本只有 PRD rev19，投影+快照伪造 rev20，pin rev20 → 拒绝（r3 P1-B） | OK |
| t4e | 账本有 PRD-0001，PRD-0002 只有投影+快照 → 拒绝（r4 P1） | OK |
| t4f | 被评 PRD 自身同 rev 冲突事件 + 空 pins → `bind_inputs` 拒绝（r4 P1-3） | OK |
| t4g | 整类无 `prd.registered`、仅投影+快照，真实 `arch_register.register_file` → 拒绝、无事件/快照（r5 P1） | OK |
| t5 | 本版 components 无新增 REQ（差集空）→ 拒绝 `/artifact/scope` | OK |
| t6 | 新 plan rev 未确认 + `@2` pass → `milestones confirm` 成功、写事件与产物 | OK |
| t7 | 报告 pin 的 arch hash 与已注册 ARCH 不符 → 拒绝、不写事件 | OK |
| t8 | 新图未注册 + `@2` pass → 注册门放行（无 findings） | OK |
| t8b | 评审 A、提交内容不同的 B → `E_REVIEW_RECORD_STALE /artifact/path`（r1 P1-1） | OK |
| t9 | 报告缺 ARCH pin → `E_FIELD_MISSING /input/pins` | OK |
| t10（×2） | 只有 `.placeholder.json` / legacy `@1` 记录 → 放行；`gates` 调用计数 = 0 | OK |
| t12 | `@2` 路径下 `review_checks.gates` 恰好调用 1 次 | OK |
| t11 | 不复制；另跑 `tests/test_prd_register_review_gate.py`（t1–t7） | OK（28 tests，见下） |

### 定向套件

| 命令 | 结果 |
|---|---|
| `py -m unittest tests.test_review_record_gate` | 24 tests **OK** |
| `py -m unittest tests.test_prd_register_review_gate tests.test_prd_register tests.test_prd_register_baseline` | 28 tests **OK** |
| `py -m unittest tests.test_artifact_review tests.test_review_placeholder tests.test_prd_review_waiver tests.test_review_record` | 48 tests / **3 failures**（见 §4 第 1–3 条，均为真实仓库/既有 `@2` 迁移遗留） |
| `py -m unittest tests.test_milestone_arch_gate tests.test_milestones tests.test_milestones_confirm` | 46 tests **OK** |
| `py -m codist.doctor --skills` | 退出 0；32 条 `{python} -m codist.*` 引用全部被支持 |

### 3.1 验收核心：三类场景的门级结论（真跑，24 tests OK）

| 场景 | 用例 | 门级结果 |
|---|---|---|
| **正常路径**：新版本未注册 + `@2` `conclusion=pass` + pin 指向已注册上游 | arch `t1`（`register_file`，账本恰好多一条 `arch.registered` + 出现 rev2 快照）；milestones `t6`（`confirm` 退出 0，写 `milestones.confirmed` + plan）；drawing `t8`（`check_impact_gate` findings `[]`）；PRD `t1`（既有 `test_prd_register_review_gate`，注册成功） | **放行**；没有 `E_REVIEW_RECORD_INCOMPLETE` / `E_PLACEHOLDER_*` |
| **P0/P1 拒绝** | arch `t2`（P1）、`t2b`（P0） | `E_MILESTONE_NOT_READY`（同一张 `review_debt` 档位表），**无事件、无新快照**；拒绝码不是 legacy 形状 |
| **缺 pin / 坏 pin / 空 scope 拒绝** | `t4`（缺 prd pin、pin hash 不符）、`t4b`（显式 pin 形状坏：bool rev / 容器 hash / 容器 kind / 缺键）、`t4c`（报告侧坏 pin）、`t9`（缺 ARCH pin）、`t5`（本版新增 REQ 差集为空 → scope 空） | `E_FIELD_MISSING` 或 `E_REVIEW_RECORD_STALE`，路径落在 `/input/pins*`、`/artifact/scope`、`/coverage/req_refs`；全部**无事件** |

三类场景都走 `review_record_gate.gate` → `review_checks.gates` 的同一处判定，
没有第二张档位/stale/coverage 表。

## 4. 全量套件：2918 tests / 20 failures，逐条归因

运行时间 2026-11-16 02:27（本机），命令 `py -m unittest discover -s tests -t .`，
完整输出 `dispatch/FIX-REGISTER-PINS/run/full-suite.txt`。**注意**：本轮施工期间操作员
在同一工作树并发提交了 `34500a4`（注册 ARCH rev18）与 `c0e5675`（历史评审债清零/
补审），并修改了 `docs/MILESTONES.draft.md`；02:27 的仓库状态已不是 01:40 的基线。
以下归因按 02:27 状态。

| # | 失败用例 | 归因 |
|---|---|---|
| 1 | `test_artifact_review.test_every_registered_artifact_has_review_evidence` | 既有测试只认 legacy `artifact`/placeholder/债务，不认 `@2` 报告的 `input.artifact`；真实仓库现在有 `prd/PRD-0001.rev32`（HEAD 已提交）、`arch/ARCH-0001.rev18`、`drawing:DRW-0016/0019 rev4` 的 `@2` 报告。**不是本轮代码**；该测试的 `@2` 迁移是另一件事。 |
| 2 | `test_artifact_review.test_current_prd_block_is_operator_signed` | 真实 `prd/PRD-0001.md` rev32 的 `confirmation.by = "agent"`（HEAD 已如此），测试只对 rev29 开了特例。**既有状态**。 |
| 3 | `test_artifact_review.test_every_prd_revision_is_confirmed_by_the_operator` | 同上（rev32 的 `confirmed_by=agent`）。**既有状态**。 |
| 4 | `test_audit_fixes.test_c6_pass_with_notes_registrable` | **本轮行为的直接结果**：夹具是一份**假** `codist/review@2`（顶层 `artifact`/`issues`/`review_id`/`round`/`scope`，`input` 只有 `combined_sha256`/`materials`，`stage="S3"`，coverage 用 `reqs`/`acs`）。旧 arch 门把它当 legacy 记录读才通过；本轮按合同把 `@2` 交给 `review_checks.gates` 后它被正确拒绝。硬规矩 1 不允许改 `tests/test_audit_fixes.py`，需要操作员迁移夹具为真实 `@2` 报告（或单独授权改测试）。 |
| 5 | `test_cli_exit.test_clean_copy_commands_succeed`（`codist.plan --check`） | `docs/PROGRESS.md` 与派生结果不一致：PRD rev32 新增 REQ-140..152（152 条），当前 `docs/MILESTONES.draft.md`/PROGRESS 仍是 139 条的旧状态；操作员正在改 rev23。**仓库状态**。 |
| 6 | `test_contract_e2e` EP-02 | 图纸 pin 的 PRD rev17 与当前 PRD rev32 不一致（`E_PRD_HASH_MISMATCH`）；是操作员验收前的在途状态。**不是本轮代码**。 |
| 7 | `test_contract_e2e` EP-04 | `codist.portability` 拒绝 `run/02-ms-propose.out`（非 UTF-8）；`run/` 是工作树里的既有未跟踪产物。**不是本轮代码**。 |
| 8 | `test_contract_e2e.test_first_line_matches_entrypoint` | 同 #6（EP-02 首行是 `E_PRD_HASH_MISMATCH`）。 |
| 9 | `test_contract_e2e.RealRepoE2ETest.test_plan_check_is_green` | 同 #5（`E_PROGRESS_STALE`）。 |
| 10 | `test_drawing_codes_have_fix.test_document_is_a_projection_of_the_constants`（`E_DRY_RUN_OPEN`） | `src/codist/drawing_codes.py` 的 fix 文案比 `docs/DRAWING-CODES.md` 长；**不是本轮文件**（操作员从别处带进来的 src 改动）。 |
| 11 | `test_install_clean_env.test_editable_install_then_plan_write_and_check` | 生成 PROGRESS 152 条需求 vs 文件 139 条；同 #5。 |
| 12 | `test_install_clean_env.RealRepoPlanCheckTest.test_plan_check_is_green` | 同 #5（`E_PROGRESS_STALE`）。 |
| 13 | `test_m5_gates.test_plan_check` | 同 #5。 |
| 14 | `test_m5_progress.test_write_then_check_matches_real_progress` | 同 #11。 |
| 15 | `test_m6_review.ReviewInput.test_c4` | `real_arch_rev=18`（操作员刚注册 ARCH rev18）而 `docs/plan.milestones.json` 仍 pin rev17；等操作员确认 milestones rev23 后即一致。**在途状态**。 |
| 16 | `test_next_stage.test_real_root_starts_the_m6_drawing_after_m5c_closed` | 真实账本已推进到 M7（PRD rev32 的 M7），测试期望 M6。**既有状态/验收在途**。 |
| 17 | `test_portability.test_all_is_clean_and_frozen_count_is_not_zero` | 操作员的提交 `c0e5675`（历史评审债清零）删除了 `reviews/DRW-0014.rev1.placeholder.json` 等 5 个 placeholder，portability 清单仍引用它（`file is unreadable`）。**不是本轮文件**。 |
| 18 | `test_review_debt.test_real_debt_document_is_valid` | 已注册图纸 `DRW-0020`/`DRW-0021` 不在债务清单里（操作员新注册/新补的图）。**仓库状态**。 |
| 19 | `test_review_debt.test_real_debt_enumerates_every_drawing` | 同 #18。 |
| 20 | `test_t12fix2_write_isolation.test_m6_check_adds_no_prd_resigned_to_copy_ledger` | `closure check M6` 仍被 `reviews/P2-DEBT.json` 的 RUN9-P2-04..07 未清 P2 挡住（`run/closure-probe.py` 复现：`E_MILESTONE_NOT_READY`）。**仓库状态**。 |

**与 `src/` 改动的关系**：#4 是唯一由本轮行为直接导致的失败（且是合同要求的行为）；
其余 19 条与 `review_record_gate` / `required_pins` / 四处接线无调用关系，均可在
01:40 基线之外的真实仓库状态/操作员并发改动中找到直接证据。

## 5. 自评审（6 轮，只读、不跑测试套件）

| 轮 | 落盘文件 | 结论 | P0 | P1 | P2 | 本轮修复 |
|---|---|---|---|---|---|---|
| r1 | `codex-r1.md` | fail | 0 | 2 | 2 | 图纸字节绑定、ARCH 上一版 hash、CRLF、显式 pin 形状 |
| r2 | `codex-r2.md` | fail | 0 | 1 | 2 | 投影补造上一版、kind 容器、报告侧坏 pin |
| r3 | `codex-r3.md` | fail | 0 | 2 | 0 | 同 rev 冲突事件、投影补造上游 pin |
| r4 | `codex-r4.md` | fail | 0 | 3 | 0 | 按 kind 判定回退、被评制品自身冲突；第 2/3 条列已知边界（§6） |
| r5 | `codex-r5.md` | fail | 0 | 1 | 0 | 注册门 `require_events=True`（仅显式 pins 路径） |
| r6 | `codex-r6.md` | **pass-with-notes** | 0 | 0 | 0 | —（仅 1 条白名单外观察） |

对应题目：`dispatch/FIX-REGISTER-PINS/review-task-r1..r6.md`。

按督导本轮指示：**不再新增第 5 轮之后的评审**，验收以 r5 的结论为基准。时间线是：
r5 判 `fail 0/1/0`，唯一 P1 是“整类无事件时注册门仍接受纯投影上游”；该 P1 随后在
白名单内用 `require_events=True` 修掉并加了 `t4g`；`codex-r6.md` 是这次修复的复核
（在本指示到达前已落盘，不是新增轮次），结论 `pass-with-notes 0/0/0`。如果只认到
r5：P1 已修、有测试、无残留 P1。

## 6. 已知边界（未修，需另派）

督导已明确：r4 的第 2、3 条 P1 属于「投影与账本冲突的统一裁决」，要改
`review_store.py` / `review_model.py`，**不在本次派工白名单内，不越界实现**。下面
逐条记录；本轮只在 `review_checks.py` / `arch_register.py` 内关掉**注册门**能看到
的暴露面（见 6.3）。

### 6.1 `review_store._ledger_registrations` 同 rev 冲突事件 last-wins

- **位置**：`src/codist/review_store.py:552`（`facts[rev] = digest` 保留最后一条）；
  `src/codist/review_store.py:991`（`registered_revisions` 取投影∪事件）；
  `src/codist/review_store.py:598`（无事件时回落到投影+快照互证）。
- **反例**：同一 `(kind,id,rev)` 先后有 H1、H2 两条注册事件，投影与快照对应 H2；
  只用通用 `_ledger_registrations` / `registered_revisions` 的消费者会按 H2 认账，
  H1 被静默覆盖。
- **为什么不修**：`review_store.py` 不在硬规矩 1 白名单内；督导明确这是另一件事。
- **影响面**：只在“投影被篡改 / 同一 revision 有两条冲突注册事件”时出现；正常
  注册路径（新版本未注册 + `@2` pass + pin 指向已注册上游）不受影响。注册门侧
  已用 `review_checks._event_registrations` 拒绝冲突（`t1e`），被评制品侧也会拒绝
  （`t4f`）。
- **建议下一轮任务名**：`STORE-EVENT-CONFLICT`（账本事件为真值、投影只交叉核对，
  统一 `_ledger_registrations` / `registered_revisions` 的冲突裁决）。

### 6.2 `review_model._registered_revisions` 把投影版本当“上一版”

- **位置**：`src/codist/review_model.py:185`（`previous_revisions` 消费
  `review_store.registered_revisions()` 的投影∪事件并集）；`review_model.py:336`
  据此判 `delta`。
- **反例**：账本没有 rev1 的注册事件，只有投影+快照 rev1；评审 rev2 时
  `previous_revisions=[1]`，rev2 被判成 `delta`，绕过“首版必须 `baseline`”。
- **为什么不修**：`review_model.py` 不在硬规矩 1 白名单内；督导明确这是另一件事。
- **影响面**：只影响 `codist.review` 的**评审轴**（baseline/delta 选择）；不影响
  `arch register` / `milestones confirm` / 图纸注册门的 pin、scope 与字节绑定。
- **建议下一轮任务名**：`REVIEW-AXIS-EVENT-TRUTH`（评审轴只消费事件确认的版本集合，
  投影只做交叉核对）。

### 6.3 本轮已在白名单内关掉的注册门暴露面（不是对 6.1/6.2 的替代）

- `review_checks._event_registrations`（`review_checks.py:159`）：同 rev 不同 hash
  → `E_FIELD_MISSING`；`arch_register._review_scope` 与 `_check_pins` 的注册门口径
  都用它（`t1e`、`t4g`）。
- `review_checks._check_artifact_content`（`review_checks.py:372`）：被评制品自身也
  过同一份冲突检查（`t4f`）。
- `_check_pins(require_events=True)`（`review_checks.py:239`，仅在
  `_check_claimed_binding` 收到显式 `required_pins` 时启用）：本次注册的每个上游
  pin 必须有账本注册事件（`t4g`）。
- 通用 `review_store._ledger_registrations` / `review_model` 的读取面**没有改**，
  仍按 6.1/6.2 单列。

## 7. 范围与硬规矩核对

- **没碰**：`arch/ARCH-0001.md`、`reviews/ARCH-0001.rev18.review.json`、
  `docs/MILESTONES.draft.md`、`drawings/`、`ledger/`、`prd/REGISTRY.json`、
  `arch/REGISTRY.json`；真实仓库的 `arch register` / `milestones confirm` / 图纸注册
  **没有由 worker 运行**。
- **没 Git 写操作**：未 `add` / `commit` / `checkout` / `reset` / `stash` / `clean`；
  只运行过只读的 `git status` / `git log` 用于确认操作员并发提交与工作树状态。
- 只写了硬规矩 1 的白名单文件（六个 `src/` + 新测试 + `dispatch/FIX-REGISTER-PINS/**`）。
- `gates.log` 由命令输出 `Tee-Object -Append` 追加；人工补记均以 `ANNOTATION:` 开头、
  不写精确时刻。

## 8. 复核入口

```bat
set PYTHONPATH=src
py -m unittest tests.test_review_record_gate
py dispatch/FIX-REGISTER-PINS/run/real-gate-probe.py   :: 只读，不注册
```

证据文件：`dispatch/FIX-REGISTER-PINS/gates.log`、
`dispatch/FIX-REGISTER-PINS/run/full-suite.txt`、
`dispatch/FIX-REGISTER-PINS/run/real-gate-probe.py`、
`dispatch/FIX-REGISTER-PINS/run/closure-probe.py`。
