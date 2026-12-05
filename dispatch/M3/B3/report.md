# B3 报告：DRW-0011 施工主链（下）——dispatch / blocked / note

- 派工：B3（只改 `src/codist/**`、`tests/**`、`dispatch/M3/B3/**`、`dispatch/DRW-0011/**`）
- 图纸：`drawings/DRW-0011.md`（`codist/drawing@6`，rev1，已注册；T01/T02 已完成）
- 本轮：T03（dispatch 事件对）、T04（note/inbox 5 秒接手）、T05（施工闭环收据）
- 结论：**T03/T04 实现落地，T05 收据落地**；新增 68 条离线测试，验收子集 119 tests OK。
  全量 4 个失败全部是 `docs/capability-baseline.json` 的 REQ-63 能力基线（B3 边界外），
  督导补丁见 §5。

## 1. 实现

| 文件 | 内容 |
|---|---|
| `src/codist/dispatch.py`（新，399 行） | `dispatch.requested`/`dispatch.ended` 成对事件；`request`/`end`/`once`；runner（`{python}` 替换、timeout、退出码）；提示词 sha256；截断摘录（≤100 行，path+sha256）；`pair_duration` 从两条 `at` 派生耗时；dispatch_id 幂等；失败四档（timeout=1、crash=2、provider_overload=3、auth=4→`BLOCK_AUTH_REQUIRED`）。 |
| `src/codist/note.py`（新，399 行） | note JSON 六字段；`post` 临时文件 + `os.link` 独占发布（目标不存在才成功）；`poll` 只 `scandir`+`stat`，`(mtime_ns,size)` 水位，未变化不打开、超限不整读、瞬时 IO 不推水位；`affects_current` 才进 wake；`handoff(root, now)` 用 claim 文件原子去重、注入时刻派生延迟与 `within_5s`；`pending` 只读唤醒队列。 |
| `src/codist/flow.py`（改，275 行） | 新增 `flow#dispatch`、`flow#note_post`、`flow#note_poll` 与 argparse 子命令；`check --dead-ends/--ladder` 行为不变；`check` 仍不加载账本模块。 |
| `src/codist/ledger_store.py`（小改） | `Ledger.append(..., at=None)`：调用方可注入事件时间；不传时仍 `utc_now_ms()`，旧调用行为不变。 |
| `tests/test_dispatch_events.py`（35 tests） | 事件对、字段、无 duration、`at` 派生、倒序拒绝、幂等/半对/重派、执行指纹（command/classify）冲突、锁内复检、四档、摘录截断、CLI e2e（相对/绝对 root）、幂等重跑。 |
| `tests/test_note_inbox.py`（31 tests） | 格式校验、独占硬链接发布、`.tmp-*` 忽略、水位不重复、未变化不解析、超限不整读、瞬时 IO 重试、`affects_current=false` 不排队、5s/5.001s 边界、时间倒序、worker 不停轮、claim 去重/并发/日志失败、队列并发保留、CLI e2e。 |
| `tests/test_flow_integration.py`（2 tests） | T05 C-01 离线集成链：状态机 → 依赖门 pending → 档 4 → 派工事件对 → note 5 秒接手。 |
| 夹具 | `tests/fixtures/dispatch-once/`（`dispatch.json`、`prompt.md`）与 `tests/fixtures/note-inbox/`；运行产物被夹具 `.gitignore` 忽略。 |

关键口径：

- **事件对**：一次派工恰好一对；`dispatch_id` 同时出现在两条 payload 与 `object.id`；一次重派
  是新 id。`Ledger.append` 的 actor 是 `supervisor`，一对事件在同一把写锁内追加。
- **耗时**：事件里没有任何 `duration`；唯一派生面是
  `dispatch.pair_duration(requested, ended)` = `ended.at - requested.at`（秒），时间倒序拒绝。
- **幂等**：同 id 且 requested payload 相同 → `duplicate(no-op)`，不再启动 runner；请求不同、
  只剩半对 → `conflict`，不补写、不覆盖。锁内二次检查保证不会出现第二对事件。
- **四档**：档 1–3 只写 `tier`、不 block；只有档 4 写 `BLOCK_AUTH_REQUIRED`，且在
  `flow_model.BLOCKED_CODES` 内。`task.blocked` 仍由督导写，dispatch 不越权。
- **note 轮询**：只 `scandir`+`stat`；水位在 `inbox.watermark.json`；`.tmp-*` 被忽略；
  `affects_current=false` 只作审计，不进 wake/队列；`handoff` 的延迟由 `now - note.at`
  派生，≤5s 记 `within_5s=True`，worker 的 `post` 不等待接手。

## 2. 逐条 AC 证据

