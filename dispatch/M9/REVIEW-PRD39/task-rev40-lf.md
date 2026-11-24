# 独立复审任务：PRD-0001 rev40（字节刷新轮 r6）

只读评审。**不改文件、不跑测试、不写 Git**。

## 背景（你不需要相信它，自己去核）

`prd/PRD-0001.md` 在 r4/r5 通过后，被做了一次**纯行尾规范**：CRLF → LF（99 处）
，另有一个换行处的行内容未动。因此本轮的**技术目的是给新字节重新绑定一份评审记录**，
但**不接受"只是换个行尾所以直接盖章"**——你要自己证明"内容没变"这件事。

## 只核四件

1. **内容等价性**：把当前文件与基线快照 `prd/PRD-0001.rev39.json` 的机器块逐项比对。
   期望差异**只应**是：新增 `REQ-172…REQ-181`（10 条）、新增 `AC-198…AC-207`（10 条 / 46 个 cN）、
   `revision` 39→40、机器块外的版本记录新增几行。若发现**别处**被改（包括既有的 171 条 REQ、197 条 AC、
   任何 `statement`/`criterion`/`cases` 措辞），报 P1 以上。
2. **五条 P0 的修复是否还在**（r1 的五条，逐条给出该条现在靠哪句话挡住）：
   - 无信封中断不得声明"不扣尝试预算"（与 `REQ-08` 的 attempts/退避 fold 一致）；
   - 一个 tick 最多一个动作（`AC-200` 不得与 `REQ-08`/`AC-13` 矛盾）；
   - 不得跳过 `reviewing`（`REQ-142` 的 `review.requested` 必要事件）；
   - 督导不得写制品正文（与 `REQ-38` 一致）；
   - 校验器不得硬拦无授权 PRD 代签（与 `REQ-72` 一致）。
3. **行尾与结构完整性**：文件里不应出现 CRLF，也不应有因换行规范被吞掉/粘连的行
   （例如某行以半句结尾、下一行以残词开头；`##` 标题前缺空行）。发现即报 P1。
4. **无新增冲突**：`AC-198…AC-207` 的 `cN` 与各自 `cases` id 一一对应；`REQ-172…181` 的
   `source_refs` 指得到 `reqdiscuss/codist/2026-11-24-m9-supervisor.md` 的真实锚点。

## 输出（严格按此 JSON，最后一行 `VERDICT:`）

```json
{
  "verdict": "pass | pass-with-notes | fail",
  "content_equivalence": {"only_expected_changes": true, "evidence": "<一句话，点名你比对了什么>"},
  "p0_fixes": [{"item": "P0-1", "still_fixed": true, "evidence": "<该条现在靠哪句话挡住>"}],
  "findings": [{"severity": "P0|P1|P2", "path": "...", "message": "...", "fix": "..."}],
  "notes": []
}
```

最后一行：`VERDICT: <pass|pass-with-notes|fail> P0=<n> P1=<n> P2=<n>`。只报你真看到的，不要凑数。
