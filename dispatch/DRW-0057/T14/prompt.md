# DRW-0057 / T14 施工合同：AC-214 同哈希门禁裁决（@2 形状 + 纯函数裁决 + 四处真实消费）

你是本仓施工 worker。本轮只做 **AC-214 五条**（C-26…C-30、C-42），写集见 §1；不碰 PRD/图纸/ARCH/账本，不 Git。
上一轮 T07 因写集不足零改动报 `propose(repair)`，**这是修复它**：本任务拥有注册、关图、收口、简报四处真实消费点的写权。

## 0. 先读（按顺序）

1. `dispatch/DRW-0057/T07/blocked.md`（前一轮的四类阻塞，含精确 file:line）与 `dispatch/DRW-0057/T07/investigation.md`（**本轮的施工裁定**，逐条照做）。
2. `prd/PRD-0001.md` 的 **AC-214**（六键必填面、c1–c5）与 **REQ-188**（注册、关图、收口共用纯函数，单列不删原 finding）。
3. 现行消费点：`src/codist/closure_debt.py:278-306`（`_disposition` 的 adjudicated 分支 + `_gate_binding`）、`src/codist/ledger_shapes.py:217` 附近（`finding.adjudicated` v1）、`src/codist/ledger_core.py:427`（拒绝码）、`src/codist/drawing.py` 的 `check_file`/`close_drawing`、`src/codist/closure.py:1099` `_collect_fixed`、`src/codist/closure_model.py:883/919`、`src/codist/supervisor_brief.py:171`。

## 1. 写集与行数（硬上限）

| 文件 | 现状 | 上限 |
|---|---:|---:|
| `src/codist/gate_adjudication.py` | 新建 | **≤ 400**（目标 360） |
| `src/codist/ledger_shapes.py` | 597 | ≤ 660 |
| `src/codist/ledger_core.py` | 见实测 | 净增 ≤ 3 |
| `src/codist/drawing.py` | 1676 | ≤ 1720 |
| `src/codist/closure.py` | 1497 | ≤ 1560 |
| `src/codist/closure_model.py` | 930 | ≤ 950 |
| `src/codist/closure_debt.py` | 430 | ≤ 450 |
| `src/codist/supervisor_brief.py` | 400 | ≤ 420 |
| `tests/test_m10_adjudication.py` | 新建 | ≤ 1200 |
| `tests/test_event_payload_shapes.py` | 见实测 | 只改 @2 断言 |
| `tests/test_m10_debt.py` | 466 | 只改那一条负例 |

**不许动**：`ledger/`、`prd/`、`drawings/`、`arch/`、`reviews/`、`docs/`、`src/codist/review_debt.py`、`src/codist/evidence_waiver.py`、`src/codist/waiver_*.py`、`tests/support.py`、`tests/test_plan_segments.py`、`tests/test_review_debt.py`、码表（`codes.py`/`drawing_codes.py`；需要新码就停手上呈）。

## 2. 契约（逐字按 PRD，不要自行加字段）

`finding.adjudicated@2` 的 payload **只有六个必填键**：

```json
{"schema":"finding.adjudicated@2","source":"gate","code":"<原门禁码>","ruling":"gate_wrong|review_wrong",
 "reason":"<操作员裁决理由，非空>","artifact":{"kind":"...","id":"...","rev":9,"hash":"<64 位小写 sha256>"}}
```

- **禁 `fid`、禁 `verdict`**：它们只属于 v1 评审裁决；`@2` 按 `payload.schema` 显式分流，v1 合法集合一字不改。
- `artifact.hash` 是**制品正文哈希**，不是凭证文件哈希。`closure_debt.py:301` 现在把 `evidence["sha256"]` 传给 `_gate_binding`——这是错的：proof 哈希只用于证明凭证文件本身未被改写，制品哈希必须来自当前债行/当前注册制品并在 domain 内重算。
- 操作员授权走既有 `grant.recorded`，新增 `scope.kind="gate_adjudication@1"`（形状：`artifact=str`、`code=str`；`scope.artifact` 取 `<kind>/<id>@<rev>:<hash>`）。判定：对象/制品/code 三者都匹配、未过期未撤销、**恰好一条**有效授权；零条或多条都拒绝。
- 原 finding 原文不塞进事件 payload：由 `gate_adjudication` 输出投影字段 `finding`（当前消费入口产生的原始 finding 对象），报告单列、不删不覆盖。
- 形状错误统一报 **`E_LEDGER_SCHEMA`**（`ledger_core.py:427` 把 `finding.adjudicated` 并入 `drawing.activated`/`evidence.waived` 那一列），不再混成 `E_SEGMENT_TAMPERED`。

## 3. 四类不可裁决闭集（按底层类别判，换码/改文案/伪造 fid 都不绕过）

1. 账本连续性、哈希、写入 CAS；
2. 制品哈希绑定（含 `E_PRD_HASH_MISMATCH`）；
3. 认证与 capability（含 `E_CAPABILITY`）；
4. REQ-178 四禁区（PRD 超范围共签、删改 ADR/层级/层边/技术选型、收窄范围/豁免 P2/改 REQ-39 上限、二次 argue → `BLOCK_VERDICT_CONFLICT`）。