| AC | 类型 | 证据 | 结果 |
|---|---|---|---|
| AC-10 | 机器 | `py -m codist.flow check --dead-ends` | exit 0，“8 个状态，0 死路” |
| AC-11 | 人工 + 机器夹具 | `tests.test_flow_dependency_gate`（5 tests）与 `tests/test_flow_integration.py`：A=`completed` → B=`pending`，无 `task.blocked` | exit 0 |
| AC-12 | 机器 | `py -m codist.flow check --ladder` | exit 0，“4 档、8 个 blocked 码、依赖门槛一致” |
| AC-14 | 人工 | 夹具账本：`dispatch.requested` @`2026-11-05T04:21:07.355Z` + `dispatch.ended` @`2026-11-05T04:21:07.371Z`，同 id `D-FIXTURE-0001`；`pair_duration=0.016`；无 duration 键。详见 `dispatch/DRW-0011/T05/receipt.md` §4 | 人工判据成立 |
| AC-15 | 人工 | 假时钟：note @`04:00:00.000Z`，`handoff @04:00:05.000Z` → 5.0s / True；`@04:00:05.001Z` → 5.001s / False；worker steps 在接手前跑完。详见收据 §5 | 人工判据成立 |

AC-14 的失败四档（机器）：

| 失败 | tier | blocked_code |
|---|---|---|
| timeout | 1 | null |
| crash | 2 | null |
| provider_overload | 3 | null |
| auth | 4 | `BLOCK_AUTH_REQUIRED` |

## 3. 测试与反例

- 验收子集：`tests.test_dispatch_events tests.test_note_inbox tests.test_flow_model
  tests.test_flow_ladder tests.test_flow_dependency_gate` → **119 tests OK**。
- 新增模块：`tests.test_dispatch_events` 35、`tests.test_note_inbox` 31、
  `tests.test_flow_integration` 2。
- 反例覆盖：缺字段/多字段、非法 kind/timeout/classify、绝对 prompt 路径、缺 prompt 文件、
  时间倒序、重复 dispatch_id、半对事件、同 id 不同请求、档 1–3 出现 blocked 码、码外分类、
  note 缺字段/多字段/坏类型、重复 note_id、超大 note、未变化不重读、超限不整读、
  `affects_current=false` 不唤醒、5.001s 迟到、重复接手、时间倒序。
- 测试会在行为被删掉时失败：去掉 `affects_current` 判断 → 唤醒断言失败；去掉水位 →
  第二次 poll 重复上报；整文件解析超限 → mock 抛错；payload 加 duration → `keys_with_duration`
  失败；pair 不共享 id → `pair_duration` 失败；tier 1–3 写码 → `blocked_code` 断言失败。

## 4. 验收命令与 exit code

| # | 命令 | exit |
|---|---|---|
| 1 | `py -m unittest tests.test_dispatch_events tests.test_note_inbox tests.test_flow_model tests.test_flow_ladder tests.test_flow_dependency_gate` | **0**（119 OK） |
| 2 | `py -m codist.flow check --ladder` | **0** |
| 3 | `py -m codist.drawing check --stage full drawings/DRW-0011.md --root F:\codist` | **0**（pass） |
| 4 | `py -m unittest discover -s tests` | **1**（1697 tests，4 failures，全部 REQ-63 能力基线；见 §5） |
| 5 | `py -m unittest tests.test_flow_integration` | **0**（2 OK） |
| 6 | `py -m codist.flow dispatch --once --root tests/fixtures/dispatch-once` | **0**（recorded） |
| 7 | 同上第二次 | **0**（duplicate(no-op)） |
| 8 | `py -m codist.flow note post --affects-current --root tests/fixtures/note-inbox` | **0** |
| 9 | `py -m codist.flow note poll --once --root tests/fixtures/note-inbox` | **0**（1 新 / 1 唤醒） |
| 10 | 同上第二次 | **0**（0 新） |
| 11 | `py -m codist.portability check --all` | **0**（清理 0 处，冻结 69 处） |

全量日志：`dispatch/M3/B3/fullsuite.final.log`（`*.log` 被根 `.gitignore` 忽略，结果抄录在上表）。

## 5. 全量 4 个失败：REQ-63 能力基线（B3 边界外，督导补丁）

`tests.test_code_capability_trace` 的 `BaselineMatchesEnumerationTest` 与
`RepoLevelRatchetTest` 要求 `docs/capability-baseline.json` 与当前 CLI 枚举逐条相等。
本轮新增 12 个 CLI 能力，基线是冻结快照，必须由**督导**在 `docs/**` 更新；B3 的派工边界
不含 `docs/**`，本轮没有改基线，也没有改测试预期来绕过门禁。

需要追加的 12 条（按 capability 升序；`owner=supervisor`、`due=M4`、`kind=cli`）：

| capability | claimed_by |
|---|---|
| `cli:codist.flow#dispatch` | `REQ-09` |
| `cli:codist.flow#note` | `REQ-10` |
| `cli:codist.flow#opt:--affects-current` | `REQ-10` |
| `cli:codist.flow#opt:--at` | `REQ-10` |
| `cli:codist.flow#opt:--kind` | `REQ-10` |
| `cli:codist.flow#opt:--note-id` | `REQ-10` |
| `cli:codist.flow#opt:--once` | `REQ-09` |
| `cli:codist.flow#opt:--root` | `REQ-09` |
| `cli:codist.flow#opt:--spec` | `REQ-09` |
| `cli:codist.flow#opt:--text` | `REQ-10` |
| `cli:codist.flow#poll` | `REQ-10` |
| `cli:codist.flow#post` | `REQ-10` |

