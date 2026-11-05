# B3 派工：DRW-0011 施工主链（下）——dispatch / blocked / note

你在 `F:\codist`（Windows，Python 3.12，`$env:PYTHONPATH='F:\codist\src'`）。你是被派工的施工会话：
**不写 Git、不写账本（真账本）、不改 `drawings/**`、`prd/**`、`reqdiscuss/**`、`arch/**`、`OWNERS.json`**。
只改 `src/codist/**`、`tests/**`、`dispatch/M3/B3/**`、`dispatch/DRW-0011/**`（T05 收据）。

## 起点与已存在

- 图纸：`drawings/DRW-0011.md`（已注册，`@6`，scope REQ-06/07/09/10，AC-10/11/12/14/15）。
  机器块里 **T02 已由 B2a 完成**（`flow check --ladder` exit 0：4 档 / 8 个 blocked 码）。
- 现有：`src/codist/flow_model.py`、`src/codist/flow.py`、`tests/test_flow_model.py`、
  `tests/test_flow_ladder.py`、`tests/test_flow_dependency_gate.py`。先读它们，别重造。
- 本轮做 **T03（dispatch 事件）、T04（note/inbox）、T05（施工闭环收据）**：
  - `src/codist/dispatch.py` + `tests/test_dispatch_events.py`
  - `src/codist/note.py` + `tests/test_note_inbox.py`
  - `dispatch/DRW-0011/T05/receipt.md`（AC-14/AC-15 的人工证据）
  - 需要时小改 `flow.py`（不破坏既有 T01/T02 行为）。

## 判据（以图纸机器块 + PRD 为准，先读再写）

- **AC-14**：一次派工落 `dispatch.requested` 与 `dispatch.ended` 两条事件；耗时由两条事件的 `at`
  派生，**不落盘 duration**；同一次派工两条事件用同一 `dispatch_id` 关联；
  字段含 kind / target / runner / timeout / prompt sha256；失败要能落四档（与 T02 的档位一致）。
- **AC-15**：`note` 写一条 `affects_current:true` 后，督导在 5 秒内接手（用可注入时钟/文件 mtime
  模拟，不取墙钟、不 sleep 5 秒）；worker 不因此停轮；inbox 轮询按 **mtime/size** 廉价判断，
  不整文件解析大 JSON。
- **T05 收据**：`dispatch/DRW-0011/T05/receipt.md` 按图纸 `expected` 的 manual 断言写：
  夹具账本里能看到成对事件、时间差由 `at` 计算；note 的 5 秒接手用假时钟证明；
  附命令与 exit code；另写 `dispatch/DRW-0011/T05/codex-review.md` 指向本轮 codex 输出。

## 实现要求

- `dispatch.py`：纯 IO/编排，写账本只经 `codist.ledger` 的既有写入面；`--root` 显式，测试只用
  临时根（复制 `ledger/` 夹具或新建）；幂等键=dispatch_id，重复写同一对事件要么拒绝要么无副作用。
- `note.py`：note 文件格式稳定（JSONL 或 JSON，自定并写 docstring）；inbox 扫描只 stat，
  `affects_current` 为真才唤醒；提供 `poll(root)` 与 `handoff(root, now)` 之类的可测接口。
- 所有新代码离线、确定性、无墙钟（时钟/时间由参数注入）。
- 不加 `E_*` 图纸码、不改 `drawing_codes`；不新增 `drawing@` schema 字段。
- 测试要有正例 + 反例（缺字段、时间倒序、重复 dispatch_id、note 不影响当前、超大文件不整读等）。

## 验收命令（全部记录 exit code）

```
$env:PYTHONPATH='F:\codist\src'
py -m unittest tests.test_dispatch_events tests.test_note_inbox tests.test_flow_model tests.test_flow_ladder tests.test_flow_dependency_gate
py -m codist.flow check --ladder
py -m codist.drawing check --stage full drawings/DRW-0011.md --root F:\codist
py -m unittest discover -s tests
```

## codex 复审

写 `dispatch/M3/B3/codex-task.md`（只读评审：事件成对/耗时派生/字段/幂等/note 5 秒与廉价轮询/
测试是否真会失败），然后：

```
Get-Content dispatch/M3/B3/codex-task.md -Raw -Encoding UTF8 | codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/M3/B3/codex.md -
```

按 findings 改到 **P0=0 / P1=0**（P2 逐条说明），再跑一遍验收。不要用“评审者看错了”关闭 P0/P1，
除非给可复核证据并让下一轮 codex 确认。

## 交付

- `dispatch/M3/B3/report.md`：逐条 AC 的证据、命令与 exit code、全量测试数、最终 P0/P1/P2。
- `dispatch/M3/B3/DONE.md`：一行 `P0=0 P1=0 P2=n` + 报告/codex 路径。
- 不注册、不写账本、不提交 Git；督导复核后提交。
