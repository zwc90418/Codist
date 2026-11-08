# DRW-0016 / T03 收据（REQ-110 / REQ-111，AC-134 / AC-135）

> 本收据只记**可复跑的事实**：命令、退出码、payload 原文、字节对照。
> 原始输出：`exit_commands.txt`（四条退出命令）、`demo_waiver_resign.out.txt`（往返演示）。
> 生成脚本：`run_exit_commands.py`、`demo_waiver_resign.py`、`make_fixtures.py`。
> 全部在临时目录里跑；除 `src/codist/`、`tests/` 与本目录外没有写任何路径，**真实账本没有新增事件**
> （`git status` 对 `ledger/`、`prd/`、`arch/`、`docs/`、`drawings/`、`reviews/`、`dispatch/AUDIT-2026-11-08/`、
> `dispatch/DRW-0016/T01|T02/` 均干净）。

## 1 四条退出命令（实测，逐条退出码）

| # | 命令 | 退出码 | 摘要 |
|---|---|---|---|
| CMD1 | `py -3 -m unittest tests.test_audit_fixes.WaiverGrant tests.test_audit_fixes.Resign -v` | **0** | `Ran 7 tests ... OK` |
| CMD2 | `py -3 -m unittest tests.test_ledger_core tests.test_prd_revision tests.test_prd_consistency` | **0** | `Ran 87 tests ... OK` |
| CMD3 | `py -3 -m codist.ledger verify --full` | **0** | 真实账本 208 条全链通过 |
| CMD4 | `py -3 -m codist.prd check prd/PRD-0001.md` | **0** | 仅既有 10 条 `E_AC_UNREACHABLE` warn，无 block |

全文见 `exit_commands.txt`（含每条命令的完整 stdout/stderr），汇总行：`# 汇总：4/4 条退 0`。
全仓 `unittest discover`（2425 条）的原始输出另存 `full-suite.txt`：27 fail + 1 error，
逐条归因见 `result.md` §6/§7（新出现的 5 条全部落在另一个 worker 未提交的文件上）。

```text
CMD1_EXIT=0
CMD2_EXIT=0
CMD3_EXIT=0
CMD4_EXIT=0
```

`tests.test_ledger_core` 在施工前**不存在**（仓库里 ledger_core 的既有合同测试叫
`tests.test_ledger_core_closure`）。本轮按命令要求新建 `tests/test_ledger_core.py`，承载
`ledger_core` 的新合同（两张表的登记、五事实 fail-closed、三态 fold、`payload_report`），
共 17 条；它由 `ledger_core` 模块派生属主（DRW-0016/T03 的 `authority_of`），不是第二份实现。
等价的既有面同样全绿：`py -3 -m unittest tests.test_ledger_core_closure tests.test_prd_revision
tests.test_prd_consistency` → `Ran 76 tests ... OK`。

AC-134 / AC-135 的 7 条 case 命令按 PRD 原文逐条单跑也都是 0：

```text
WaiverGrant.test_c1_waiver_event EXIT=0
WaiverGrant.test_c2_grant_event EXIT=0
WaiverGrant.test_c3_ledger_distinguishes EXIT=0
Resign.test_c1_resign_updates_digest EXIT=0
Resign.test_c2_history_kept EXIT=0
Resign.test_c3_idempotent EXIT=0
Resign.test_c4_no_manual_edit EXIT=0
```

## 2 豁免与授权：两条可核事件（REQ-110 / AC-134 c1/c2）

写入口是 `codist.ledger_store.Ledger.record_waiver(...)` / `record_grant(...)`
（`(type, object.id, object.revision)` 幂等键，先判形状与能力再碰盘）。payload 由
`codist.ledger_core.review_fact_payload(...)` 构造，深校验在同一模块。

`tests/fixtures/audit/waived/ledger/current.jsonl` 的两条事件 payload 原文：

```json
{"authorization": "operator@2026-11-08T19:05:00+08:00:操作员同意本轮占位/授权（夹具）",
 "expires_at": "2026-12-31T00:00:00+08:00",
 "object": {"id": "AC-134", "kind": "ac", "revision": 28},
 "reason": "占位放行：M6 首轮未评审，登记为债务"}          ← review.waived   seq=1
{"authorization": "operator@2026-11-08T19:05:00+08:00:操作员同意本轮占位/授权（夹具）",
 "expires_at": "2026-12-31T00:00:00+08:00",
 "object": {"id": "T03", "kind": "task", "revision": 1},
 "reason": "operator 授权 T03 在 M6 内扩权"}               ← grant.recorded  seq=2
```

