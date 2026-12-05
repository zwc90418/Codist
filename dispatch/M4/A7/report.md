# A7（M4.5 链完整性）施工报告

- 状态：**done**（待 codex 复审结论；P0=0 / P1=0 后收口）
- 仓库：`F:\codist`，分支 `main`
- 基线：`HEAD=d7902b2`（= 派工任务书 `745e9a3` + 1 个任务书提交；开工实测即此值）
- 账本：**175 条**（开工 175，完工 175，**0 新事件**）
- 全量测试：**2147 条 OK**（基线 2104 + 新增 43）
- 已注册产物：`drawings/**`、`prd/**`、`arch/**`、`docs/plan.milestones.json` **无 diff**

## 1. 结论

四件事都落地，且都有可复跑收据：

| # | 交付物 | 结果 |
|---|---|---|
| 1 | `prd check --fail-on` + `tests/test_prd_fail_on.py` | 默认 0；`--fail-on E_AC_UNREACHABLE` 在真实 PRD 上退 **3**；未知/空码退 2 |
| 2 | `drawing registry rebuild` + `tests/test_drawing_registry_rebuild.py` | 真实仓库 `--check` **0**；默认跑完 `git diff -- drawings/REGISTRY.json` 为空；幂等 |
| 3 | `ledger_shapes.py` + `tests/test_event_payload_shapes.py` | 36 类全覆盖；175 条真实事件逐条过；`ledger verify --full` 0 |
| 4 | `tests/test_ledger_lock_process.py` | 真两进程；持锁时 `E_LEDGER_BUSY`；`terminate()` 后不死锁 |

codex round1（`codex-round1.md`）判 `P0=0 / P1=3 / P2=1`；四条已修并复审（见 §6）。

## 2. 基线实测

开工时：

```text
git rev-parse --short HEAD  -> d7902b2   （745e9a3 + 任务书提交）
git status --porcelain      -> 空
ledger/current.jsonl        -> 175 条
py -3 -m codist.closure check --milestone M4 --json
  -> ok:true / closed:true / gaps:[] / event_digest_matches:true（seq175）
```

完工后复跑同一命令：`ok:true / closed:true / gaps:[]`，但
`event_digest_matches:false`。这是**预期内的证据漂移**：M4 的 42 条任务证据里有
`{python} -m unittest discover -s tests -t .`，本轮新增 43 条测试后，
`content_digest` 随测试数依次从 `68644a96…`（2104）→ `bfbc92b0…`（2140）→
`d34f5447…`（2147），而账本里 seq175 存的 `evidence_digest` 不变。按派工
§0/§8，本轮**不重收口、不写 `milestone.closed`**；M4 的 re-close 留给督导收口轮
（与 A3 同口径：事件是权威，`--json` 报告漂移）。
`ledger verify --full` 仍 0，账本仍 175。日志：`logs/closure-check-m4-final.txt`。

## 3. 逐项收据

### 3.1 `prd check --fail-on CODE`

实现（`src/codist/prd.py`）：

- `check --fail-on` 可重复，值内也可逗号分隔；只把**点名码**的 finding 视为
  blocking，命中即退 **3**；未点名的 warning 仍不阻断。
- 不传 `--fail-on` 时走原路径（`--strict` 仍是“所有 warning 升 error”、退 2）。
- 未知码 / 空码在跑校验**之前**拒绝：退出 **2**，stderr 首行
  `E_FAIL_ON_UNKNOWN:` / `E_FAIL_ON_EMPTY:`，stdout 为空（不静默忽略）。
- `--strict` + `--fail-on` 同时出现时，strict 的“全量升 error”优先（退 2）。

实跑（`dispatch/M4/A7/logs/`）：

| 命令 | 退出码 |
|---|---|
| `py -3 -m codist.prd check prd/PRD-0001.md` | 0（11 条 `E_AC_UNREACHABLE` 全是 warn） |
| `… --fail-on E_AC_UNREACHABLE` | **3**（预期：真实 PRD 的 11 条不可达 AC） |
| `… --fail-on E_NOPE` | 2（首行 `E_FAIL_ON_UNKNOWN`） |
| `… --strict` | 2（既有语义不变） |
| `py -3 -m unittest tests.test_prd_fail_on` | 12 tests OK |

