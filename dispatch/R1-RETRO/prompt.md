# R1：补审字节绑定在「工作稿已升版」时改为按注册快照判定

你是本仓施工 worker。小改动，不 Git，不调 `ask_user_question`（无人值守；卡住写 `blocked.md`）。

## 事实（可复核）

- `py -m codist.review_debt check` 现在 exit 2，3 条 `E_REVIEW_DEBT_UNCONSUMED`：
  `/items/20 DRW-0018 rev3`、`/items/23 DRW-0020 rev1`、`/items/24 DRW-0021 rev1`。
- 原因：补审判定把 `@2` 记录绑定的 `artifact.sha256` 与**当前工作稿** `drawings/<id>.md` 的字节比。
  这三张图的工作稿已经升到 rev4 / rev2（被 A① 与 C② 合法升版），历史记录绑的是升版前的字节，
  所以永远对不上。
- 但 `reviews/REVIEW-DEBT.json` 的条目里已经记了该版本的**机器块哈希**（不是 md 字节哈希）：
  - `items[20].artifact = {kind:drawing, id:DRW-0018, rev:3, hash:48d897b7…}`
  - `items[23].artifact = {… DRW-0020, rev:1, hash:0d308b29…}`
  - `items[24].artifact = {… DRW-0021, rev:1, hash:a3a90d58…}`
  该 `hash` 等于账本 `drawing.validated` 事件里那一版的 `drawing_hash`，也等于注册快照
  `drawings/<id>.rev<n>.json` 里的机器块哈希。
- 结论：补审的**强绑定**只在工作稿仍停在该 revision 时可用（现有逻辑，保留）；
  一旦工作稿升到更高 revision，绑定应改为「注册快照 + 债务条目记录的块哈希」，并对字节一致性
  **如实降级**为 `superseded`（不再声称字节已核）。

## 要做的事（只改 `src/codist/review_debt.py` 与测试）

1. 补审判定里区分三种状态：
   - `verified`：工作稿仍是该 revision，`@2` 记录字节 == 工作稿字节（现有判据，保留）；
   - `superseded`：工作稿已是更高 revision，且同时满足：① `drawing.validated` 事件存在且
     `(id, rev)` 对得上、`payload.drawing_hash == 该条目 artifact.hash`；② 记录
     `input.artifact.rev == 条目 artifact.rev`；③ 记录 `coverage` 覆盖**注册快照**（`drawings/<id>.rev<n>.json`）
     的 scope（全部 traces 的 REQ/AC + task_ids）；④ 结论合法（pass / pass-with-notes / fail）；
     ⑤ 记录 `input.artifact.sha256` 与 `bytes_len` 必须存在且形状合法（**不再**要求等于当前工作稿字节）。
   - `unconsumed`：上面两条都不成立 → 仍报 `E_REVIEW_DEBT_UNCONSUMED`（fail-closed）。
2. `--json` 输出里每条债务给出 `binding: verified|superseded`（人读输出可一行摘要）。
3. 补测试（`tests/test_review_debt_retro.py`）：
   - 工作稿升版 + 注册事件/条目块哈希一致 + coverage 覆盖 → `superseded` 放行；
   - 条目块哈希与注册事件不符 → 仍拒；
   - 记录 `artifact.rev` 与条目不符 → 拒；
   - coverage 缺项 → 拒（即使 superseded）；
   - 工作稿未升版时仍走 `verified`（字节不符 → 拒）。
4. 复跑并落证据：
   - `py -m codist.review_debt check --root .` → **exit 0**（3 条转 superseded，其余 22 条不变）；
   - `py -m unittest tests.test_review_debt tests.test_review_debt_retro -v` → 0；
   - `py -m unittest discover -s tests -t .` → 0 failures（本轮开工前全量是 2991 OK；
     DRW-0018 rev4 已由督导注册，`docs/PROGRESS.md` 之类派生文件如需重生成，
     用 `py -m codist.plan --write`，并把 `docs/PROGRESS.md` 一起改——这是本轮允许的范围）。
5. 题面写 `dispatch/R1-RETRO/review-task-r1.md` → codex（`gpt-6-astra` / high / read-only / 不跑套件）
   `-o dispatch/R1-RETRO/codex-r1.md`；修到 0/0/0 再复审（新文件 `codex-r2.md`，不覆盖）。
6. `report.md`（`STATUS: done`）+ `receipt.md`：三种状态的判据、3 条前后的绑定、测试计数、没碰的目录。

## 硬规矩

- 只写 `src/codist/review_debt.py`、`tests/test_review_debt*.py`、`docs/PROGRESS.md`、
  `dispatch/R1-RETRO/**`；不碰 `prd/ arch/ drawings/ ledger/ reviews/`；不 Git。
- 不许为了变绿放宽判据：`unconsumed` 必须仍然 fail-closed；不许删旧测试。
- `gates.log` 只许工具追加；证据里的绝对路径改 `<repo>`。
