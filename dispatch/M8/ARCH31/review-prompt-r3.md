# 任务：独立评审 ARCH-0001 **rev31**（第 3 轮；只读，不跑测试套件）

你是独立评审者。**前两轮你都判了 fail**（r1：3 P1；r2：1 P1 + 2 P2 + 2 P3）。这一稿是按 r2 的判定改的。
请只核"r2 那五条是否真的改对了、有没有新问题"，不要重复已经确认成立的部分。

## 硬约束

- **只读**：不许改文件，不许跑全量套件。允许 `PYTHONPATH=src python -m codist.arch check arch/ARCH-0001.md`、只读 `git`。
- 每条判定指到字段路径或行号；说不清触发条件的"假设性风险"不要写。

## r2 的五条与本稿处置

| # | r2 判定 | 本稿处置 | 你要核什么 |
|---|---|---|---|
| **P1** | `R14-DUE-BLIND-SPOT`：`retire_at` 不判是否降到 400，收口门只对**带 due 的行**生效（`closure.py:878`），所以"由收口门判"不成立 | **保留一条 due**：`arch/ratchet.json` 的 `src/codist/ownership.py` 行 = `{lines: 1206, owner: supervisor, due: "M9@2027-03-31"}`；**其余全部 approval 删除**，其余 45 行不留 due。正文改成准确说法 | ① 该行是否真的同时有 `lines`/`owner`/`due` 且 `_valid_row` 通过；② `closure.py:878` + `debt_due.anchors_milestone/is_overdue` 在 **M9 收口**时会不会真的拦；③ 是否还有别的 `approval` 残留；④ 正文"46 个已登记路径无余量、未登记路径仍 400 硬限"是否与 `check`（`arch_ratchet.check`）一致 |
| **P2** | `SERVICE-IO-TEACHING-CARDS`：新 gap 只写了 `review_report`，漏了 `teaching_cards` | 同一个 gap `G-LAYER-IO-REVIEW-REPORT` 的 `from` 补上 `teaching_cards.py:141/160`，`to` 补"与目录枚举" | 该 gap 的两处调用是否都能在源码里指到 |
| **P2** | `RATCHET-SCOPE`：正文"每个文件都真正顶格""任何增长都要新版本"过宽 | 改成"46 个**已登记**路径当前无余量；**未登记**路径仍适用 400 行硬限（`teaching_cards.py` 168 行涨到 169 不触发棘轮，过 400 才 `E_ARCH_RATCHET_NEW`）" | 这段是否与 `arch_ratchet.check` 的 `LINE_LIMIT` 判据一致；`confirmation.reason` 里是否也收窄了 |
| **P3** | `GRANT-ACCOUNTING`：表下"另有 64"错（把字符串长度当条数），且没列文件 | 改成"**4 处**：`review.py`/`review_channel.py` 抬高裸 lines 折入审批；`arch_schema.py`/`milestones.py` lines 未动只删冗余审批" | 这句话的四处是否与基线差分的**等额**四项完全一致 |
| **P3** | `DRAWING-EDGE-OMITTED`：只删了错误的 EP-06，没补 EP-02 的事实 | 正文已加："rev2 已把 `code_bundle#CodeBundle` 从 T02 的 domain 交付物改挂到 `EP-02.consumes`（F04 上线前是假边）" | 这句话是否与 `drawings/DRW-0024.rev2.json` 的实际内容一致 |

## 另外必须核的两件（因为你上一轮点到过，本稿动了基线字节）

1. **授权**：基线快照 sha 变了（`arch/ratchet-baselines/ARCH-0001.rev31.json`），所以重新追加了
   `grant.recorded`（`ledger/current.jsonl` 里 **seq 408**）。请用 `arch_ratchet._reason(marker, parent_sha, changes)`
   的同一口径复算一遍：seq 408 的 `payload.reason` 是否逐字等于重算结果；`object.rev` 是否为 31、
   `payload.object.revision` 是否为 31、`expires_at` 是否未过期。
2. **父锚**：`.gitattributes` 已给 `arch/ARCH-0001*.md` 加 `-text`，rev21/rev29/rev30 快照按 CRLF 原始字节入库。
   请用 `git cat-file blob HEAD:arch/ARCH-0001.rev30.md` 算 sha256，确认等于 `arch.registered` #394 记的
   `snapshot.sha256`（`9c425a7d…`）。

## 输出（JSON，除它以外不要写别的）

```json
{
  "conclusion": "pass 或 fail",
  "brief": "120 字以内：这稿改了什么、你判它成立的理由",
  "coverage_req_refs": ["REQ-94", "REQ-12", "..."],
  "findings": [
    {"code": "短码", "path": "字段路径或行号", "severity": "P0|P1|P2|P3",
     "message": "问题是什么、为什么这样不成立", "fix": "可执行修法"}
  ]
}
```

口径：任何 P0/P1 → `fail`；只有 P2/P3 可 `pass` 但必须列全。没问题就给 `pass` 与空 `findings`。
`coverage_req_refs` 必须覆盖 `REQ-94` 与 16 条 M8 需求。
