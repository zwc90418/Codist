# R1 补审绑定复审（review_debt：verified / superseded / unconsumed）

你是独立评审。**只读**、不跑测试套件、不改文件、不 Git。仓库根 `<repo>`（证据里写 `<repo>`）。

## 本轮改了什么

只改了两个文件（另有 `dispatch/R1-RETRO/**` 证据）：

- `src/codist/review_debt.py`
- `tests/test_review_debt_retro.py`

目标（HIST-P2-02）：补审判定原先在 `@2` 记录与**当前工作稿** `drawings/<id>.md` 之间比
`input.artifact.sha256`。当工作稿被合法升版（rev3→rev4、rev1→rev2）后，历史记录绑的是升版前
字节，永远对不上。现在按工作稿 revision 区分三种结果：

1. `verified`：工作稿仍是条目 revision；保留原有字节强绑定（drawing 比工作稿字节，
   arch/prd 比注册快照字节），并继续核 pins、注册事件、coverage、结论。
2. `superseded`：drawing 工作稿已升到**更高** revision；降级为「注册快照 + 债务条目块哈希」：
   - ① `drawing.validated` 事件存在且 `(id,rev)` 对得上，`payload.drawing_hash` 等于条目
     `artifact.hash`；
   - ② 记录 `input.artifact.rev` 等于条目 rev；
   - ③ 记录 `coverage` 覆盖注册快照 `drawings/<id>.rev<n>.json` 的 scope（全部 traces 的
     REQ/AC + 注册事件 `task_ids`）；
   - ④ 结论在 `pass` / `pass-with-notes` / `fail` 闭集内；
   - ⑤ 记录仍带形状合法的 `input.artifact.sha256`（64 位小写十六进制）与
     `input.artifact.bytes_len`（正整数）。
   **不再**声称记录字节与当前工作稿一致；这是如实降级。
3. `unconsumed`：上面两条都不成立（工作稿 revision 读不出/更低、块哈希不符、coverage 缺项、
   pins 未注册等）→ 仍报 `E_REVIEW_DEBT_UNCONSUMED`，**fail-closed**，不放宽。

另：`list --json` 每条债务新增 `binding` 字段（`verified` / `superseded` / `unconsumed`；
没有 `@2` 记录的条目为 `null`，它们走占位或 prose 证据类别）。人读输出多一行绑定摘要。

## 必须重点审的点

- `superseded` 是否只是**降字节一致性**，而不是放宽 fail-closed？特别是：
  - 条目块哈希与注册事件不符时是否仍拒；
  - 记录 rev 与条目不符是否仍拒；
  - coverage 缺项是否仍拒；
  - 工作稿 revision 读不出/低于条目时是否仍拒。
- `verified` 路径是否原样保留：工作稿未升版时，字节不符仍必须拒。
- `superseded` 是否**没有**偷偷用当前工作稿字节、也没有用快照字节反推记录字节。
- `input.artifact.sha256` / `bytes_len` 的形状校验是否真的执行（不是只信 `validate_report`）。
- `binding_of` / `binding_report` / `list --json` 是否与 `check` 用同一套判定，不能出现
  「JSON 说 superseded、check 却报 unconsumed」或反之。
- 旧测试一条未删；新增测试是否覆盖题面五个负例。

## 已知的数据阻塞（不是本轮代码问题，别当代码 finding 修）

真实仓库 `reviews/REVIEW-DEBT.json` 里，items[23]（DRW-0020 rev1）与 items[24]
（DRW-0021 rev1）记录的 `artifact.hash` 是 `0d308b29…` / `a3a90d58…`，但账本
`drawing.validated` 与注册快照 `drawings/<id>.rev1.json` 的 `drawing_hash` 都是
`89312655…` / `b8846454…`。按题面判据 ①，这两条必须继续 `E_REVIEW_DEBT_UNCONSUMED`；
worker 无权改 `reviews/`，已写 `dispatch/R1-RETRO/blocked.md` 请督导改这两行。
items[20]（DRW-0018 rev3）三处一致，已转 `superseded`。

因此当前 `py -m codist.review_debt check --root .` 是 **exit 2 / 2 条**，不是题面期望的 0。
**请只审代码与测试，不要要求为了变绿放宽判据或改 `reviews/`。**

## 证据

- `dispatch/R1-RETRO/run/02-check-after.json`：当前 check（2 条）。
- `dispatch/R1-RETRO/run/04-unit-tests.out`：夹具测试 43 条 OK。
- `dispatch/R1-RETRO/run/05-hash-proof.txt`：三条的 item/ledger/snapshot 哈希对照。
- `dispatch/R1-RETRO/run/03-targeted-tests.out`：真实仓库测试 3 条失败（均因上述两行数据）。

## 输出格式

先给 `VERDICT: pass` 或 `VERDICT: fail`，再给 `P0=n P1=n P2=n P3=n`。每条 finding 写
`文件:行` + 一句话事实 + 建议；不要复述题面。只读，不跑套件。
