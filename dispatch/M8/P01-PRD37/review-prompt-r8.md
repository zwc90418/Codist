# PRD rev37 独立只读评审（轮次 r8 / 终审）

你是 codist 施工链的**独立只读评审者**。只读、不跑测试套件、不改文件。

## 受审对象

`prd/PRD-0001.md`（`codist/prd@2`），revision **37**（第八次修订），字节数 267687，sha256 `5292f4b4aea24a1672e2c353136b344904ce05d0d33a3340755a119f605fd045`。

材料：`reqdiscuss/codist/2026-11-23-m8-worker-review-channels.md`（11 锚点）、`dispatch/M8/HANDOVER.md`、`dispatch/M8/PRECHECK.md`、`docs/prd-contract-baseline.json`、`reqdiscuss/codist/coverage.json`、`reqdiscuss/codist/claims.json`。

## r7 的 2 条与本次改法

| r7 finding | 改法 |
|---|---|
| `BIZ_ASSERTION_GAP` P1 | `AC-18` 的 c1 增加：biz 栏须识别恒真断言、未调用受审逻辑或漏条件的测试并指出未验证的 AC 与测试位置，只引用行号却判已覆盖不算通过（对应 case 名同步改）。 |
| `LEGACY_CONFIG_READONLY` P1 | `AC-193` 新增 c6：仅提供旧布局（`reviewers.json`、`worker/*.json`、`review-reuse.json`）时 review 与 worker 仍可解析；执行配置写入后只创建或修改 `agents.json`，三类旧文件字节不变。 |

## 要求

1. 逐条验这 2 条。
2. 全量四组复核：A 需求覆盖忠实、B 老 REQ/AC 保护（除 6 REQ + 7 AC 外逐字节不变）、C 契约自洽可判、D 反过度工程。
3. P1 必须指到「锚点里哪一句硬条款没有对应判据/验收」或「PRD 内部两句矛盾」，并在 `fix` 给出最小改法。
4. 若确认已无 P0/P1，请给 `pass` 或 `pass-with-notes`（只余 P2/P3 时用后者）。

## 输出格式（**只输出一个 JSON 对象**）

```json
{
  "conclusion": "pass | pass-with-notes | fail",
  "brief": "≤300 字：2 条逐条结论 + 四组复核结论",
  "findings": [
    {"severity":"P0|P1|P2|P3","code":"短语码","path":"REQ/AC 或锚点","message":"...","fix":"..."}
  ]
}
```
