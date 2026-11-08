# DRW-0016 / T03 施工结果（豁免/授权入账 + 升版重签）

> 本轮只写 `src/codist/`、`tests/` 与 `dispatch/DRW-0016/T03/`；没碰 `prd/`、`arch/`、`docs/`、
> `drawings/`、真实 `ledger/`、`reviews/`、`dispatch/AUDIT-2026-11-08/`、`dispatch/DRW-0016/T01|T02/`；
> 没 `git add`、没 `git commit`、没改图纸、没自己判自己通过。

## 1 结论

T03 合同的三步都落地并实测，**四条退出命令 4/4 退 0**（原始输出见 `exit_commands.txt`）：

- **REQ-110 / AC-134：豁免与授权入账**。`review.waived`（占位放行）与 `grant.recorded`（授权）
  各写一条可核事件，payload 五事实 = 对象+版本（`object{kind,id,revision}`）、理由、到期
  （带时区）、授权来源（`operator@<时点或决定号>:<理由>`）。缺理由 / 缺到期 / 缺来源各有一条
  反例，全部在碰盘之前被拒（`E_PAYLOAD_SCHEMA`，点名缺的字段，事件数不变）。
  账本 fold 出三态：`reviewed`（评审过）/ `waived`（豁免放行）/ `unrecorded`（没有记录）；
  **豁免放行优先，不得被读成评审过**（同对象既有 pass 评审又有豁免时读 `waived`）。
- **REQ-111 / AC-135：升版后的重签**。`prd confirm --resign` 重算摘要 → 先把旧签名
  （`digest` + `at`）追加成一条 `prd.resigned` 事件 → 再原子写新 `confirmation`。
  旧签名不覆盖、只进历史，账本里读得出前后两条；同内容重放**字节不变、不新增事件**；
  机器块里失效的 `confirmation` 段**不用人手删**，直接 `--resign` 即退 0。
- **入口**：`codist.ledger verify --schema` 现在也逐条过 payload 形状（封套过了 ≠ payload 可核）。
  `tests/fixtures/audit/waived` → 0；`waived-bad` → 2 并点名缺 `expires_at`。

全仓 `unittest discover` 2425 条：27 fail + 1 error，逐条核过归因（§6）——**没有一条由 T03 引入**；
与 HEAD 干净副本（2358 条 / 22 fail + 27 error）对比，T03 修掉了 7 条红（`WaiverGrant`/`Resign`
的 `_pending`），新增的失败全部落在**另一个 worker 正在改的文件**上（§7.3）。

## 2 改了哪些文件、每处为什么

| 文件 | 改动 | 为什么 |
|---|---|---|
| `src/codist/ledger_core.py` | 闭集 +`review.waived`/`grant.recorded`/`prd.resigned`；能力表三条；`OBJECT_KINDS` +`ac`；`review_fact_payload`；`_validate_review_fact_payload` / `_validate_prd_resigned_payload`；`fold_review_states` / `review_state`；`payload_report` | REQ-110 / REQ-111 的判据只有这一份：未知类型与缺字段一律拒，不放宽既有事件必填面 |
| `src/codist/ledger_shapes.py` | 三条形状：两条豁免/授权同形五事实，`prd.resigned` 带 `superseded{digest,at}` | 闭集里每类都必须在形状表登记；缺键/多键在入口就拒 |
| `src/codist/ledger_store.py` | `Ledger.record_waiver` / `record_grant` / `_record_review_fact`：先判 payload、再判能力（越权重放也拒并留 `capability.denied`）、按 `(type, object.id, object.revision)` 去重后 append | R7 幂等键；fail-closed 在碰盘之前；拒绝也留痕 |
| `src/codist/ledger.py` | `--schema`/`--payload-limit` 出口按账本顺序逐条「先封套、再 payload」，第一条坏事件先报 | REQ-110 的反面（类型在闭集里但 payload 缺字段仍过门）；D-05 要求点名缺的字段 |
| `src/codist/prd_registration.py` | `write_confirmation(..., resign=False, record=None)`：`resign` 且摘要不符时先校验旧签名可读、调 `record(...)` 写账本，成功后才原子写新签名；无旧签名时 `--resign` 拒；`ConfirmationMismatch` 文案指出 `--resign` | REQ-111：历史先于文件（写账本失败文件不动）；错误文案给出真实缺失步骤（B3） |
| `src/codist/prd.py` | `confirm(..., resign, root)`；`_ensure_resign_event`（幂等键 `(type, prd_id, revision, digest)`）；`confirm --resign` 与「旧签名入账本历史」输出 | `prd#resign` 是 T03 的 `authority_of`；REQ-111 的入口 |
| `tests/test_audit_fixes.py` | `WaiverGrant` c1…c3、`Resign` c1…c4 从 `_pending` 换成真断言（临时根 + 真实 CLI + 账本/字节副作用） | AC-134 / AC-135 的 case 命令就是这个文件里的方法 |
| `tests/test_ledger_core.py` | **新建** 17 条纯函数合同（闭集/形状/能力、五事实 fail-closed、三态 fold、重签形状、`payload_report`） | 命令 `tests.test_ledger_core` 原指向不存在的模块；纯函数面与 CLI 面互补 |
| `tests/test_event_payload_shapes.py` | `GOOD` 补三类正例；「36 类」改为按闭集派生 | 总实性断言要求每类一条正例（夹具补全，不是放宽判据） |
| `tests/test_ledger_core_closure.py` | 第 6 条差集加入 M6 三类（附理由） | 31 类历史基线仍锁死，新增类型必须显式列名 |
| `tests/test_arch_schema_versions.py` | `len(EVENT_TYPES)` 36 → 39（附依据） | 显式 ratchet：静默增删类型仍会红 |

