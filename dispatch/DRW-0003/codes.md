# DRW-0003 / T03：收口拒绝面的码面判定

> 合同：`drawings/DRW-0003.md` 机器块 `tasks[2]`（T03，只读）。任务书：`dispatch/DRW-0003/T03/prompt.md`。
> 判定对象是 `src/codist/closure.py`（T02 交付）与 `src/codist/closure_model.py` 的全部拒绝路径；
> 码面只读 `src/codist/drawing_codes.py`、`src/codist/ledger_codes.py`、`docs/DRAWING-CODES.md`、
> `OWNERS.json`，复跑收据只用 `tests/test_drawing_codes_have_fix.py`。
> 本文件只是判定收据：不改代码、不改码表、不提交 Git。

## 1. 结论

**本图不新增任何错误码。** `drawing_codes.py` 与 `docs/DRAWING-CODES.md` 一个字不改。

- 六种情形里，五种各指到一个**既有**码，一种（重复收口）按合同是**幂等成功**，本来就不该有码。
- 没有一条拒绝走“无码”路径：`closure` / `closure_model` 里出现的每个码，要么在
  `DRAWING_CODES` 或 `LEDGER_CODES` 里登记，要么是 CLI 约定的 `E_USAGE`（§5）；因此 D-02 的
  `propose(fix-only)` 触发条件（收口用了未登记码）**没有发生**。
- 码面复跑：`tests.test_drawing_codes_have_fix` 退出 **0**，`Ran 7 tests ... OK`（§6）。

## 2. 六种情形总表

| # | 情形 | 既有码 | 出口码 | message 怎么区分 |
|---|---|---|---|---|
| 1 | 里程碑还没收口就 `confirm` | `E_MILESTONE_NOT_READY` | 2 | stdout `缺口 N：` + 逐条 `- E_MILESTONE_NOT_READY [L0/L1] <subject>: <detail>`；没有“已收口（冻结）”字样 |
| 2 | 已收口（冻结）后证据再变 | `E_MILESTONE_NOT_READY`（冻结门，T04 交付后） | 2（`drawing check` 的 finding） | 冻结门 message 写明“该里程碑已收口（冻结）”；`closure.confirm` **判据全绿时**退 0、幂等；证据失败时先退 2 |
| 3 | 里程碑不存在 | `E_MILESTONE_UNKNOWN` | 3 | stderr `E_MILESTONE_UNKNOWN: 里程碑 M9 不在 docs/plan.milestones.json 的已确认划分里` + 正确的 fix |
| 4 | 输入缺失（plan / PRD / 账本读不到） | `E_BLOCK_MISSING`、`E_BLOCK_NOT_JSON`、`E_TYPE_MISMATCH`、`E_REGISTRY_MISMATCH`、`E_SEGMENT_TAMPERED`、`E_HEAD_MISMATCH` | 3 | stderr `码: 点名文件与原因`；不同文件/原因用不同既有码，原因写在 detail |
| 5 | 证据复跑失败（退出码不符 / 命令失败） | `E_MILESTONE_NOT_READY` | 2 | 仍是 L1 缺口：`[L1] <图/任务/证据>: 实际退出 X，期望 Y` 或“未执行或执行失败（无退出码）” |
| 6 | 重复收口（同 digest） | **无码**（幂等成功，不是错误） | 0 | stdout `已收口（未追加事件）`；`--json` 的 `appended:false`、`idempotent:true` |

> 出口码口径与合同一致：`check` 只判据（全绿 0 / 有缺口 2 / 输入错 3）；`confirm` 有缺口同样 2 且不写事件，
> 全绿才写，重复写幂等 0。第 6 行不是“被拒绝”，是“拒绝追加第二条事件”，所以没有错误码。

## 3. 逐条判定

### 3.1 里程碑还没收口就 `confirm` → `E_MILESTONE_NOT_READY`（退出 2，不写事件）

**触发命令**（隔离夹具，不碰本仓账本）：

```powershell
$env:PYTHONPATH="src"
py -3.12 -m unittest tests.test_milestone_close
```

覆盖 `test_missing_req_coverage_is_rejected`、`test_confirm_refuses_gaps_without_writing` 等；
临时夹具复跑的实际输出（摘 REQ 覆盖 + 改坏一条证据退出码）：

