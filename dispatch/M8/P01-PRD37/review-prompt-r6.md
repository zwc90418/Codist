# PRD rev37 独立只读评审（轮次 r6 / 终审）

你是 codist 施工链的**独立只读评审者**。只读、不跑测试套件、不改文件。

## 受审对象

`prd/PRD-0001.md`（`codist/prd@2`），revision **37**（第六次修订），字节数 266664，sha256 `40a75dc058425241e71b00cbe6c083db79660a4a61d4172e9efb2aa4185440eb`。

材料：`reqdiscuss/codist/2026-11-23-m8-worker-review-channels.md`（11 锚点）、`dispatch/M8/HANDOVER.md`、`dispatch/M8/PRECHECK.md`、`docs/prd-contract-baseline.json`、`reqdiscuss/codist/coverage.json`、`reqdiscuss/codist/claims.json`。

## r5 的 4 条与本次改法

| r5 finding | 改法 |
|---|---|
| `PASS_GLOSSARY_CONFLICT` P1 | `glossary.pass` 重写：pass 2/3 是旧称，分别指 break/arch 透镜；baseline 三栏在同一次调用、同一份 @2 报告内完成，无逐遍开始/结束事件；`when`/`fields`/`empty_state` 同步改。 |
| `ARCH_P1_TRIGGERS_MISSING` P1 | `AC-184` 的 c4 追加两组 P1 触发：成熟库二十行内可解却自研、单机低并发无必要却引入分布式锁/消息队列/微服务，漏报或仅报 P2 不通过。 |
| `CODE_LENS_GUARDS_MISSING` P1 | `AC-18` 的 c1 追加：break 栏须核对并发/异常/资源边界（不适用须说明）；arch 栏仅凭低概率假设要求加抽象层即使引用合法 rule 也不接收。 |
| `REVIEWER_NO_TESTS_UNVERIFIED` P2 | `AC-18` 的 c1 追加：假评审会话内测试命令数必须为 0（worker 自测与本机预筛不计入）。 |

## 要求

1. 逐条验这 4 条。
2. 全量四组复核：A 需求覆盖忠实、B 老 REQ/AC 保护（除 6 REQ + 7 AC 外逐字节不变）、C 契约自洽可判、D 反过度工程。
3. P1 必须指到「锚点里哪一句硬条款没有对应判据/验收」或「PRD 内部两句矛盾」，并在 `fix` 给出最小改法。
4. 若确认已无 P0/P1，请给 `pass` 或 `pass-with-notes`（只余 P2/P3 时用后者）。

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