测试覆盖：无 flag 0 / 带 flag 3 / 多码 / 逗号 / 空码 2 / 未知码 2 /
只升点名码（点名一个不存在的 registered 码仍 0）/ `--strict` 不变 /
`--strict`+`--fail-on` 取更严 / 加 flag 不改 JSON 输出 / 真实 PRD 复跑。

### 3.2 `drawing registry rebuild`

实现（`src/codist/drawing_registry.py` + `src/codist/drawing.py`）：

- `rebuild_entries(root, events)`：按 seq 只认 `drawing.validated`；同 `(id, rev)`
  重复只取第一条且哈希必须一致；每条必须找到 `drawings/<id>.rev<n>.json` 且
  `sha256(raw)==payload.json_hash`、产物 `drawing_hash` / `prd.hash` 与 payload 一致；
  缺失/被改 → `E_REGISTRY_ARTIFACT`，不写、不伪造产物。
- 现有条目有、账本没有 → `E_REGISTRY_ORPHAN`（默认**不删**、不写盘）；
  事件有、条目值不同 → `E_REGISTRY_DRIFT`（默认**不覆盖**、不写盘）；
  账本有事件、registry 缺条目 → `--check` 报 `E_REGISTRY_DRIFT`，默认可安全补齐。
- 默认写回复用 `registry_bytes` + 临时文件 + `os.replace`；同字节不重写。
  `_commit` 的“事件 → 产物 → registry”顺序与 `merged_registry` 语义未动。
- 三个终态码的 fix 写进 `docs/DRAWING-CODES.md` §9.5（非表格段落，避免与 8.x
  校验器码表的投影测试冲突；实现常量在 `drawing_registry.REBUILD_FIXES`）。

实跑：

| 命令 | 退出码 / 结果 |
|---|---|
| `py -3 -m codist.drawing registry rebuild --check` | 0；`drawings/REGISTRY.json 与账本一致：95 条` |
| `py -3 -m codist.drawing registry rebuild` | 0；`已一致`；`git diff -- drawings/REGISTRY.json` 为空 |
| `py -3 -m unittest tests.test_drawing_registry_rebuild` | 8 tests OK（临时根 + 真实账本/产物拷贝） |

测试覆盖：删一条 → 重建恢复且等于原字节；改条目 hash → DRIFT 且不写；
多孤儿 → ORPHAN 且不删；删产物 → ARTIFACT 且不伪造；改产物一个字节 → ARTIFACT；
两次重建字节相同；`--check --json`；真实仓库 `--check` 0 且 registry 字节不动。

codex round1 的 P1-1/P1-2/P2-1 修复（见 §6）：

- 默认写回现在在**同一把写者锁**内完成「读事件 → 核产物 → 比对 → 写回」；
  `--check` 只读、不抢锁。新增 3 条回归：spy 断言默认模式恰调 1 次锁、
  `--check` 0 次、真子进程持锁时默认 rebuild 退 4 且 registry 字节不动。
- 同 `(id, rev)` 重复事件的比较加入 `prd.hash`：只差 prd hash 的重复事件 →
  `E_REGISTRY_DRIFT`，不写（新增回归用例）。
- `--check` 的纯字节/顺序漂移（没有逐条差异可解释时）也生成
  `E_REGISTRY_DRIFT` finding，文本与 JSON 两个分支都可见（新增回归用例）。

### 3.3 剩余事件 payload 形状（36 类）

实现（新增 `src/codist/ledger_shapes.py`，`ledger_core.validate_payload` 接入）：

- `SHAPES: dict[str, Shape]`：36 类逐类声明 `required` / `optional` 键与精确类型
  （`str/int/bool/list/dict`；`dispatch.ended` 的 `exit_code` / `error_class` /
  `tier` / `blocked_code` 允许 `None`，因为它们在生产者的超时/崩溃路径上确实为空）。
- **未知键一律拒**；表里没有的事件类型也拒（不是“只查对象”的兜底）。
- 先查表，再跑原有六组深校验（drawing.validated / task.skipped+resumed /
  milestone.closed / arch.registered / milestones.confirmed / prd.registered）。
- `EVENT_TYPES` 与 `SHAPES` 的 totality 由 `tests/test_event_payload_shapes.py`
  锁住（14 tests：36 类正例 + 每类缺键/多键/类型错 + 175 条真实事件 +
  `ledger verify --full` + 变异测试）。
