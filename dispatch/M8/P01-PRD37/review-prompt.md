# PRD rev37 独立只读评审（轮次 r1）

你是 codist 施工链的**独立只读评审者**。你**只读**、**不许跑测试套件**（`unittest discover` 会挂死）、不改任何文件。

## 受审对象

`prd/PRD-0001.md`（`codist/prd@2` 机器块），**revision 37**，字节数 259418，sha256 `555cd0a7038e7bba4cd80a1d39556bde0d1a2a0bbe7c3c955169f63651d2f2db`。

上游材料（都在仓内，直接读）：

| 材料 | 用途 |
|---|---|
| `reqdiscuss/codist/2026-11-23-m8-worker-review-channels.md` | 本轮需求源（11 个锚点 `#01`…`#11`，rev2） |
| `dispatch/M8/HANDOVER.md` | 交接书（A1–A5 裁决、施工顺序） |
| `dispatch/M8/PRECHECK.md` | 督导的 M8 前检查（含 L3/L4 归 M9 的裁决） |
| `docs/prd-contract-baseline.json` | 契约债基线（rev37 重冻：57→53 条） |
| `reqdiscuss/codist/coverage.json` / `claims.json` | 本章节与条款判定（11 + 96） |

## 本轮改了什么（评审要验的就是这些）

1. **新增 12 条 REQ**：`REQ-158`…`REQ-169`，各回指一个锚点（`#02` `#04` `#06` `#07` `#08` `#09` `#10`），并各新增一条 AC（`AC-184`…`AC-195`）。
2. **原地修订 6 条老 REQ**（四组）：`REQ-06`、`REQ-12`、`REQ-14`、`REQ-17`、`REQ-142`、`REQ-143`。
3. **改写 6 条 AC**：`AC-18` `AC-19` `AC-20` `AC-21` `AC-24` `AC-25`；另改 `AC-167` 的 `c7`（旧「先提交后补报告」与新提交门冲突）。
4. 其余 151 条 REQ 与 177 条 AC **必须逐字节不变**。
5. `confirmation` 重签（rev37），契约债基线重冻（删掉已修好的 `AC-18/19/21/25` 四条）。

## 必答的四组判据（缺一组即 P1）

**A. 需求覆盖是否忠实**
- 逐条比对 `REQ-158…169` 与它回指的锚点，是否**漏掉**锚点里的实质条款、是否**并把不该并的**判据并进一条 REQ 导致不可判。
- 特别核 `#08` 四层投影的拆分：`REQ-164` 只承载 L1/L2、`REQ-169` 承载 L3/L4 并归 M9（操作员 2026-11-23 裁决）。这个拆法有没有留下"四层"这个整体语义的空洞（例如 `ledger view --tier` 的 tier 3/4 没有 REQ 认领、或 M8 的派发上下文里混进了 L3/L4）。

**B. 老 REQ 保护**
- 除上述 6 条外，是否有任何 REQ/AC 被改动（用 `git diff` 或解析比对；改动即 P1）。
- 6 条的修订是否守住主干：`REQ-06` 的「施工串联不并行 / 依赖门槛是 `accepted`」、`REQ-143` 的「worker 不得 `waive`、不得改报告/图纸/账本」。
- 6 条的 `source_refs` 是否**只增不改**。

**C. 契约自洽与可判**
- 12 条新 REQ 的 statement 是否 ≤300 字、且不是把散文抄成不可判的话。
- 新 AC 的 `verify` 是否都有确定目标（`command`/`cases`，指向 M8 要建的测试模块即可；指向不存在的测试只会是 `warn E_AC_UNREACHABLE`，不算缺陷）。
- `AC-18/19/20/21/24/25` 的改写是否与 `REQ-12/14/17` 的新语义一一对应；`AC-167 c7` 改写后是否彻底消除旧双轨特例（"代码先提交、报告事后补"）。
- `REQ-14`/`REQ-17` 里是否还残留 `review.jsonl` 作为真值的表述。
- `REQ-169` 的 M9 归属是否与 `#01`（M9 不再持有评审 REQ）冲突。

**D. 反过度工程**
- 12 条新 REQ 有没有为**不存在的变化源**预造抽象：为 L3/L4 建第二套真值、为通道建插件注册中心、为进度监听建后台守护进程/消息总线、为配置建多层继承。有则按 P1。

## 输出格式（**只输出一个 JSON 对象**，不要散文、不要代码围栏）

```json
{
  "conclusion": "pass | pass-with-notes | fail",
  "brief": "≤300 字，说清这次评审覆盖了什么、结论为何",
  "findings": [
    {
      "severity": "P0 | P1 | P2 | P3",
      "code": "短语码，如 REQ_GAP / AC_CONFLICT / OLD_REQ_TOUCHED / OVERENGINEER / PROSE_UNJUDGEABLE",
      "path": "定位，如 REQ-160 或 /requirements/159",
      "message": "问题是什么、为什么是问题",
      "fix": "可执行修法（一句话）"
    }
  ]
}
```

判定口径：

- 任一 `P0`/`P1` → `conclusion = "fail"`；
- 只有 `P2`/`P3` → `"pass-with-notes"`；
- 全 0 → `"pass"`。
- **拿不出仓内反例的低概率加固建议，一律不许提**（会被判过度工程）；每条 finding 必须能指到具体 REQ/AC 或具体锚点条款。
- 不确定的不要凑数：宁可 findings 为空并在 `brief` 里写明"已核 A/B/C/D 四组，未发现问题"。