五事实逐条落在 payload 里：对象 + 版本（`object{kind,id,revision}`）、理由（`reason`）、
到期（`expires_at`，带时区）、授权来源（`authorization`，`operator@<时点或决定号>:<理由>`）。

**拒写反例（fail-closed）**——`demo_waiver_resign.out.txt` §1 原文：

```text
缺 reason:         拒 —— grant.recorded payload 形状不合（E_PAYLOAD_SCHEMA）：缺必填键 ['reason']
  事件数 2 → 2（拒写不留事件）
缺 expires_at:     拒 —— …缺必填键 ['expires_at']          事件数 2 → 2
缺 authorization:  拒 —— …缺必填键 ['authorization']       事件数 2 → 2
到期不带时区:      拒 —— grant.recorded.expires_at 必须是带时区的 ISO-8601（到期判不了就不许入账）
来源不是 operator@: 拒 —— grant.recorded.authorization 必须是 operator@<时点或决定号>:<理由>（授权来源）
```

越权写（worker）→ `E_CAPABILITY`，且拒绝本身留痕：

```text
拒 —— E_CAPABILITY: worker 无权产生 grant.recorded
留痕: ['review.waived', 'grant.recorded', 'capability.denied']
```

同键重放（幂等）：

```text
同键重放: created=False seq=1 事件数=2（不得追加第二条）
```

## 3 fold 三态：评审过 / 豁免放行 / 没有记录（AC-134 c3）

`codist.ledger_core.fold_review_states(events)` + `review_state(...)`；判据：

| 状态 | 判据 | 常量 |
|---|---|---|
| **评审过** | 该对象版本有 `review.received` 且 `verdict == "pass"` | `REVIEWED` |
| **豁免放行** | 该对象版本有 `review.waived`（优先，压过评审事件） | `WAIVED` |
| **没有记录** | 以上都没有（包括一条事件都没有） | `UNRECORDED` |

`demo_waiver_resign.out.txt` §2 原文：

```text
drawing/DRW-0001@1 → reviewed
ac/AC-134@28 → waived
drawing/DRW-0002@1 → unrecorded（没有记录）
三态集合: ['reviewed', 'waived', 'unrecorded']；豁免放行是否等于评审过: False
```

「豁免放行」不得被当成「评审过」：同一对象既有 `review.received(pass)` 又有
`review.waived` 时 fold 给 `waived`（`tests/test_ledger_core.py::ReviewFoldTest` 与
`tests.test_audit_fixes.WaiverGrant.test_c3_ledger_distinguishes` 各锁一条）；`verdict`
不是 `pass` 的评审事件不构成评审过（`fail` / `pass-with-notes` 两条反例）；版本
是身份的一部分（上一版的豁免不顺延到下一版）。

## 4 升版后的重签（REQ-111 / AC-135 c1…c4）

`prd confirm --resign` 的路径：重算摘要 → 先把旧签名（`digest` + `at`）追加成一条
`prd.resigned` 事件 → 原子写新 `confirmation`。写账本失败时文件不动（先账本后文件）。

`demo_waiver_resign.out.txt` §3 原文（临时根，未碰真实账本）：

```text
旧签名 digest=defa5886…6d19 at=2026-11-07T00:00:00+08:00
旧 confirmation 仍在机器块里: True
不带 --resign 的 confirm: exit=2 E_CONFIRMATION_MISMATCH: …（提示改用 --resign）
confirm --resign: exit=0
  stdout: PRD-0001 rev1 已写 confirmation：digest=0414e997…5646 prd_hash=42a7a07f…4cb6
旧签名入账本历史：digest=defa5886…6d19 at=2026-11-07T00:00:00+08:00
新签名 digest=0414e997…5646 at=2026-11-08T19:00:00+08:00（与重算一致: True）
账本历史（前后两条）：
  [旧] digest=defa5886f9f9989dccf7fa0e189607eb1173da21e7d38ee465b6e00ef0ee6d19 at=2026-11-07T00:00:00+08:00
  [新] digest=0414e9975c635d029cd117571c7e9b5a435dc6316a1ea247cefb62b880f95646 at=2026-11-08T19:00:00+08:00
同内容重放: exit=0 字节不变=True 事件数=1
没有旧签名时 --resign: exit=2 E_INPUT: --resign 需要已有 confirmation：这是首次签名，用 prd confirm…
```

对照 AC-135 四条：

