# 裁定十五：ARCH rev30 已注册，额度按新基线执行（2026-11-24T03:30+08:00）

**rev30 已注册**（`arch.registered` seq 394，`arch_hash=c9ed2391…`），它是四轮独立评审 pass 后才落账的。
你现在可以按新额度写代码，不用再搬来搬去凑行数。

## 1. 新额度（`arch/ratchet.json` 里有 approval，带 `due=M8@2026-12-31`）

| 文件 | 当前 | 上限 | 可用 |
|---|---|---|---|
| `src/codist/review.py` | 2052 | **2102** | +50 |
| `src/codist/review_model.py` | 616 | **647** | +31 |
| `src/codist/review_schema.py` | 976 | **1016** | +40 |
| `src/codist/review_channel.py` | 1371 | **1415** | +44 |
| `src/codist/review_lenses.py` | 386 | 400 | +14 |
| `src/codist/agents_config.py` | 400 | 400 | **0（硬限，不许再长）** |

**不许**改 `arch/ratchet.json`、不许删注释/空行凑数。`arch check` 必须 exit 0 且不新增 `E_ARCH_RATCHET*`。

## 2. 本轮必须清零的 5 项 P1（R3 判定）

1. **省略 `--prior-review` 不得绕过未结项**：同一 `dispatch_id` 已有 ≥1 轮候选时，`--prior-review` 必填；
   省略 → `E_FIELD_MISSING`（message 指向上一轮候选路径）。
2. **候选搬去 `reviews/` 不得绕过作答**：`input.prior` 同时绑 `{report_sha256, answer_sha256}`；
   前报的作答文件也要按字节核对，缺 → 拒。
3. **`check --report` 自定义名不得跳过被产出的报告**：`check` 以**实参路径**为准校验，
   报告内声明路径与实参不一致 → `E_FIELD_OUT_OF_RANGE`（不静默跳过）。
4. **第三轮合法 diff 不得让第二轮永远 stale**：每轮用**当轮束快照**
   `dispatch/<drawing>/<task>/review-runs/<dispatch_id>/<round>/code-bundle.json` 复验，
   不与 live 束比较；快照缺失 → `E_REVIEW_RECORD_STALE`（不得回落到 live 束）。
5. **跨 dispatch 不得共用候选路径**：候选、束快照、作答都放在
   `review-runs/<dispatch_id>/<round>/` 下，不同 dispatch 的同号轮互不覆盖。

## 3. 顺带（不为它单独停工，但能顺手做就做）

- P2：`code 轴` 的 trace 缺失应判"覆盖不可核"而不是"跳过校验"。
- P2：arch finding 复用 id 不得换掉所引 rule。
- P2：`check` 比的应是"报告宣称的通道 vs 实际探测选中的组"，而不是两份宣称。

## 4. 签收条件（不变）

六条 case + 六个方法名 + 8 项 P1 成对反例 + 自评审 **pass / 0 findings** + `arch check` exit 0。