同时：

1. `docs/capability-baseline.json` 的 `ratchet.total` 从 219 改为 **231**；
2. `tests/test_code_capability_trace.py` 的 `FROZEN_BASELINE_DIGEST` 改为
   **`1553a6aa9c19997eb7f8e95f45eb909e5e0cea76534af7f2d3bf594b81cf2031`**
   （`content_hash(排序后的 items)`；已用内存模拟验证：基线集合 == inventory，
   `unclaimed_capabilities == []`）。

复现验证（不写 docs，只在内存里合并）：

```
py -c "import json; from codist.canonical import content_hash; from codist.checklist import enumerate_inventory, repo_capability_claims, unclaimed_capabilities; ..."
# set equal True; unclaimed []; digest 1553a6aa...
```

## 6. codex 只读复审

- 模型/强度：`gpt-6-astra` / `high`，`-s read-only`。
- round 1（任务书 `dispatch/M3/B3/codex-task.md`，输出 `dispatch/M3/B3/codex.md`）：
  **P0=0 / P1=3 / P2=2**。
- round 2（任务书 `dispatch/M3/B3/codex-task-r2.md`）在“Reconnecting”处卡死、未产出
  文件，已废止；round 3 短确认（任务书 `dispatch/M3/B3/codex-task-r3.md`，输出
  `dispatch/M3/B3/codex.r3.md`）：**P0=0 / P1=0 / P2=2**。其中 P2-2 按 round 3 的最小
  修法补了“读实际摘录文件”的断言，最终 **P0=0 / P1=0 / P2=1**（只剩 P2-1）。

### round 1 的 P1 与处置

| # | round 1 finding | 处置 |
|---|---|---|
| P1-1 | 不同执行请求（`command`/`classify`）被误判为幂等重复 | `requested.payload` 新增 `fingerprint = content_hash({base, command, classify})`；`_duplicate_result` 用完整 payload 比较。新增 command/classify 冲突测试。 |
| P1-2 | claim 成功后日志写失败会永久吞 note | claim 文件改为持久的接手事实（含 posted_at/handed_off_at）；`inbox.handoff.jsonl` 改为 best-effort。新增“日志失败不丢 note”测试。 |
| P1-3 | handoff 读改写唤醒队列会覆盖并发新入队条目 | 新增 `_QUEUE_LOCK`，`_merge_wake` 与 `_drop_from_wake` 在锁内重读当前队列再写；新增“handoff 期间新入队保留”测试。 |

### round 1 的 P2 与处置

| # | round 1 finding | 处置 |
|---|---|---|
| P2-1 | 错误类别→四档缺少领域语义依据 | **保留 P2**：档位是 dispatch 侧策略表，照 T02 派工行；REQ-09 的 dispatch 规格没有默认 runner，tier 2 的“声明默认值”由 supervisor fold 在实际推进时提供；dispatch 只记录 tier。`auth` 是三个 error_class 中唯一的终态失败，落档 4 `BLOCK_AUTH_REQUIRED`；通道认证与施工能力授权的区分需要 supervisor 上下文，记为本轮 P2 债务。 |
| P2-2 | 锁内复检缺回归测试 | 新增 `test_lock_recheck_blocks_a_second_pair`：outer runner 调 inner once 先写一对，outer 必须返回 duplicate、只有一对、摘录不被覆盖。round 3 指出只比较账本哈希发现不了摘录文件被覆盖，已补“读取实际摘录文件 == `inner run` 且哈希匹配”的断言。 |

基线边界：codex 独立确认 4 个失败是 `tests.test_code_capability_trace` 的 REQ-63 基线问题，
并核对 §5 的 12 条补丁（231 条 / unclaimed=[] / digest `1553a6aa…cf2031`）一致；该门禁由督导
在 `docs/**` 更新后关闭，B3 不越界。

## 7. 工作区边界

`git status --short`（本轮只新增/修改了允许的路径）：

```
 M src/codist/flow.py
 M src/codist/ledger_store.py
?? dispatch/DRW-0011/T05/
?? dispatch/M3/B3/DONE.md
?? dispatch/M3/B3/codex-task-r2.md
?? dispatch/M3/B3/codex-task-r3.md
?? dispatch/M3/B3/codex-task.md
?? dispatch/M3/B3/codex.md
?? dispatch/M3/B3/codex.r3.md
?? dispatch/M3/B3/report.md
?? src/codist/dispatch.py
?? src/codist/note.py
?? tests/fixtures/dispatch-once/
?? tests/fixtures/note-inbox/
?? tests/test_dispatch_events.py
?? tests/test_flow_integration.py
?? tests/test_note_inbox.py
```

- 没有写 Git、没有写 `ledger/` 真账本、没有改 `drawings/**`、`prd/**`、`reqdiscuss/**`、
  `arch/**`、`OWNERS.json`。
- `dispatch/DRW-0011/T05/receipt.md` 与本报告是允许的收据路径；夹具运行产物
  （`tests/fixtures/*/ledger/`、`dispatch-runs/`、`inbox/`、`inbox.*.json*`）被夹具
  `.gitignore` 忽略，不会误提交。