| case | 断言 | 实测 |
|---|---|---|
| c1 | 重算摘要且与机器块一致 | 新 `confirmation.digest == prd_schema.confirmation_hash(block)`，账本 `payload.digest` 同值 |
| c2 | 旧签名不被覆盖、历史可读 | 账本一条 `prd.resigned` 里读得出前后两条（`superseded.digest/at` 与 `digest/confirmed_at`）；旧 digest 已不在文件里，只能从账本读 |
| c3 | 同内容重复：字节不变、不新增事件 | 第二/第三次（`--resign` 与普通 `confirm`）均 `bytes 相同`、事件数 1 |
| c4 | 不需要人手改机器块 | 机器块里**留着**失效的 `confirmation` 段直接 `--resign` 即退 0；正文（requirements/acceptance）逐字不变 |

`prd.resigned` 事件形状（`ledger_core._validate_prd_resigned_payload`）：`prd_id` / `revision` /
`prd_hash` / `digest` / `confirmed_by` / `confirmed_at` / `superseded{digest,at}` / `validator`；
`superseded.digest` 必须与 `digest` 不同（摘要没被重算就不算重签），`confirmed_by` 与
`validator` 是两个字段、不得同值，`operator` 必须带授权来源。

## 5 入口：`ledger verify --schema` 也过 payload 形状（EP-05）

| 根 | 命令 | 退出码 | 输出 |
|---|---|---|---|
| `tests/fixtures/audit/waived` | `… verify --schema --root …` | **0** | `封套 11 字段 / 39 类 / 2 事件` |
| `tests/fixtures/audit/waived-bad` | `… verify --schema --root …` | **2** | `E_LEDGER_SCHEMA: 第 1 条事件（grant.recorded）的 payload 不合形状：…缺必填键 ['expires_at']` |

`waived/` 同时能过 `--full`（链与 HEAD 可复算）：`py -3 -m codist.ledger verify --full
--root tests/fixtures/audit/waived` → 0。

`waived-bad/` 第一条就是「闭集内类型 + payload 缺 `expires_at`」，`--schema` 在第一条即退 2
并点名缺的字段；第二条是闭集外的 `review.waiver`（类型闭集判定另由
`tests/test_ledger_schema.py::test_unknown_type_is_refused` 与
`tests/test_ledger_core.py::PayloadReportTest` 覆盖）。

## 6 改了哪些文件、每处为什么

| 文件 | 改动 | 为什么 |
|---|---|---|
| `src/codist/ledger_core.py` | 事件闭集 + `review.waived` / `grant.recorded` / `prd.resigned`；能力表三条（supervisor / supervisor / validator）；`OBJECT_KINDS` + `ac`；`review_fact_payload`；`_validate_review_fact_payload`（五事实）与 `_validate_prd_resigned_payload`（前后两条）；`fold_review_states` / `review_state` 三态；`payload_report` | REQ-110 / REQ-111 的判据归属只有这一处；未知类型与缺字段一律拒，不放宽既有事件必填面 |
| `src/codist/ledger_shapes.py` | 三条形状登记：两条豁免/授权同形五事实（`object/reason/expires_at/authorization`），`prd.resigned` 带 `superseded`；文档里的「36 类」改为按闭集表述 | 闭集里每一类都必须有形状；缺键/多键在入口就被拒 |
| `src/codist/ledger_store.py` | `Ledger.record_waiver` / `record_grant` / `_record_review_fact`：先 `validate_payload` 再判能力（越权重放也拒并要求留痕），同键去重后 append | R7：写操作声明幂等键；fail-closed 在碰盘之前 |
| `src/codist/ledger.py` | `--schema` / `--payload-limit` 出口逐条先判封套再判 payload，并按账本顺序报第一条坏事件 | REQ-110：封套过了 ≠ payload 可核；D-05 要求点名缺的字段 |
| `src/codist/prd_registration.py` | `write_confirmation(..., resign=False, record=None)`：摘要不符且 `resign` 时先校验旧签名可读、调 `record(...)` 把旧签名写进账本，再原子写新签名；无旧签名时 `--resign` 拒；`ConfirmationMismatch` 文案指出 `--resign` | REQ-111：重签要保留历史、失败不留半截；错误文案给出真实缺失步骤（B3） |
| `src/codist/prd.py` | `confirm(..., resign, root)`；`_ensure_resign_event`（幂等键 `(type, prd_id, revision, digest)`）；`confirm --resign` 参数、退出码与「旧签名入账本历史」输出 | `prd#resign` 是 T03 的 `authority_of`；REQ-111 的入口 |
| `tests/test_audit_fixes.py` | `WaiverGrant` c1…c3、`Resign` c1…c4 从 `_pending` 换成真断言（临时根 + 真实 CLI + 账本/字节副作用） | AC-134 / AC-135 的 case 命令就是这个文件里的方法 |
| `tests/test_ledger_core.py` | **新建**：`ledger_core` 的纯函数合同 17 条（闭集/形状/能力、五事实 fail-closed、三态 fold、重签形状、`payload_report`） | 命令 `tests.test_ledger_core` 原指向不存在的模块；新文件承载本轮新判据的单元面 |
| `tests/test_event_payload_shapes.py` | `GOOD` 补三类正例；文档/断言里的「36 类」改为按闭集派生 | 表的总实性断言要求每类一条正例；改的是夹具与措辞，不是判据 |
| `tests/test_ledger_core_closure.py` | 第 6 条差集加入 M6 的这三类（附理由） | 31 类历史基线仍锁死；新增类型必须显式列名 |
| `tests/test_arch_schema_versions.py` | `len(EVENT_TYPES)` 36 → 39（附新增三类与依据） | 显式 ratchet：静默增删事件类型仍会红 |

