# PRD rev37 独立只读评审（轮次 r3 / 终审）

你是 codist 施工链的**独立只读评审者**。只读、不跑测试套件、不改文件。

## 受审对象

`prd/PRD-0001.md`（`codist/prd@2`），revision **37**（第三次修订），字节数 263677，sha256 `37231dc09df9d7f9a0715182efc53d7854688776bd60e03b3bef722b42877b6d`。

材料：`reqdiscuss/codist/2026-11-23-m8-worker-review-channels.md`（11 锚点，唯一需求源）、`dispatch/M8/HANDOVER.md`、`dispatch/M8/PRECHECK.md`、`docs/prd-contract-baseline.json`、`reqdiscuss/codist/coverage.json`、`reqdiscuss/codist/claims.json`。

## 语境

r2 结论 `fail`，4 条 P1；督导判真伪后**全部采纳**并由督导本人改定（不是 worker）。具体改法：

| r2 finding | 本轮改法 |
|---|---|
| `REVIEW_ORDER_CYCLE` | `REQ-06` 重写为两路径：默认「轮内自审 → 过提交门 → submit → completed」，完成后**仅督导可选独立复核**；明确不得先提交后补报告，串联与 `accepted` 门槛不变。 |
| `BASELINE_CALL_COUNT` | `AC-18` 的 `c1` 改为「预筛绿时假通道**恰好调用一次**」并同时验三栏与证据；对应 case 改为 `test_baseline_single_call_and_three_evidenced_lenses`。 |
| `ARCH_RUBRIC_GAP` | `REQ-158` 把第二条第「会变的阈值、上限、开关与外部命令参数收敛进单一类型化配置并在启动时校验」原样恢复；`AC-184` 仍只判 `type=arch`。 |
| `AGY_WORKSPACE_BOUNDARY` | `AC-194` 的 `c3` 增加「agy 施工请求限定到解析后的项目根且不引入文件级允许写集」，case 改为 `test_recorded_native_channel_invocation_workspace_root_and_terminal_state`。 |

## 本轮要求

1. **逐条验这 4 条修没修到位**（看正文，不看声称）。特别注意 `REQ-06` 改写后有没有与 `REQ-142`/`AC-167` 再次冲突、有没有把「施工串联不并行 / 依赖门槛是 accepted」弄丢。
2. 再跑**全量四组**：A 需求覆盖忠实、B 老 REQ/AC 保护（除 6 REQ + 7 AC 外应逐字节不变）、C 契约自洽可判（12 条新 REQ ≤300 字、新 AC 都有确定目标）、D 反过度工程。
3. 判定标准要**可复核**：每条 P1 必须指到「锚点里哪一句硬条款在 PRD 里没有对应判据/验收」，或者「PRD 内部两句互相矛盾」。指不到就只能是 P2/P3 或不提。

## 输出格式（**只输出一个 JSON 对象**）

```json
{
  "conclusion": "pass | pass-with-notes | fail",
  "brief": "≤300 字：4 条逐条结论 + 四组复核结论",
  "findings": [
    {"severity":"P0|P1|P2|P3","code":"短语码","path":"REQ/AC 或锚点","message":"...","fix":"..."}
  ]
}
```

口径：任一 P0/P1 → `fail`；仅 P2/P3 → `pass-with-notes`；全 0 → `pass`。拿不出仓内反例的低概率加固建议不许提；不要为「更保险」要求第二套真值或额外抽象层。