- 表里未登记类型时的拒绝码沿用账本闭集的 `E_SEGMENT_TAMPERED`（`ledger_codes.py`
  不在本轮允许改动清单，`E_PAYLOAD_SCHEMA` 未登记）；拒绝文案里带
  `E_PAYLOAD_SCHEMA:` 前缀便于定位，不静默放过。**codex round1 P1-3 后追加结构化区分**：
  `validate_payload` 现在只抛 `PayloadSchemaError(LedgerError)`（`error_class =
  "payload_schema"`，码仍是 `E_SEGMENT_TAMPERED`）；消费者用类型/字段即可区分
  「payload 输入拒绝」与「段链损坏」，无需解析文案。段读取面（`verified_events`）
  在链损坏时仍抛普通 `LedgerError`，由回归用例
  `test_append_input_error_and_chain_corruption_are_distinguishable` 锁住。

历史与生产者对照：

- 175 条真实事件只覆盖 6 类（`prd.registered` / `drawing.validated` /
  `milestone.closed` / `milestones.confirmed` / `operator.override` / `arch.registered`）；
  这 6 类的键全部来自真实事件与生产者代码。
- 其余 30 类的形状按**生产者代码**或**需求文档**定：`dispatch.*`（`dispatch.py`）、
  `drawing.closed/reopened`（`drawing.py`）、`capability.denied`
  （`ledger_store.py`）、`system.recovered`（`_ledger_recover.py`）、
  `review.*` / `polish.requested`（`reqdiscuss/codist/REVIEW.draft.md` §7）、
  `note.closed`（REQUIREMENTS §4）、`task.blocked` / `task.unblocked` /
  `loop.started/stopped` / `escalation.raised`（FLOW §3.3/§7/§8）、
  `grant.issued`（`arch_impact.GRANT_KEYS`）。没有生产者的类型（`drawing.rejected`、
  `finding.*`、`proposal.*` 等）取文档/消费者实际读取的最小身份键，不用“猜默认值”。

既有测试的必要修订（收紧写入口，不是放宽）：

- `loop.started`：`{}` → `{"degraded": false}`（REQUIREMENTS R1 的 `degraded` 标记）。
- `loop.stopped`：`{}` → `{"reason": ...}`（FLOW：`LEDGER_UNRECOVERABLE` 记在 reason）。
- `system.recovered`：`{}` → `{head_seq, head_last_hash, chain_len}`（真实 producer）。
- `note.recorded`：`{"note": ...}` → `{note_id, kind, affects_current, text}`（note@1）。
- `escalation.raised`：`{}` → `{reason, object, detail, suggested_action}`（FLOW §7）。
- `drawing.closed/reopened` 的临时夹具补全 producer 四/六段授权字段。
- 旧口径 `dispatch.requested.payload.task_id` 不再能写进新账本；只读解析层仍兼容，
  `tests/test_task_freeze.py` 已改成“只读解析 + append 必拒”。

### 3.4 跨进程锁

`tests/test_ledger_lock_process.py`（2 tests OK）：

- 子进程 `sys.executable -c` 持 `Ledger(root).locked()`，打印 `locked` 后 sleep；
- 父进程等 `locked`（10s 上限）后 `append` → `LedgerBusy`（`E_LEDGER_BUSY`），
  账本仍是 1 条且 `verify` 可读；
- 子进程正常退出后 append 成功，`verify --full` 子进程退 0；
- 子进程 `terminate()` 后重试 append（5s 上限）成功，`verify --full` 退 0；
- 全程 `TemporaryDirectory`，不碰真实账本；子进程收尾有 10s 上限。

## 4. 验证与收据

| 判据 | 结果 | 日志 |
|---|---|---|
| `prd check` 无 flag | 0 | `logs/prd-check-default.txt` |
| `prd check --fail-on E_AC_UNREACHABLE` | **3**（预期） | `logs/prd-check-fail-on.txt` |
| `prd check --fail-on E_NOPE` | 2，首行 `E_FAIL_ON_UNKNOWN` | `logs/prd-check-unknown-code.txt` |
| `drawing registry rebuild --check` | 0（95 条） | `logs/registry-check.txt` |
| `drawing registry rebuild` | 0；registry 无 diff | `logs/registry-rebuild.txt`、`logs/git-diff-registry.txt`（0 字节） |
| `ledger verify --full` | 0（175 条） | `logs/ledger-verify-full.txt` |
| 13 图 `--stage list` | 全部 0 | `logs/drawing-stage-list.txt` |
| `DRW-0014 --stage full` | 0 | `logs/drw-0014-full.txt` |
| 全量测试 | **2147 tests OK** | `logs/full-tests-round3.txt` |
| 账本条数 | 175 | `logs/git-status.txt` + 实测 |
| 已注册产物 | 无 diff | `logs/git-diff-stat.txt` |