新增夹具（`tests/fixtures/audit/`，T03 的 `created`）：

| 路径 | 作用 | 实测 |
|---|---|---|
| `waived/ledger/current.jsonl`（+`HEAD.json`） | `review.waived` + `grant.recorded` 各一条合法事件 | `--schema` 0、`--full` 0 |
| `waived-bad/ledger/current.jsonl`（+`HEAD.json`） | 缺 `expires_at` 的 `grant.recorded` + 闭集外 `review.waiver` | `--schema` 2，点名 `expires_at` |

两份夹具由 `make_fixtures.py` 生成，`event_id` / `at` 固定、链与 HEAD 可逐字节复算（R22）。

## 7 没有做的事 / 需要督导处理

1. **`resign-missing` 夹具与 `created` 声明**：图纸 W-10/W-11/W-12 的负例命令指向
   `tests/fixtures/audit/resign-missing/PRD-0001.md`，但这个路径不在任何任务的 `declarations.created`
   里；新建它会成为「无主新路径」（`E_OWNER_UNKNOWN`）。本轮没有造它，改用测试内的临时文件
   覆盖同一判据（没有旧签名时 `--resign` 退 2、不写盘、不落事件）。要跑图纸那条负例，
   需要先把该路径登记进 T03 的 `created`。
2. **EP-04 的夹具摘要并未失配**：`tests/fixtures/audit/resign/PRD-0001.md`（T02 落的）只改了
   `goal`，而 `confirmation_hash` 只覆盖 requirements + acceptance，所以它的旧摘要其实**是相符**的；
   `confirm --resign` 在该文件上走的是「已确认（未改动）」幂等分支（退 0，但不证明重签）。
   同时也正因此它**不会**往真实账本写事件。重签的实证在 `Resign` 四条 case 与
   `demo_waiver_resign.out.txt` §3（临时根）。建议督导把 EP-04 指向一份真正失配的夹具。
3. **`--resign` 是第四个未进冻结基线的新 CLI 能力**：`cli:codist.prd#opt:--resign` 与 T02 的
   `--by` / `--authorized-by` / `--at` 一起需要 `docs/capability-baseline.json` 登记
   （`docs/` 不在 worker 写权内）。`tests.test_capability_claim_binding` 的 4 条与
   `tests.test_code_capability_trace` 的 4 条因此红。
4. **`tests.test_layers` 的 `SyntaxError: U+FEFF`**：来源是 `tests/test_code_capability_trace.py`
   的 UTF-8 BOM（本轮未碰过该文件，T02 的收据 §7.4 已记过同一条）。
5. **另一个 worker 正在同一工作区改**：本轮施工期间 `src/codist/{arch_impact,milestones,sources}.py`、
   `tests/{design_chain_support,test_anchor_baseline,test_audit_impact_channel}.py` 与
   两个新测试文件一直是**别人未提交的改动**。其中 `src/codist/sources.py::registration_baseline`
   （REQ-114 的锚点单调基线）让 `tests.test_prd_register::test_coverage_gate_passes_when_ledger_is_green`
   在临时根上报 `E_ANCHOR_MISSING`（该根没有 `docs/anchors.baseline.json`）——不是 T03 的判据。
   验收时请以 quiesced 工作区重跑 §1 的四条命令为准；我在收口前复跑过，四条仍是 0。
6. **`envelope_report` 的语义没变**：它仍只判封套（11 字段 / 类型闭集 / hash / payload 上限），
   `tests/test_ledger_schema.py` 的「纯函数只吃 events」断言原样通过；payload 形状的接线
   在 `ledger.py` 的只读出口，判据函数仍是 `ledger_core.validate_payload` 一份。
