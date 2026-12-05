# R1 复审（r2）：针对 r1 的 3 条 P2

你是独立评审。**只读**、不跑测试套件、不改文件、不 Git。仓库根 `<repo>`。

r1 结论是 `VERDICT: fail` / `P0=0 P1=0 P2=3`（`dispatch/R1-RETRO/codex-r1.md`）。worker 已修：

1. **P2 `review_debt.py:886`（bytes_len=0 可消费）**：恢复 `bytes_len < 1` 拒绝零字节凭据；
   新增 `test_superseded_rejects_zero_bytes_len`。
2. **P2 `review_debt.py:438`（只查 revision、不查工作稿身份）**：`_binding_mode` 现在要求
   工作稿机器块的 `drawing_id` 与债务条目一致、`revision` 为正整数；身份不符/缺 revision
   都返回 `unconsumed`，`_binding_problem` 给出对应理由。新增
   `test_unconsumed_when_working_draft_identity_does_not_match`。
3. **P2 `tests/test_review_debt_retro.py:795`（负例与出口一致性不足）**：
   - `test_unconsumed_when_working_draft_is_missing`
   - `test_unconsumed_when_working_draft_revision_is_lower`
   - `test_superseded_rejects_zero_bytes_len`
   - `test_superseded_rejects_invalid_record_sha256`
   - `test_unconsumed_when_working_draft_identity_does_not_match`
   - `test_binding_views_agree_on_the_same_unconsumed_result`（check / `binding_of` /
     `binding_report` / `list --json` 四个出口同一结论）

请复核这 3 条是否真的修掉，并检查有没有新引入的回归。重点仍是：

- `superseded` 只降字节一致性，不放宽 fail-closed：块哈希不符、记录 rev 不符、coverage
  缺项、工作稿 revision 读不出/更低/身份不符，都必须仍拒。
- `verified` 路径保留：工作稿未升版时字节不符仍拒。
- `superseded` 不读当前工作稿字节来反推记录字节；只比条目块哈希与注册事件，并要求
  sha256/bytes_len 形状合法。
- `check` / `binding_of` / `binding_report` / `list --json` 必须同一判定。

## 已知数据阻塞（不是代码 finding）

`reviews/REVIEW-DEBT.json` items[23] DRW-0020 rev1 与 items[24] DRW-0021 rev1 的
`artifact.hash`（`0d308b29…` / `a3a90d58…`）与账本/注册快照的 `drawing_hash`
（`89312655…` / `b8846454…`）不符。worker 无权改 `reviews/`，已写
`dispatch/R1-RETRO/blocked.md`。按题面判据 ①，这两条必须继续 `unconsumed`；
真实仓库 check 仍是 exit 2 / 2 条。**不要为了变绿要求放宽判据或改 `reviews/`。**
在临时副本里只改这两行后，`check` 已实测 exit 0、3 条 superseded
（`dispatch/R1-RETRO/run/07-fixed-hashes-check.txt`、`08-fixed-list-binding.json`）。

## 证据

- `dispatch/R1-RETRO/run/04-unit-tests.out`：`RetroDebtTest` 40 条 OK（含新增 6 条）。
- `dispatch/R1-RETRO/run/02-check-after.json`：真实仓库 check（2 条）。
- `dispatch/R1-RETRO/run/05-hash-proof.txt`：三条的 item/ledger/snapshot 哈希对照。

## 输出格式

先给 `VERDICT: pass` 或 `VERDICT: fail`，再给 `P0=n P1=n P2=n P3=n`。每条 finding 写
`文件:行` + 一句话事实 + 建议。只读，不跑套件。
