# DRW-0016/T12 只读评审 r4（复核 r3 的 2 P1 + 1 P2）

**只读**，不要运行测试套件，不要改文件。工作区 `F:\codist`。
r1/r2/r3 分别在 `codex-r1.md` / `codex-r2.md` / `codex-r3.md`。本轮只改 r3 的三条。

## r3 P1

1. **独立 artifact 缺关键字段仍可过** → `review_checks.ARTIFACT_REQUIRED =
   kind/id/rev/path/sha256/bytes_len/scope`：注册门先验证独立 artifact 必带这些字段，
   缺一即 `E_FIELD_MISSING`；`_claimed_path(artifact)` **只**认 `artifact.path`，
   不再回退报告里的 path/label；`_artifact_mismatch` 要求 identity 三项在报告与
   独立 artifact 都存在且相等（缺项也拒）；哈希/长度与报告声明、盘上字节三方一致。
   测试：`ReviewGates.test_c10`（省略 artifact、改字节、coverage 漏项）、
   `test_c12_required_pins_cannot_be_omitted`（必需 pin 集合来自已注册制品）。
2. **超期争议经重复登记直接核销** → `review_debt.add_rows`：合并或新插入的条目
   status 为 `closed/waived` 时，先查 `unadjudicated_dispute_ids`；有未裁决
   `finding.disputed` 的 id 保持原未清状态（新条目降为 `open`），账本读不了则
   `E_LEDGER_BUSY` 拒绝写。测试：`ReviewArgue.test_c3` 在 `argue_overdue` 后
   `add_rows(closed)`，断言状态仍非 closed。

## r3 P2

- 正式证据/收据未更新。**本轮尚未重跑**：会在 r4 完成后由
  `dispatch/DRW-0016/T12/run_gates.py` 重跑 16 条命令并追加 `run/gates.log`，收据
  数字（全量测试数、103 条未决拆分）随之更新。现在 `run/90-unittest-all.out` 仍是
  上一轮的旧数字，请以本轮结束后的文件为准；若你看到旧数字，请作为 P2 报出。

## 请重点核

- `ARTIFACT_REQUIRED` 的七个字段是否真的都在注册路径上被核（而不是只检查存在）。
- `_claimed_path` 是否还有任何回退到报告声明的路径。
- `add_rows` 的两条分支（合并、新插入）是否都挡 `closed/waived`；账本不可读是否还有
  旁路；`RegistrationRefused` 时先落债的路径会不会把未裁决条目写成 closed。
- 除 `close_p2` / `set_status` / `add_rows` 外，是否还有第三条把 argued/未裁决争议
  变成已清的写入口。

## 输出

```
P0: ...
P1: ...
P2: ...
结论: 可以收口 / 不可收口
```
