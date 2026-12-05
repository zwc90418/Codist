# B3 只读复审任务：DRW-0011 T03/T04/T05（dispatch / note / 收据）

你是只读评审。请**不要修改任何文件**，只输出 findings。工作区 `F:\codist`，Python 3.12，
`$env:PYTHONPATH='F:\codist\src'`。

## 本轮范围

实现 DRW-0011 的 T03（dispatch 事件对）、T04（note/inbox 5 秒接手）与 T05（施工闭环收据）。
允许的改动面：`src/codist/**`、`tests/**`、`dispatch/M3/B3/**`、`dispatch/DRW-0011/**`。
不写 Git、不写真账本、不改 `drawings/**`、`prd/**`、`reqdiscuss/**`、`arch/**`、`OWNERS.json`。

新增/修改的文件：

- `src/codist/dispatch.py`（新）：`dispatch.requested`/`dispatch.ended` 成对事件、runner、
  提示词 sha256、截断摘录、幂等（dispatch_id）、失败四档。
- `src/codist/note.py`（新）：note JSON 格式、原子 rename 发布、mtime/size 水位轮询、
  `affects_current` 唤醒、`handoff(root, now)` 5 秒接手。
- `src/codist/flow.py`（改）：新增 `dispatch --once`、`note post`、`note poll --once`；
  `check` 行为保持不变。
- `src/codist/ledger_store.py`（小改）：`Ledger.append` 增加可选 `at=` 以注入时钟；
  不传时仍取 `utc_now_ms()`，旧行为不变。
- `tests/test_dispatch_events.py`、`tests/test_note_inbox.py`（新）与两个入口夹具。

## 必查点（逐条给结论；有 finding 写 file:line、级别 P0/P1/P2、可复现证据）

### AC-14 / dispatch

1. 一次派工是否恰好一对事件；两条事件是否用同一 `dispatch_id` 关联（payload 与 object.id）。
2. requested 是否含 kind / target / runner{channel,vendor,model} / timeout_s / prompt{path,sha256}；
   ended 是否含 outcome / exit_code / error_class / excerpt{path,sha256} / tier / blocked_code。
3. 事件（含 payload）里是否**任何地方都没有 duration/耗时**；耗时是否只能由
   `pair_duration(requested, ended)` 从两条 `at` 派生；时间倒序是否被拒。
4. 幂等键=dispatch_id：同一请求重复写是否无副作用；不同请求/半对是否拒绝且不补写；
   并发下锁内二次检查是否真的防住第二对。
5. 失败四档是否与 `flow_model` 一致：档 1–3 不停、只有档 4 有 blocked 码；码是否在 8 码闭集；
   timeout/crash/provider_overload/auth 的映射是否有明确依据。
6. 写账本是否只经 `Ledger.append`（supervisor 角色）；一对事件是否在同一把写锁内；
   截断摘录是否 ≤100 行、hash 与文件内容一致、UTF-8 截断不会切坏字符。
7. 测试是否会在行为被删掉时真的失败（不是只断言常量）。

### AC-15 / note

8. note 格式是否稳定（schema/字段/闭集）、缺字段/多字段/坏类型是否被拒；post 是否拒绝超过
   大小上限的 note（否则 poll 会跳过、note 静默丢失）。
9. 发布是否真的先写临时文件再 `os.replace`；读方是否可能看到半条；`.tmp-*` 是否被 poll 忽略。
10. poll 是否只 `scandir`+`stat`：未变化的文件是否不打开、超限文件是否不整读、水位是否持久化、
    第二次 poll 是否不重复上报旧条目。
11. `affects_current=false` 是否不进 wake、不排队；为真才唤醒。
12. 5 秒接手：`handoff(root, now)` 是否用注入的 `now` 与 note 的 `at` 派生延迟；
    ≤5s 与 >5s 边界、时间倒序、重复接手是否都有断言；worker 写 note 后是否没有等待接手。
13. 测试是否真的会在“去掉 affects_current 判断 / 去掉水位 / 整文件解析”时失败。

### 边界与架构

14. `git status --short` 是否只有允许的路径；有没有碰 `ledger/`、`drawings/`、`prd/`、
    `reqdiscuss/`、`arch/`、`OWNERS.json`。
15. 分层：`dispatch`(service) 是否只依赖 domain/io；`note`(io) 是否没有反向依赖 service/cli；
    `flow`(cli) 是否只做 argparse/退出码。有没有新增 `E_*` 图纸码或 drawing schema 字段。
16. 图纸 ceilings：`dispatch.py` 399 行、`note.py` 348 行（<400）；最长函数 58 行（<60）。
17. `ledger_store.append(at=...)` 的改动是否真的向后兼容（旧调用不传 at 时行为不变）。

### 已知的全量失败（请独立判断，不要因为作者声明就跳过）

`py -m unittest discover -s tests` 当前有 **4 个失败**，全部在
`tests.test_code_capability_trace`：本轮新增的 12 个 CLI 能力
（`cli:codist.flow#dispatch`、`#note`、`#post`、`#poll` 与 8 个新开关）不在冻结的
`docs/capability-baseline.json` 里。B3 的派工边界**不含 `docs/**`**，作者没有改基线，
只会在报告里给督导补丁。请判断：

- 这是本轮应修的 P0/P1，还是必须由督导在 `docs/capability-baseline.json`
  更新基线 + `tests/test_code_capability_trace.py` 的 frozen digest 才能关闭的边界项？
- 如果认为应在 B3 内解决，请给出不削弱门禁（不得改测试预期、不得把基线搬进 tests）的具体做法。

其余验收命令（请复跑）：

```
py -m unittest tests.test_dispatch_events tests.test_note_inbox tests.test_flow_model tests.test_flow_ladder tests.test_flow_dependency_gate
py -m codist.flow check --ladder
py -m codist.drawing check --stage full drawings/DRW-0011.md --root F:\codist
py -m unittest discover -s tests
```

## 输出格式

按 P0/P1/P2 分组，每条：级别、文件:行、问题、为什么是问题、最小修法。最后给
`P0=n P1=n P2=n` 汇总。只读评审，不要执行会写盘的命令（上面 e2e 命令除外；它们只写夹具根）。
