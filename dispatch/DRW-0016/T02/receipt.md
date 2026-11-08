# DRW-0016 / T02 收据（REQ-108 / REQ-109，AC-132 / AC-133）

> 本收据只记**可复跑的事实**：命令、退出码、文件名、payload 原文。
> 原始输出：`exit_commands.txt`（四条退出命令）、`demo_identity.out.txt`（往返演示 + 反例）。
> 生成脚本：`run_exit_commands.py`、`demo_identity.py`、`make_identity_fixtures.py`。
> 全部在临时目录里跑；除 `tests/`、`src/codist/` 与本目录外没有写任何路径，真实账本没有新增事件。

## 1 四条退出命令（实测，逐条退出码）

| # | 命令 | 退出码 |
|---|---|---|
| CMD1 | `py -3 -m unittest tests.test_audit_fixes.ReviewRecord tests.test_audit_fixes.SignIdentity -v` | 0（9/9 ok） |
| CMD2 | `py -3 -m unittest tests.test_prd_checks tests.test_prd_consistency tests.test_prd_cases_contract` | 0（116/116 ok） |
| CMD3 | `py -3 -m codist.prd check prd/PRD-0001.md` | 0（10 条既有 `E_AC_UNREACHABLE` warn） |
| CMD4 | `py -3 -m codist.drawing check drawings/DRW-0016.md --stage list` | 0（`pass`） |

全文见 `exit_commands.txt`；CMD3 的 10 条 warn 与施工前逐字相同（未新增/未消除）。

## 2 评审记录：四项 + pass 才放行（AC-132）

`codist.review_placeholder.require_record` 对 `reviews/<id>.rev<n>.review.json` 的判定：

| 输入（`codist.arch register` 真实注册门） | 退出码 | 拒绝码 | `arch.registered` 事件数 |
|---|---|---|---|
| 四项齐全、`conclusion=pass` | 0 | — | 1 |
| 只有 `schema`+`artifact`+`conclusion` 的 stub | 2 | `E_REVIEW_RECORD_INCOMPLETE` | 0 |
| 四项齐全、`conclusion=fail` | 2 | `E_REVIEW_NOT_PASSING` | 0 |
| 四项齐全、`at` 不带时区 | 2 | `E_REVIEW_TIMESTAMP` | 0 |

实测原文（`demo_identity.out.txt` §5）：

```
stub（只有 conclusion）: exit=2 codes=['E_REVIEW_RECORD_INCOMPLETE'] arch.registered=0
结论 fail: exit=2 codes=['E_REVIEW_NOT_PASSING'] arch.registered=0
at 不带时区: exit=2 codes=['E_REVIEW_TIMESTAMP'] arch.registered=0
```

- 四项可从记录顶层或 `review` 子对象读（历史记录把结论/时点/范围放在 `review` 下）。
- 结论闭集 `pass / pass-with-notes / fail`；**只有 `pass` 是放行依据**，其余由
  `review_placeholder.debt_row(...)` 落成 `codist/review-debt@1` 条目（形状同 `review_debt.ITEM_KEYS`）。
- 占位文件仍是「未评审 → 登记为债务」的既有路径（REQ-100/AC-122），本次未收紧；
  收紧的是**评审记录**这一路（A1 的 stub 就是从这里过的）。

## 3 签名身份：confirmation 与账本 payload（AC-133）

### 3.1 默认 `by=agent`

```
confirm exit: 0
confirmation: {"at": "2026-11-08T19:00:00+08:00", "by": "agent", "digest": "defa5886f9f9989dccf7fa0e189607eb1173da21e7d38ee465b6e00ef0ee6d19"}
register exit: 0
payload: {"confirmed_at": "2026-11-08T19:00:00+08:00", "confirmed_by": "agent", "schema": "codist/prd@2", "validator": "codist.prd"}
read-only check exit: 0
```

- `confirmed_by` 是**实际签署者**，`validator` 是**执行写入的工具**：同一 payload 两个字段，值不同。
- 新格式标记 `schema: "codist/prd@2"`：`ledger_core.validate_payload` 对它要求 `validator` 必在，
  且 `validator == confirmed_by` 即拒；历史事件（无 `schema`）不追溯（ratchet）。