## 4. 四处真实消费（缺一处 C-26 不算交付）

| 入口 | 落点 | 要求 |
|---|---|---|
| 注册 | `drawing.py` `check_file` | 同一纯函数判 `@2`，通过则把裁决与原 finding 单列进注册结果 |
| 关图 | `drawing.py` `close_drawing` 锁内复核区 | 锁内再判一次；哈希漂移即拒 |
| 收口 | `closure.py` `_collect_fixed`（findings 形成后、`apply_milestone_waivers` 前） | 真实 findings 上消费；摘要只展示 domain 投影 |
| 简报 | `supervisor_brief.py` `extract_context` | `gate_wrong` 逐笔待办（owner + 到期日）、同码第三次升级、`review_wrong` 只入 rubric 校准 |

`gate_adjudication` 只放纯函数（`decide` / `fold_findings` / `gate_wrong_todos` / `brief_escalations`）：零 IO、零账本写入、零墙钟、不调 CLI。`closure_debt._disposition` 也要改成调用它（不要再维护第二套判定）。

## 5. 五条用例（类 `Adjudication`，方法名逐字）与 C-42

1. `AC-214/c1 test_adjudication_unblocks_same_hash`（C-26）：授权 + `@2` + 同制品同哈希同码才解除目标 finding 的阻断，原 finding 单列；**注册、关图、收口三条真实入口都要跑**，不能用债务夹具代证。
2. `AC-214/c2 test_adjudication_bound_to_hash`（C-27）：制品改一个字节，全部消费路径失效，`E_FIELD_MISSING` 阻断且原债保留。
3. `AC-214/c3 test_unadjudicable_codes_rejected`（C-28）：§3 四类闭集逐类拒绝，别名不绕过。
4. `AC-214/c4 test_gate_wrong_creates_todo`（C-29）：`gate_wrong` 逐笔待办有 owner+到期，同码第三次进升级简报；`review_wrong` 只进校准；重复回放不重计、不造事件。
5. `AC-214/c5 test_legacy_events_still_valid`（C-30）：v1 的 `fid/verdict/reason`、评审消费者、`ledger verify --full` 全不变；`@2` 无 `fid` 不污染旧索引。
6. `C-42`：整模块复跑（`{python} -m unittest tests.test_m10_adjudication`）五例全绿。

同时改既有断言（不动语义）：
- `tests/test_event_payload_shapes.py`：`finding.adjudicated` 的 malformed payload 期望码改为 `E_LEDGER_SCHEMA`；
- `tests/test_m10_debt.py:381` 那条改名为 malformed 负例：保留六键、删一个必填键（如 `artifact`），断言真实读者报 `E_LEDGER_SCHEMA`，**不再断言缺 `fid`/`verdict`**。

## 6. 必须自证（命令 + 退出码 + 关键输出贴进 report）

1. C-26 / C-27 / C-28 / C-29 / C-30 五条逐条 → 0
2. `{python} -m unittest tests.test_m10_adjudication` → 0（C-42）
3. `{python} -m unittest tests.test_m10_debt tests.test_event_payload_shapes` → 0
4. 回归：`{python} -m unittest tests.test_m10_waiver tests.test_review_debt` → 0（`test_review_debt` 若仍是 `81 != 76` 的存量红，原样贴出并说明「T04/C-40 负责」，别去改 `tests/support.py`）
5. `py -X utf8 -m codist.drawing check drawings/DRW-0057.md --root . --stage list` → pass
6. `py -X utf8 -m codist.arch check arch/ARCH-0001.md` → exit 0
7. `py -X utf8 -m codist.arch headroom` → 第 1 节每个文件都不负剩余

## 7. 停止线

- 需要改 PRD/AC/图纸/ARCH/账本/码表，或写集外文件 → 停手，写 `blocked.md` 上呈精确缺口。
- 行数放不下 → 报"哪个文件、缺几行、为什么不能等价替换"，**不许删既有校验、不许挤成单行**。
- **不许写 `task.skipped`**（本图后继依赖前驱，superseded 会触发 `E_DEPEND_SKIPPED` 自环）。
- 其余不许停：用例红了就修实现或夹具，直到五条 + C-42 全绿再写回执。

## 8. 评审与回执

- 写 `dispatch/DRW-0057/T14/review-task-r1.md`（只读、不跑测试套件、逐条追问"这条是真实消费路径还是夹具代证"），自己发起：
  `py -X utf8 scripts/review.py --prompt-file dispatch/DRW-0057/T14/review-task-r1.md --out dispatch/DRW-0057/T14/astra-r1.md --model gpt-6.2-astra --effort high --timeout 2400`
- `verdict: pass` 之前只写 `blocked.md`；P0/P1 修完再复审到 pass。
- 回执 `dispatch/DRW-0057/T14/report.md`：首行 `STATUS: done`；逐条"改在哪 → 满足 AC-214/cN → 哪条反例杀死哪个变异"；贴七组命令、行数表、proof 哈希 vs 制品哈希的处置说明。
