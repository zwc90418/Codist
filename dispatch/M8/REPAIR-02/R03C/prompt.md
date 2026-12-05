# REPAIR-02/R03C：采纳 R03B 评审的一半，另一半由督导改判

<!-- preflight: task=REPAIR-02/R03C order=dispatch/M8/REPAIR-02/R03C/order.json stage=build write=tests/fixtures/emitted-codes.json,tests/gate_remedies.py -->

你是 `F:\codist` 的施工 worker。R03B 把 4 条码迁出了第三类，评审 r1 判 fail（P0=0/P1=4）。督导逐条裁定如下——**按裁定执行，不再自行判断归类**。

## 0. 裁定（改判 + 采纳，逐条照做）

### A. 两条 `BLOCK_*` 改回 `EDIT_CANDIDATE`（督导改判，不采纳评审的“迁入 STATE_GATES”）

| 码 | 归属 | 理由 |
|---|---|---|
| `BLOCK_WORKER_CONTEXT` | `tests/fixtures/emitted-codes.json`（第三类） | 它是 **worker 派发前置拒绝码**：修法是改派发输入（重钉/重确认/改通道根）后重派，不产生领域状态迁移。**同类先例已存在**：`BLOCK_ROUTE_MISMATCH` 就在本夹具里，同样是 worker 拒绝码。迁入 `STATE_GATES` 会触发 `test_human_decision_remedies_are_executable_not_readonly_diagnostics` 的实跑要求，而该码没有单条可执行命令能覆盖全部分支（评审自己在 P1 里也承认“不是所有同码故障的修法”）。 |
| `BLOCK_WORKER_DENYLIST` | 同上 | 同上：受保护文件被改后由操作员恢复并重派，属输入修复；`BLOCK_ROUTE_MISMATCH` 先例适用。 |

**动作**：把 R03B 加进 `STATE_GATES` 的那 2 条 `_state(...)` 整段**删掉**；把这 2 个码加回 `tests/fixtures/emitted-codes.json`（升序、去重）。

### B. 两条 `CORRUPT_ENV` 保留，按评审把恢复路径补完整（采纳）

| 码 | 保持 | 要补什么 |
|---|---|---|
| `E_CONFIG_WRITE_CONFLICT` | `CORRUPT_ENV` | `remedy` 用 `{python} -m codist.config write --root {root} --scope {scope}`；`note` 必须写明**从 stdin 读入经核对的整层 JSON**、空输入不能重写；`verify` 用 `config validate --root {root}` |
| `E_LEDGER_VIEW` | `CORRUPT_ENV` | `remedy` 保留 `ledger recover` + `drawing registry rebuild`，并补一条按损坏对象修复的说明；`verify` 改/补成 `ledger view --tier {tier} --root {root}`（用 `{tier}` 占位，重放原层）+ `ledger verify --full --root {root}`，`note` 写明“原调用是 L2 时必须重放 L2，L1 成功不算恢复收据” |

`CORRUPT_ENV` 只校验形状与不相交（F7b 只实跑四个既有码），不要求新场景。

## 1. 改法

1. `tests/gate_remedies.py`：删掉 R03B 加的两条 `STATE_GATES` 条目；保留并修订两条 `CORRUPT_ENV` 条目（按 §0.B）。
2. `tests/fixtures/emitted-codes.json`：把 `BLOCK_WORKER_CONTEXT`、`BLOCK_WORKER_DENYLIST` 按升序加回（最终应为 `363 + 33 - 2 = 394` 条）。
3. **不许改** `tests/test_gate_liveness.py`；不许动既有条目；不许碰 `src/**`。

## 2. 证据（`| Out-File -Encoding utf8` 或 `*>`，不要 `Tee-Object`）

```
py -X utf8 -m unittest tests.test_gate_liveness -v
py -X utf8 -c "import json;from tests.gate_remedies import scan_emitted_codes, STATE_GATES, CORRUPT_ENV, load_edit_candidate; s=scan_emitted_codes(); u=set(STATE_GATES)|set(CORRUPT_ENV)|set(load_edit_candidate()); c=json.load(open('tests/fixtures/emitted-codes.json',encoding='utf-8'))['codes']; print(len(c), c==sorted(c), len(s), s==u, sorted(s-u), sorted(u-s))"
py -X utf8 dispatch/M8/tools/run_gates.py
```

期望：`test_gate_liveness` **6/6 OK**（含 `test_human_decision_remedies_...` 仍是 9 条）；夹具 394 条且有序；`454 True [] []`（数可能因删/加相抵仍是 454，以实测为准）；12 门禁全 0。

## 3. 自评审

```
codex exec --skip-git-repo-check -m gpt-6.2-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/M8/REPAIR-02/R03C/review-r1.md -
```

评审题：① 两条 BLOCK 是否按督导改判回到第三类、STATE_GATES 里是否已删干净；② 两条 CORRUPT_ENV 的 remedy/verify/note 是否补齐了 r1 指出的缺失（stdin 整层、{tier} 重放）；③ 夹具条数/升序/去重；④ 既有条目零改动；⑤ 6/6 与三分类等式。**评审可以不同意改判，但请在 review 里写明“改判是否已被记录为督导裁定”而不是再要求改分类**——改判理由见 §0.A。

## 4. 回执 `dispatch/M8/REPAIR-02/R03C/report.md`

```
## 结论
## 改动
（删了哪 2 条 STATE_GATES、补回哪 2 个夹具码、两条 CORRUPT_ENV 的最终 remedy/verify/note）
## 证据
（6/6 + 夹具条数 + 三分类等式 + 12 行门禁）
## 自评审
## 风险与欠账
（写一条：BLOCK_WORKER_CONTEXT/DENYLIST 的“人类裁决 vs 输入可编辑”分类分歧已由督导裁定为输入可编辑，理由与先例见 §0.A；若 M9 决定拆码，再议）
```
