# PRD rev37 独立只读评审（轮次 r9 / 终审）

你是 codist 施工链的**独立只读评审者**。只读、不跑测试套件、不改文件。

## 受审对象

`prd/PRD-0001.md`（`codist/prd@2`），revision **37**（第九次修订），字节数 268143，sha256 `9aba1ce8fbfa3f484fd72b171800ae94a3589ec18c9331d25fa2929d0cf55aed`。

材料：`reqdiscuss/codist/2026-11-23-m8-worker-review-channels.md`（11 锚点）、`dispatch/M8/HANDOVER.md`、`dispatch/M8/PRECHECK.md`、`docs/prd-contract-baseline.json`、`reqdiscuss/codist/coverage.json`、`reqdiscuss/codist/claims.json`。

## r8 的 1 条与本次改法

| r8 finding | 改法 |
|---|---|
| `SELF_REVIEW_SUCCESS_PATH` P1 | `AC-167` 新增 c10：假评审首轮报 P1，同一派发内修复后第二轮 `delta` 清零，用该报告 `submit` 进 `completed`，督导不另派评审即可按既有状态链验收到 `accepted`；断言评审通道共调用两次、无第三次。 |

## 要求

1. 验这 1 条。
2. 全量四组复核：A 需求覆盖忠实、B 老 REQ/AC 保护（除 6 REQ + 7 AC 外逐字节不变）、C 契约自洽可判、D 反过度工程。
3. P1 必须指到「锚点里哪一句硬条款没有对应判据/验收」或「PRD 内部两句矛盾」，并在 `fix` 给出最小改法。
4. 若确认已无 P0/P1，请给 `pass` 或 `pass-with-notes`（只余 P2/P3 时用后者）。

## 输出格式（**只输出一个 JSON 对象**）

```json
{
  "conclusion": "pass | pass-with-notes | fail",
  "brief": "≤300 字：1 条结论 + 四组复核结论",
  "findings": [
    {"severity":"P0|P1|P2|P3","code":"短语码","path":"REQ/AC 或锚点","message":"...","fix":"..."}
  ]
}
```
