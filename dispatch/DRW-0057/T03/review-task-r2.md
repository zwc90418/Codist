# 独立评审任务（第二轮）：DRW-0057 / T03 r2（REQ-197 / AC-223）

你是独立评审者。只读。**不要运行测试套件**（全量要 30 分钟，会把你挂死）；判定靠读代码 + 读测试。

## 0. 上一轮结论与这一轮的问题

上一轮（`dispatch/DRW-0057/T03/astra-r1.md`）判 fail，P0=1、P1=6。施工方按下面七条做了 r2 修改：

| 编号 | 原问题 | 位置 |
|---|---|---|
| P0-1 | 没跑过检查也能判 `cleared`：销账靠提交者写的 JSON，`source` 只验哈希 | `closure_debt.py:196` |
| P1-1 | 四份文件 ≠ 四份授权；`by="operator"` 前缀即放行 | `:178` |
| P1-2 | REQ-188 裁决用处置自报的 `artifact`，没绑到本笔债实际触发的门禁 | `:205` |
| P1-3 | REQ-185 豁免把"字段非空"当独立评审；测试整体替换 `verified_events()` | `:214` |
| P1-4 | 缺整本账时"判不了"被当成"未到期" | `:309` |
| P1-5 | c3 测试全程替换 `_frozen`，实现改成回退活表也测不出来 | `tests/test_m10_debt.py:55` |
| P1-6 | "逐条"不成立：只遍历实现自己返回的 `dispositions`；c4 夹具由生产常量派生 | `tests/test_m10_debt.py:178` |

**注意**：本轮交付的 `dispatch/DRW-0057/T03/report-r2.md` 被工具的 `-o` 覆盖成了最终摘要（只剩结论），**不能当证据**。你必须自己从代码与测试判断，不要引用它的自述。

## 1. 判定要求

对七条逐条给结论：**真关闭 / 未关闭 / 关闭但引入了新问题**。判据：

- 一个 finding 只有在"实现不做那件事就会变红"时才叫关闭；只加了字段校验、只加了注释、只改了文案，都不算。
- 每条反例要指出**它杀死的变异**（改了实现哪一行会红）。说不出来的，判未关闭。
- 特别检查有没有把判据改成"永不拒绝"或"只在自己造的夹具里成立"。

## 2. 额外必查（上一轮已经点出、这轮容易被糊弄）

1. `tests/test_m10_debt.py` 是否还在整体替换 `_frozen`、`verified_events`、Git 读取？它们必须走真实路径（`git --no-replace-objects show 9564fd399e6f770b59c4161051bd6eb611811ca0`）。
2. 应处置键与 `AC-40/43/46/47` 是否在测试里**独立硬编码**，而不是从生产常量派生。
3. 缺账本、缺 Git 对象、缺授权这三条 fail-closed 路径是否都有断言，且断言的是**非零退出**而非异常类型。
4. 只读性：`closure_debt` 是否仍不写账本/不写文件/不注册。
5. 有没有 `skip`/`expectedFailure`；有没有改既有测试的断言；实际改动文件是否仍只有 `closure_debt.py`、`tests/test_m10_debt.py`、`docs/M10A-debt-reconciliation.md`（`plan_inputs.py` 只许净 ≤ 0）。
6. 行数：`closure_debt.py` ≤ 400（实测 389）。

## 3. 已知的仓库级红项（不要算到 T03 头上）

- `tests.test_plan_segments`：`drawing_rituals.py` 的 `"current.jsonl"` 字面量（T01 遗留）。
- `tests.test_gate_decoupling`：`E_TEST_ISOLATION` 未登记（T02 遗留）。
- 其余与本任务无关的仓库红项另有清单，不在你的判定范围内。

## 4. 输出格式（逐节给，不许模糊）

```
VERDICT: pass | fail
COUNTS: P0=n P1=n P2=n P3=n

FINDINGS
- [P0|P1|P2|P3] 文件:行 — 问题 — 为什么 — 建议

SEVEN
- P0-1 …：关闭 / 未关闭（依据行号 + 哪条反例杀死哪个变异）
- P1-1 …
- P1-2 …
- P1-3 …
- P1-4 …
- P1-5 …
- P1-6 …

CHECKED
- 只读性 / 独立枚举 / fail-closed 三条 / 越界改动 / 行数

COUNTS-TABLE
- closure_debt.py / test_m10_debt.py / plan_inputs.py 行数（你亲手数）
```

判定口径：**P0/P1 > 0 一律 fail**。