`git status --porcelain` 只有允许文件 + 新增测试/模块 + `dispatch/M4/A7/**`；
`drawings/**`、`prd/**`、`arch/**`、`docs/plan.milestones.json` 无改动；
`docs/TODO.md` 未动（留给督导收口）。

## 5. 必要附带改动（请评审确认）
1. **`docs/capability-baseline.json` + `tests/test_code_capability_trace.py` 的冻结摘要**：
   新增 CLI 能力（`cli:codist.prd#opt:--fail-on`、`cli:codist.drawing#registry` /
   `#rebuild` / `#opt:--check`）必须进 REQ-63 的能力基线，否则
   `test_baseline_is_exactly_the_current_inventory` /
   `test_real_claims_leave_the_frozen_baseline_green` 必红。
   4 条分别用 `AC-68`（fail-on）与 `REQ-86`（registry 可重建索引）认领；
   `total` 320 → 324，冻结摘要同步更新。该文件不是图纸/PRD/ARCH/计划产物。
2. **`docs/DRAWING-CODES.md` §9.5**：登记重建入口的三个终态码与 fix；
   用非表格段落，避免与 8.x 校验器码表的逐行投影测试冲突。
3. **测试夹具补键**：见 §3.3 列表；全部是把 `{}`/最小对象升到真实 producer 契约，
   没有把任何判据放宽。

## 6. codex 评审

- `codex-round1.md`：`P0=0 / P1=3 / P2=1 / REVISE`。四条与修复：
  - **P1-1** 重建从读取到写回未持写者锁（并发注册会被旧快照覆盖）→ 默认模式整段
    放在 `Ledger(root).locked()` 内；`--check` 不抢锁；新增 spy + 真子进程持锁回归。
  - **P1-2** 同 `(id, rev)` 重复事件只比 `drawing_hash/json_hash`，漏 `prd.hash`
    → `seen` 三元组比较；新增只差 prd hash 的重复事件回归，必须 `E_REGISTRY_DRIFT`。
  - **P1-3** payload 输入拒绝与链损坏只能靠文案区分 → 新增
    `PayloadSchemaError(LedgerError)` + `error_class="payload_schema"`（码仍
    `E_SEGMENT_TAMPERED`）；补「append 坏 payload vs 段被改」结构化区分回归。
  - **P2-1** `--check --json` 的纯字节/顺序漂移没有 finding → 新增
    `byte_drift_finding()`，文本与 JSON 共用同一 findings 列表。
- `codex-round2.md`：**ACCEPT，P0=0 / P1=0 / P2=0**。四条全部 CLOSED：
  - P1-1：确认读事件/核产物/比对/写回在同一 `Ledger.locked()` 内（内存探针执行序
    `enter → read_registry → read_events → verify_artifacts_compare → write → exit`），
    异常退出先释放锁，`--check` 不取锁、Busy 退 4；
  - P1-2：三种重复哈希冲突（drawing/json/prd）均退 3 且禁止写回；相同重复事件
    保留首条且首条产物仍逐条核验；
  - P1-3：坏 payload 输入与重算封套后的坏链可按类型区分，CLI 退出码/首行不变；
  - P2-1：纯字节漂移在文本与 JSON 两个分支都报 `E_REGISTRY_DRIFT`、退 3。
- 到 `P0=0 / P1=0` 才写 `DONE.md`（本轮已写）。

## 7. 明确不做（与派工 §8 一致）

- 不改图纸/PRD/ARCH/计划；不重收口；不写 `milestone.closed`；不做 M5 评审机器；
- 不实现 `prd confirm`、`register --json` 人类版、DRAWING 样例、L1.5；
- 不为通过而放宽任何判据，不静默忽略未知键。