```text
M1 判据：L0 2 REQ / 4 AC；L1 3 任务证据 / 4 AC 证据
缺口 2：
- E_MILESTONE_NOT_READY [L0] REQ-02: REQ-02 没有被任何已注册图的 scope.req_refs 覆盖
- E_MILESTONE_NOT_READY [L1] DRW-0001/T01/C-01: DRW-0001/T01/C-01 实际退出 0，期望 1；且本任务没有同命令的绿灯配对
fix: 先收口前置里程碑，或按 DEC-10 的引导期例外登记收口器图
```

- **码**：`E_MILESTONE_NOT_READY`，`closure_model._gap()` 统一构造，登记在 `drawing_codes.py` §8.14
  与 `docs/DRAWING-CODES.md` §8.14。
- **message 区分**：文本面每一行以 `- E_MILESTONE_NOT_READY [L0]` 或 `[L1]` 开头，后接
  `<subject>: <detail>`；`[L0]` 是覆盖缺口（REQ/AC 没被已注册图覆盖），`[L1]` 是证据缺口
  （命令没跑出期望退出码）。`--json` 里对应 `gaps[].code`、`gaps[].level`、`gaps[].subject`、
  `gaps[].detail`。`check` 在同样的缺口后还会打印“未收口（判据与事件无关）”；`confirm` 在这里
  直接返回 2，不进入 append 分支。
- **为什么不新增码**：这是“判据有缺口”，不是新的错误类别；码表 8.14 的 fix 已写“先收口前置里程碑，
  或按 DEC-10 的引导期例外登记收口器图”。任务书 T03/D-01 也把“未收口”与“已冻结”都指向这个既有码。

### 3.2 里程碑已收口（冻结）后再变证据 → 收口器幂等成功；冻结门用 `E_MILESTONE_NOT_READY`

这个情形有两层，必须分开写，否则会把“幂等”误写成“错误”：

**(a) `closure.confirm` 自身的面：不报错，幂等成功（无码）。**

`confirm` 的顺序是**先判据、后事件**：本轮判据有缺口（L0/L1）时直接退 2、不进入幂等分支；
判据全绿后才按 `milestone_id` 找已存在事件。找到就 `idempotent=true`、退 **0**、**不追加第二条事件**，
不改写历史 `evidence_digest`；本轮 digest 与事件 digest 不同时，只在 `--json` 里报
`event_digest_matches:false`，文本打印“已收口（未追加事件）”和“本次证据摘要与历史事件不一致；
事件是权威”；锁内竞争窗口发现另一写者已收口，走同一分支，仍退 0。
**已收口后证据复跑失败仍退 2**（缺口优先于幂等），事件不变。

本仓的现成事实：M1 已在 seq 75 收口（digest `ea5c7ec5…`），T02 之后全量测试条数增长使复算 digest
漂移；`confirm` 仍按 `milestone_id` 幂等退 0、没有第二条 M1 事件（见 `dispatch/DRW-0003/T02/review.md` §4）。

**触发命令**：

```powershell
$env:PYTHONPATH="src"
py -3.12 -m unittest tests.test_closure_idempotent
```

**(b) “证据再变”的拒绝面在冻结门（T04）：`E_MILESTONE_NOT_READY`（`drawing check` 退出 2）。**

已收口里程碑里的图要改证据，必须先升 revision 重新注册；T04 的注册前置会在
`drawing.check_file` 里加一条 `path:"/milestone"` 的 finding，码仍是
`E_MILESTONE_NOT_READY`，message 明确写：

```text
该里程碑已收口（冻结），要改先 operator.override 并重新收口
```

带合规 `operator.override`（`reason`、`capability_ref` 非空，`scope.drawing_id` 匹配）才放行；
账本里已有完全相同的 `(drawing_id, revision, drawing_hash)` 的 `drawing.validated` 时，
重复校验幂等放行。

**触发命令**（T04 交付后；T03 施工时该门尚未落地，只判码面）：

```powershell
$env:PYTHONPATH="src"
py -3.12 -m unittest tests.test_milestone_frozen
```

**message 区分**：同一个 `E_MILESTONE_NOT_READY` 在两种情形下靠 message 与入口区分——
未收口是 `closure` 的“缺口 N + 逐条 [L0/L1] 详情”，冻结是 `drawing` 注册面的
“该里程碑已收口（冻结）…”。这条一码两义是**有意的取舍**，代价见 §4.2。

