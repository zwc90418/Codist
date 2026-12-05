# 独立复审任务：PRD-0001 rev40（r7，按 r6 的 P1 改完措辞后再核）

只读评审。**不改文件、不跑测试、不写 Git**。

## 本轮要核三件

1. **r6 的 P1-1 是否修好**：r6 指出「rev39→rev40 把 REQ-172…181 的 `statement` 与
   AC-198…207 的 `criterion`/`cases` 全部改写（case 30→46），版本记录却写「新增」」。
   现在第 3 行已改为「相对 rev39 修订…id 集合不变、未新增条目——「新增」是相对 rev38 而言」。
   请判断：**这句话是否与机器块的真实差异一致**（自己数：相对 `prd/PRD-0001.rev39.json`，
   REQ/AC 的 id 集合是否真的没变、case 是否真从 30 到 46）。
2. **改动范围是否只有那一行**：把当前文件与 r6 审过的字节做等价性判断——
   r6 记录的是 298881 字节 / sha256 `a3c07cd6492c68d280fea664421be51a30d46c57d56f0a524b72f5ffe9b9c6c4`（纯 LF）。
   除第 3 行（版本记录）外，其余字节应逐字相同；机器块应完全未动（`prd_hash` 仍是
   `54fae0aff72f32e36cdd1bfa88491ec106980b3c5c6408368ec4cfddf70284cd`）。
3. **r6 的 P1-2（确认字段差异要不要在记录里交代）**：`confirmation` 的 `at`/`digest`/`authorization`
   与 rev39 不同，`authorization` 从 `…#PRD39` 变成 `…#PRD42`。账本事实：
   - rev39 注册 seq=418，`authorization=operator@2026-11-25:supervisor-handover#PRD39`，`confirmed_at=2026-11-25T02:29:09+08:00`；
   - rev40 注册 seq=422，`authorization=operator@2026-11-25:supervisor-handover#PRD42`，`confirmed_at=2026-11-25T04:22:48+08:00`。
   两者是**同一条操作员交接授权**（`operator@2026-11-25:supervisor-handover`）下的不同决定号。请判断：
   这个交代**是否足以让评审记录说清"rev40 的签署是同一条授权、只是决定号变了"**；若不足，指出还缺什么。

## 输出（严格按此 JSON，最后一行 `VERDICT:`）

```json
{
  "verdict": "pass | pass-with-notes | fail",
  "p1_status": [{"item": "r6-P1-1", "status": "fixed|partially-fixed|not-fixed", "evidence": "<一句话>"}],
  "scope": {"only_line_3_changed": true, "prd_hash_unchanged": true, "evidence": "<一句话>"},
  "p1_2_answered": {"sufficient": true, "detail": "<一句话>"},
  "findings": [{"severity": "P0|P1|P2", "path": "...", "message": "...", "fix": "..."}],
  "notes": []
}
```

最后一行：`VERDICT: <pass|pass-with-notes|fail> P0=<n> P1=<n> P2=<n>`。只报你真看到的。