新增夹具（T03 的 `created`）：`tests/fixtures/audit/waived/`（两条合法事件，`--schema` 0、`--full` 0）
与 `tests/fixtures/audit/waived-bad/`（缺 `expires_at` + 闭集外类型，`--schema` 2）。
由 `dispatch/DRW-0016/T03/make_fixtures.py` 生成，`event_id`/`at` 固定、链与 HEAD 可逐字节复算。

## 3 关键判定口径（便于逐条对照 AC）

- **五事实写在哪**：`object` 里同时承载对象与版本（缺 `revision` 即缺版本）；理由、到期、
  授权来源各是一个顶层键。两条事件**同形**——占位与授权只是事实不同，字段面不许分叉。
- **「到期」判到什么程度**：必须是带时区的 ISO-8601（没有时区就判不了到期 → 拒）；
  是否过期不在写入口判——那是消费方（`arch_impact.active_grants`）带注入时钟判的事。
- **`reviewed` 的口径**：只有 `verdict == "pass"` 的 `review.received` 算评审过；
  `fail` / `pass-with-notes` 不构成放行依据（与 REQ-108 的结论闭集同一读法）。
- **豁免优先**：同一对象版本既有评审又有豁免时 fold 给 `waived`。这是保守读法——
  豁免的存在说明放行不是评审给的；反向从不成立（评审不得把豁免读成评审过）。
- **身份的粒度**：`(kind, id, revision)` 是 fold 与豁免/授权幂等键的同一把钥匙；
  上一版的豁免不顺延到下一版。
- **重签的顺序**：**账本先写、文件后写**。崩溃窗口的失败态是「事件在、文件未换」——
  `prd check` 会看到摘要不符（可见、可重跑），而不是「文件换了、历史永久丢失」。
- **重签的幂等键**：`(type, prd_id, revision, digest)`；摘要是新签名，所以重放命中同一条。
  摘要没被重算（`stored == computed`）时走 already 分支，**不写事件**（不算重签）。
- **错误码只用已登记面**：payload 形状仍沿用 `E_PAYLOAD_SCHEMA` 文案 + `LedgerError`
  既有码；`--schema` 的拒绝仍是 `E_LEDGER_SCHEMA`（封套子模式码，不新造码）。
  `--resign` 缺旧签名走 `E_INPUT`（confirm 子命令的输入错误，退 2）。

## 4 收据与演示（可重跑）