- 账本内 `prd.registered` 形状：`confirmed_by`/`confirmed_at` 原 9 键不动，
  新增**可选** `schema`/`validator`/`authorization`（`ledger_shapes.py`）。

### 3.2 操作员显式授权代签（三个事实分别可读）

```
confirm exit: 0
confirmation: {"at": ..., "authorization": "operator@2026-11-08T19:05:00+08:00:操作员授权 agent 代签本轮 PRD（演示）", "by": "agent", "digest": ...}
register exit: 0
payload: {"authorization": "operator@…", "confirmed_by": "agent", "validator": "codist.prd"}
```

`--by agent --authorized-by operator@<时点或决定号>:<理由>` 是唯一的代签入口；
`--by operator` 必须同时给授权来源，否则拒。

### 3.3 越权代签：拒绝 + 留痕位置

| 尝试 | 退出码 | 留痕（临时根账本） |
|---|---|---|
| 手写 `by=operator`（无授权）→ `prd check --stage list` | 2 | 只读，不留痕（`E_FIELD_OUT_OF_RANGE /confirmation/by`） |
| 手写 `by=operator`（无授权）→ `prd register` | 2 | 不落 `prd.registered` |
| `prd confirm --by operator`（无 `--authorized-by`） | 2 | `ledger/current.jsonl` 第 1 条：`capability.denied` |
| `prd confirm --by supervisor`（非本人） | 2 | 同上，`actor_id=supervisor`；文件字节未变 |

`capability.denied` payload 原文：

```
{"actor_id": "operator", "actor_role": "operator", "attempted_type": "prd.confirm",
 "reason": "签署身份不可核：operator 签名没有授权来源：没有显式授权时不得写 confirmed_by=operator（代签请用 --by agent --authorized-by operator@<时点或决定号>:<理由>）"}
{"actor_id": "supervisor", "actor_role": "worker", "attempted_type": "prd.confirm",
 "reason": "签署身份不可核：签署者只能是 ['agent', 'operator'] 之一（默认 agent），实际 'supervisor'；PRD 只能由操作员本人签，或 agent 经显式授权代签"}
```

### 3.4 只读校验

`prd check <file> --root <同类根>` 在已注册版本上退出 0，且：

- 整棵根的逐文件字节快照前后相同（`SignIdentity.test_c5_readonly_verifiable`）；
- 账本事件条数不变；
- 复算 `prd_schema.confirmation_hash(block) == confirmation.digest == 账本 payload.digest`，
  且 `payload.prd_hash == prd_hash(block)`。

## 4 夹具

| 路径 | 用途 | 实测 |
|---|---|---|
| `tests/fixtures/audit/identity/PRD-0001.md` | operator 署名、**没有**授权来源（AC-133 c2 / C-03 的输入） | `prd check --stage list` → exit 2，`E_FIELD_OUT_OF_RANGE` |
| `tests/fixtures/audit/identity/delegated/PRD-0001.md` | agent 代签 + 显式授权来源（正例对照） | `prd check --stage list` → exit 0 |
| `tests/fixtures/audit/resign/PRD-0001.md` | 正文已改、旧签名摘要不符（T03 的 `--resign` 输入） | 本次只落夹具；`--resign` 归 T03 |

`make_identity_fixtures.py` 可重跑（从 `tests.support.sample_block()` 派生，不手写摘要）。

## 5 没有做的事（边界）

- `prd confirm --resign`（REQ-111 / AC-135）没有实现：`prd#resign` 是 T03 的 `authority_of`，
  本任务只落 `tests/fixtures/audit/resign/` 输入夹具。T02 步骤 C-04 因此还红（`exit 2`）。
- 三个新 CLI 能力（`cli:codist.prd#opt:--at / --by / --authorized-by`）需要督导在
  `docs/capability-baseline.json` 登记（`docs/` 不在 worker 写权内），否则
  `tests.test_capability_claim_binding` / `tests.test_code_capability_trace` 的冻结基线断言会红。