### 3.3 里程碑不存在 → `E_MILESTONE_UNKNOWN`（退出 3）

**触发命令**（本仓可跑，只读）：

```powershell
$env:PYTHONPATH="src"
py -3.12 -m codist.closure check --milestone M9
```

实际输出：

```text
E_MILESTONE_UNKNOWN: 里程碑 M9 不在 docs/plan.milestones.json 的已确认划分里
fix: 把 milestone 改成 docs/plan.milestones.json 里已确认的 id
```

- **码**：`E_MILESTONE_UNKNOWN`，登记在 `drawing_codes.py` §8.14 / `docs/DRAWING-CODES.md` §8.14；
  `closure._scope()` 在“该里程碑没有任何 REQ 且不在 plan.milestones 里”时抛 `InputError`，`main`
  统一按 3 退出。
- **message 区分**：与 `E_MILESTONE_NOT_READY` 的区别是“里程碑本身不在已确认划分里”（输入错误，
  3）而不是“里程碑存在但判据有缺口”（判据缺口，2）。若里程碑在 plan 里但没有任何 REQ，
  走的是 L0 缺口 `E_MILESTONE_NOT_READY`（“里程碑 Mx 在 plan 里没有任何 REQ”），不是本码。
- **为什么不新增码**：码表 8.14 已有该码，fix 文案也正好对题。

### 3.4 输入缺失（plan / PRD / 账本读不到）→ 既有结构码（退出 3）

`closure` 的输入层统一抛 `InputError`，白名单是
`E_BLOCK_MISSING`、`E_BLOCK_NOT_JSON`、`E_TYPE_MISMATCH`、`E_REGISTRY_MISMATCH`、
`E_MILESTONE_UNKNOWN`、`E_LEDGER_MISSING`、`E_SEGMENT_TAMPERED`、`E_HEAD_MISMATCH`。
逐个子情形：

| 子情形 | 码 | detail（message 区分点） | 出口 |
|---|---|---|---|
| `docs/plan.milestones.json` 不存在 / 读不了 | `E_BLOCK_MISSING` | `读不到 docs/plan.milestones.json` | 3 |
| plan 不是合法 JSON | `E_BLOCK_NOT_JSON` | `docs/plan.milestones.json 不是合法 JSON` | 3 |
| plan 不是对象 | `E_TYPE_MISMATCH` | `docs/plan.milestones.json 必须是 JSON 对象` | 3 |
| plan 缺 `requirement_milestone` | `E_TYPE_MISMATCH` | `docs/plan.milestones.json 缺少 requirement_milestone` | 3 |
| plan 的 `milestones` 不是数组（如数字） | `E_TYPE_MISMATCH` | `docs/plan.milestones.json 的 milestones 必须是数组` | 3 |
| `prd/` 下没有可读的 `codist-prd` 机器块（含解析失败、块不是对象） | `E_BLOCK_MISSING` | `prd/ 下没有可读的 codist-prd 机器块` | 3 |
| `drawings/REGISTRY.json` 存在但格式坏 | `E_REGISTRY_MISMATCH` | `drawings/REGISTRY.json 不可用` | 3 |
| 账本目录存在但当前段缺失 / 段损坏 / seq 断链 | `E_SEGMENT_TAMPERED` | 例：`current.jsonl seq=1: 当前段缺失` | 3 |
| `HEAD.json` 的 `segment` 不是规范段名 | `E_HEAD_MISMATCH` | `HEAD.segment 必须是账本内的规范相对段名` | 3 |
| 账本目录整个不存在 | **不报错** | 按“零事件、未收口”处理（W-11：缺事件不等于已收口） | 0 或判据缺口 2 |
| `docs/closure/<M>.json` 存在但坏 | `E_BLOCK_NOT_JSON` / `E_TYPE_MISMATCH` | 投影文件不是合法 JSON / 不是对象 | 3 |

**触发命令**（空 root 复现 plan 缺失；账本子情形在仓库副本上删 `ledger/current.jsonl`）：

```powershell
$env:PYTHONPATH="src"
$tmp = Join-Path $env:TEMP ("codist-t03-" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path $tmp | Out-Null
py -3.12 -m codist.closure check --milestone M1 --root $tmp
```