- `receipt.md`：命令/退出码、两条事件 payload 原文、fold 三态、重签前后对照、夹具清单。
- `exit_commands.txt`：§5 四条命令的原始输出（`run_exit_commands.py` 生成）。
- `demo_waiver_resign.out.txt`：豁免/授权写入 + 三条缺字段反例 + 越权留痕 + 三态 fold +
  重签往返（含「不带 `--resign` 仍拒」与「同内容重放字节不变」）+ 两个 `--schema` 入口
  （`demo_waiver_resign.py` 生成）。
- `make_fixtures.py`：夹具可由脚本重新派生，`event_id`/`at`/链/HEAD 全部固定。

## 5 四条退出命令的真实输出

`py -3 dispatch/DRW-0016/T03/run_exit_commands.py`：**4/4 退 0**（全文 `exit_commands.txt`）。

```
CMD1_EXIT=0   # WaiverGrant(3) + Resign(4) 共 7 条，全 ok
CMD2_EXIT=0   # test_ledger_core(17) + test_prd_revision + test_prd_consistency 共 87 条，OK
CMD3_EXIT=0   # codist.ledger verify --full：真实账本 208 条全链通过
CMD4_EXIT=0   # codist.prd check prd/PRD-0001.md：仅既有 10 条 E_AC_UNREACHABLE warn，无 block
```

CMD1 明细：

```
test_c1_waiver_event ... ok
test_c2_grant_event ... ok
test_c3_ledger_distinguishes ... ok
test_c1_resign_updates_digest ... ok
test_c2_history_kept ... ok
test_c3_idempotent ... ok
test_c4_no_manual_edit ... ok
Ran 7 tests ... OK
```

CMD2（`Ran 87 tests ... OK`）里 `tests.test_ledger_core` 是本轮新建的模块：施工前仓库里
`tests.test_ledger_core` 不存在（ledger_core 的既有合同测试叫 `tests.test_ledger_core_closure`，
`Ran 76 tests ... OK` 同样全绿）。命令是按图纸/任务书原样跑的，没有用 `skipTest` 或空断言凑绿。

## 6 回归面（实际跑过）

- T03 直接覆盖的模块：**234 条全绿**——`tests.test_audit_fixes`（41）、`tests.test_ledger_core`（17）、
  `tests.test_ledger_core_closure`+`tests.test_prd_revision`+`tests.test_prd_consistency`（76，本组是
  CMD2 的既有口径面）、`tests.test_ledger_schema`+`test_event_payload_shapes`+
  `test_arch_schema_versions`+`test_capability_table`+`test_arch_rollback`+`test_skip_resume`+
  `test_prd_confirm`+`test_prd_confirm_idempotent`+`test_prd_confirm_mismatch`（100）。
- 真实账本 `py -3 -m codist.ledger verify --full` → 0；`--schema` → 0（`封套 11 字段 / 39 类 / 208 事件`）。
- 图纸静态面 `py -3 -m codist.drawing check drawings/DRW-0016.md --stage list` → 0。
- 全仓 `unittest discover` 2425 条：27 fail + 1 error。**归因见 §7**；与 HEAD 干净副本
  （`git worktree` 另建，2358 条 / 22 fail + 27 error）逐条比对，**新出现的失败 5 条全部落在别人
  正在改的文件上**（3 条 `tests.test_milestones` ← `milestones.py`；`test_coverage_gate_passes_when_ledger_is_green`
  ← `sources.py::registration_baseline`；`test_current_segment_references_...` ← 别人的新文件
  `tests/test_prd_registration.py` 引用了未登记路径）；另有 22 条在 HEAD 上同样红（capability 冻结基线、
  `docs/PROGRESS.md` 派生、真实根的 OWNERS/债务清单等，见 §7.2）。

## 7 还没做 / 需要督导处理（按优先级）

1. **`resign-missing` 夹具没有落盘（声明缺口）**：图纸 W-10/W-11/W-12 的负例命令指向
   `tests/fixtures/audit/resign-missing/PRD-0001.md`，但该路径不在任何任务的 `declarations.created`
   里；新建它会成为「无主新路径」（`E_OWNER_UNKNOWN`，T04 c4 的同一判据）。本轮没有造它，
   改用测试内临时文件覆盖同一判据（没有旧签名时 `--resign` 退 2、不写盘、不落事件）。
   要跑图纸那条负例，需要先把该路径登记进 T03 的 `created`（图纸不在 worker 写权内）。