实际输出（退出 3）：

````text
E_BLOCK_MISSING: 读不到 docs/plan.milestones.json
fix: 确认 docs/plan.milestones.json 存在，并由 codist.milestones confirm 生成
````

- **码**：plan/PRD/注册表侧是 `drawing_codes.py` 的 §8.1/§8.10 既有码；账本侧是
  `ledger_codes.py` 的既有码（`E_LEDGER_MISSING`、`E_SEGMENT_TAMPERED`、`E_HEAD_MISMATCH`）。
- **message 区分**：同一个 `E_BLOCK_MISSING` 在 plan 与 PRD 两种场景下 detail 不同
  （`读不到 docs/plan.milestones.json` vs `prd/ 下没有可读的 codist-prd 机器块`）；
  `E_LEDGER_MISSING` 虽在 `InputError.ALLOWED` 里，但当前读面 `Ledger.verified_events()` 对
  “整个账本目录不存在”返回零事件，实际可达的是 `E_SEGMENT_TAMPERED`（段缺失/坏/断链）与
  `E_HEAD_MISMATCH`（`HEAD.segment` 非规范段名）。`closure` 的读面不跑 `verify`，所以
  “HEAD 与链尾不符”这类 verify 面拒绝不在收口路径上。
- **为什么不新增码**：这些是“输入不可用”，不是“收口判据有缺口”；结构码与账本码都已登记，
  重造一套 `E_CLOSE_INPUT_*` 只会让一张图两套错误分类。
- **fix 输出（T03 fix-only 已收敛）**：`closure._print_fix` 按上下文给对症文案——plan/PRD 的
  `E_BLOCK_MISSING` / `E_BLOCK_NOT_JSON` / `E_TYPE_MISMATCH` 各给对应 fix；账本码查
  `ledger_codes.LEDGER_CODES`；`E_USAGE` 也带 fix 行。拒绝路径现在都是“码 + fix”，见 §4.2 第 2 条。

### 3.5 证据复跑失败（退出码不符 / 命令失败）→ `E_MILESTONE_NOT_READY`（退出 2，不写事件）

`closure._run_evidence()` 在账本锁外逐条复跑；`closure_model.l1_closure()` 把所有失败折成 L1 缺口：

| 失败形态 | message 区分点 |
|---|---|
| 退出码不符 | `<图/任务/证据> 实际退出 X，期望 Y` |
| 命令为空 / 缺 `step.run` | `<...> 缺少 step.run 或命令/expect_exit 为空` |
| 超时（`TimeoutExpired`） | `<...> 未执行或执行失败（无退出码）`，结果里 `timeout:true` |
| 子进程起不来（`OSError`） | 同上，`actual_exit=None` |
| AC command 不符 | `<AC-id> 实际退出 X，期望 Y` |
| AC file 证据缺失 | `<path> 不存在或不包含 '<contains>'` |
| manual AC 无有效记录 | `<AC-id> 没有有效的人工记录（谁/何时/依据缺失或已过期）` |
| 红转绿控制（expect≠0、actual=0，且有同命令绿灯配对） | **不算缺口**，记 `red_control_flipped`（不算拒绝） |

**触发命令**：

```powershell
$env:PYTHONPATH="src"
py -3.12 -m unittest tests.test_milestone_close
py -3.12 -m unittest tests.test_closure_idempotent
```

第二个文件里的 `test_timeout_becomes_a_gap_instead_of_a_crash` 专门钉住“超时是缺口、不是崩溃”。

- **码**：仍是 `E_MILESTONE_NOT_READY`；`closure._print_text()` 对每条 gap 固定打印这个码。
- **message 区分**：靠 `[L1]`、subject（`DRW-xxxx/Txx/C-xx` 或 `AC-xx`）与 detail 的失败形态；
  `--json` 里同样有 `gaps[].code/level/subject/detail`。
- **为什么不新增码**：证据没复跑过不是新的错误类别，只是 L1 的缺口；“缺口码”已经在 8.14 登记。
  红转绿控制必须继续按“配对放行 + 留痕”处理，不能为了让它变绿去加码或放宽。

### 3.6 重复收口（同 digest）→ 无码，幂等成功（退出 0）