2. **EP-04 的夹具摘要并没有失配**：`tests/fixtures/audit/resign/PRD-0001.md`（T02 落的）只改了
   `goal`，而 `confirmation_hash` 只覆盖 requirements + acceptance，所以它的旧摘要**是相符的**；
   `confirm --resign` 在该文件上走「已确认（未改动）」分支（退 0，但不证明重签）。也正因此
   它**不会**往真实账本写事件。重签的实证在 `Resign` 四条 case 与 `demo_waiver_resign.out.txt` §3。
   建议把 EP-04 指向一份真正失配的夹具（改 requirements/acceptance，而不是 goal）。
3. **`--resign` 是第四个未进冻结基线的新 CLI 能力**：`cli:codist.prd#opt:--resign` 与 T02 的三个
   选项一起需要 `docs/capability-baseline.json` 登记（`docs/` 不在 worker 写权内）；
   `tests.test_capability_claim_binding`（4 条）与 `tests.test_code_capability_trace`（4 条）因此红。
4. **`tests.test_layers` 的 `SyntaxError: U+FEFF`**：来源是 `tests/test_code_capability_trace.py`
   的 UTF-8 BOM（本轮没碰该文件；T02 收据 §7.4 已记过同一条）。
5. **占位文件的写路径没有回填事件（有意不越权）**：`review_placeholder.write_placeholder` 是 REQ-100
   的既有路径，T02 的判据面；把它接到账本要改 T02 的模块并让所有历史夹具根开始写事件，
   不在 T03 的写权内。本轮的入账入口是 `Ledger.record_waiver/record_grant`（幂等、判据在
   `ledger_core`），`waived` 夹具与四条 case 证明「占位/授权进的是账本，不是只落一个文件」。
   若督导要求「写占位文件时自动追加事件」，需要在 T02 的模块上另开一轮。
6. **另一个 worker 正在同一工作区改**（施工期间一直存在，未提交）：`src/codist/{arch_impact,milestones,sources}.py`、
   `tests/{design_chain_support,test_anchor_baseline,test_audit_impact_channel}.py` 与新文件
   `tests/{test_milestones_confirm,test_prd_registration,test_audit_impact_grant_gate}.py`。
   `sources.py::registration_baseline` 让 `tests.test_prd_register::test_coverage_gate_passes_when_ledger_is_green`
   在临时根上报 `E_ANCHOR_MISSING`（该根没有 `docs/anchors.baseline.json`）——不是 T03 的判据。
   **验收时请以 quiesced 工作区重跑 §5 的四条命令为准**；我在收口前复跑过，四条仍是 0。

## 8 发现但没改的契约问题（留给督导判定）

- **REQ-110 的「授权」有两种既有形态**：`grant.issued`（supervisor 签发的能力，`GRANT_KEYS`：
  grant_id/task/scope/owner/capability_ref/expires_at/reason）与新的 `grant.recorded`
  （operator 授权的入账，五事实：object/reason/expires_at/authorization）。两者不是替代关系：
  前者是「给了什么能力」，后者是「谁授权了哪个对象哪一版、到什么时候」。若督导认为应统一成
  一种，是一条形状迁移（要升 schema），本轮没有单方面合并。
- **`review.waived` 的对象种类闭集**（ac / drawing / task / prd / arch / milestone）来自 REQ-110
  的「AC/图纸/任务 id」并加上了 PRD/ARCH/里程碑（同属可豁免的注册对象）。收窄或放宽是常量
  `REVIEW_FACT_OBJECT_KINDS` 的一行，但需要合同先定。
- **fold 的「评审过」只认 `review.received`**：仓库里目前没有别的事件携带「哪个对象的评审结论」。
  若将来评审记录也入账（T02 的占位/记录路径），fold 的输入面应改成那条事件，判据仍只有一处。
- **`envelope_report` 语义没动**：它仍只判封套；payload 形状的接线在 `ledger.py` 的只读出口
  （`ledger_core.payload_report`）。这样 `tests/test_ledger_schema.py` 的「纯函数只吃 events」
  与 payload 上限两条断言原样通过，判据仍只有 `validate_payload` 一份。