**触发命令**（隔离夹具连跑两次 `confirm`）：

```powershell
$env:PYTHONPATH="src"
py -3.12 -m unittest tests.test_closure_idempotent
```

实际行为：

```text
第一次：已写入 milestone.closed      （事件数 1）
第二次：已收口（未追加事件）          （事件数仍 1，退出 0）
```

`--json` 第二次的关键字段：`ok:true`、`closed:true`、`appended:false`、`idempotent:true`、
`event_digest_matches:true`（同 digest）或 `false`（证据已漂移，仍不改写历史）；`gaps:[]`。
**前提是本轮判据全绿**：已收口后证据复跑失败时，`confirm` 先退 2（缺口优先），不进入幂等分支，
也不追加事件。

- **码**：**没有码**。按 R7、合同 C2-1 与 T02 的实现，幂等键是 `milestone_id`（digest 只是证据指纹）；
  `W-04` 的负例“不许追加第二条事件”由幂等分支满足，不产生错误。
- **message 区分**：文本只有“已收口（未追加事件）”；`--json` 用 `appended/idempotent/
  event_digest_matches` 区分“本次没写、历史未变”。
- **为什么不做成错误码**：做成错误会让重试看起来失败、让 T07 的 `confirm --json` 期望 0 无法成立，
  也与 R7 的幂等语义相反：重复请求本来就可确证为已收口。

## 4. 结论：本图不新增错误码

### 4.1 理由

1. **码表是单一事实**：`drawing_codes.DRAWING_CODES` 是闭集常量，`docs/DRAWING-CODES.md` 是它的
   逐行投影，`tests/test_drawing_codes_have_fix.py` 逐行比对；`ledger_codes.LEDGER_CODES` 是账本侧
   既有码。收口用到的每个码都已登记（`E_USAGE` 走 CLI 约定，见 §5）。
2. **语义已经够用**：六种情形只涉及两个“收口语义码”——`E_MILESTONE_NOT_READY`（判据缺口 + 冻结）
   与 `E_MILESTONE_UNKNOWN`（里程碑不存在），再加上输入结构码与账本码；没有出现“现有码无法表达、
   只能新造”的情形。真正不属于错误的那一种（重复收口）按合同就是幂等成功。
3. **新增码的成本是三处联动，且第二处不在本图权限内**：新码必须同时改
   ① `src/codist/drawing_codes.py` 的闭集（含分组与归属）、② `docs/DRAWING-CODES.md` 的逐行投影、
   ③ 本收据/测试；而 ② 的属主是**已收口的 DRW-0002/T01**（`OWNERS.json`：
   `docs/DRAWING-CODES.md` → `DRW-0002/T01`；`drawings/DRW-0002.md` 里 `drawing_codes` 模块也归
   T01）。本图没有该文档的写权，硬改等于重开已收口的图（还会撞上 REQ-73 的冻结门）。
4. **合同已经把这件事定为“判定不新增”**：P0-5 与 T03 的 `must_not` 明写“不得新增错误码”，
   T04 也沿用“冻结用既有 `E_MILESTONE_NOT_READY`”。本判定是对合同的复核，不是重新选型。

### 4.2 代价与残留（必须让下一个消费者看见）

1. **一码两义**：`E_MILESTONE_NOT_READY` 同时表示“未收口（判据缺口）”和“已收口（冻结）”。
   机器消费者不能只读码就分支，必须读 `gaps[].detail` / `path == "/milestone"` / 入口上下文；
   这正是 R6 想避免的“从文案猜状态”。当前接受它，是因为新拆一个码要动已收口图的文档属主，
   代价更大；**如果未来有消费者必须用码区分这两态**，应在新图（DRW-0004/0005）里一次性加码并
   升版码表，而不是在 T03 里偷偷加。
2. **fix 文案面已收敛（T03 fix-only）**：`closure._print_fix` 现在按上下文给对症文案——
   plan/PRD 的 `E_BLOCK_MISSING`/`E_BLOCK_NOT_JSON`/`E_TYPE_MISMATCH`、账本码（查
   `ledger_codes.LEDGER_CODES`）、`E_USAGE` 都打印 fix 行；拒绝路径满足 W-12 的“码 + fix”。
   若后续新增拒绝入口，仍走同一 `_print_fix`，不另造文案。
3. **冻结门在 T03 施工时尚未落地**：第 2 条的 `(b)` 是 T04 的交付点（`drawing.py` 的注册前置 +
   `tests/test_milestone_frozen.py`）；T03 只判“码面用哪个码、message 怎么区分”，不实现、不预跑。
   若 T04 施工时改用别的码，本判定就失效，需要回来重判。
4. **不把 message 当稳定 API**：上文的 message 都来自当前实现（2026-11-02 的 `closure.py` /
   `closure_model.py`），可作为人工排障与评审依据；机器消费者应依赖 `code`、`level`、
   `appended`、`idempotent`、`event_digest_matches` 与出口码，而不是中文文案。

## 5. 码面自检：收口用到的每个码都有登记

对 `src/codist/closure.py` 与 `src/codist/closure_model.py` 做字面量检索，得到 9 个 `E_*` 码；
逐一对照登记处：

| 码 | 登记位置 | 在收口里的用途 |
|---|---|---|
| `E_BLOCK_MISSING` | `drawing_codes.py` §8.1 / `DRAWING-CODES.md` §8.1 | plan/PRD 读不到 |
| `E_BLOCK_NOT_JSON` | 同上 §8.1 | plan/投影不是合法 JSON |
| `E_TYPE_MISMATCH` | 同上 §8.1 | plan/投影不是对象或缺 `requirement_milestone` |
| `E_REGISTRY_MISMATCH` | `drawing_codes.py` §8.10 / `DRAWING-CODES.md` §8.10 | `drawings/REGISTRY.json` 坏 |
| `E_MILESTONE_UNKNOWN` | `drawing_codes.py` §8.14 / `DRAWING-CODES.md` §8.14 | 里程碑不存在（§3.3） |
| `E_MILESTONE_NOT_READY` | 同上 §8.14 | 判据缺口、证据失败、冻结（§3.1/3.2/3.5） |
| `E_LEDGER_MISSING` | `ledger_codes.py` | 输入白名单保留；当前读面把“无账本”当零事件，实际不触发 |
| `E_SEGMENT_TAMPERED` | `ledger_codes.py` | 段缺失/损坏/断链 |
| `E_HEAD_MISMATCH` | `ledger_codes.py` | `HEAD.segment` 非规范段名（`_scan` 拒绝） |

另有两个不在“六种”里、但同样是拒绝路径的入口码，也都已登记，不需要新码：

| 码 | 登记位置 | 收口里的用途 |
|---|---|---|
| `E_USAGE` | CLI 约定（`closure.main` 直接打印，不入码表；`ledger_codes.py` 注释写明“只属于 CLI”） | 缺 `--milestone` / 参数非法，退 3（`W-01`） |
| `E_LEDGER_BUSY` | `ledger_codes.py` | `confirm` 锁内 append 遇忙，退 2（可重试，不是篡改） |

结论：**没有未登记码**；D-02 的停止条件未触发。

## 6. 证据：C-01 复跑

```powershell
$env:PYTHONPATH="src"
py -3.12 -m unittest tests.test_drawing_codes_have_fix
```

| 项 | 值 |
|---|---|
| 退出码 | **0** |
| 输出 | `Ran 7 tests in 0.007s` / `OK` |
| 复跑日期 | 2026-11-02 |
| 证明什么 | 码表闭集常量与 `docs/DRAWING-CODES.md` 仍逐行互相投影（码/组/fix/归属一致），每个码仍有 fix；`drawing_codes` 本任务未改 |
| 不证明什么 | 不覆盖 `closure` 的拒绝路径本身；六种情形的判定来自对 `closure.py` / `closure_model.py` 的逐路径阅读，以及 §3 的夹具/CLI 复跑（均只读或临时 root） |

## 7. 边界与未做

- 未改 `src/codist/drawing_codes.py`、`docs/DRAWING-CODES.md`、`src/codist/closure.py`、
  `src/codist/closure_model.py`；未新增错误码；未改测试、图纸、PRD、账本。
- 未实现 T04 的冻结门，只判它的码面与 message 口径；未跑 `tests.test_milestone_frozen`
  （T04 交付后才存在）。
- 未提交 Git；本文件与 `dispatch/DRW-0003/T03/receipt.md` 是 T03 的全部写入。
