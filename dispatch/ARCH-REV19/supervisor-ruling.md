督导裁决（2026-11-17T00:00+08:00）：补审语义按下面改，**我上一版任务书的第 ④ 条与 pins 口径写错了**，以本条为准。

## 1. 补审记录要证明什么

补审记录证明的是「这一版**真的被评审过**」，不是「这一版通过了」。所以：

- **conclusion 三值都合法**：`pass` / `pass-with-notes` / `fail` 都算「已评审」。11 张历史图的 fail
  记录是真实结论（补审发现了 33 条 P1），不能因为它 fail 就不能消费该债务条目。债务条目管的是
  「有没有独立评审」，不是「评审结论好不好」。
- **pins 的判据改为「每个 pin 都指向一个真实注册过的上游版本，且 hash 与该版本注册事件一致」**，
  不再要求等于该制品自己注册时的 pin。理由：补审是**现在**做的，评审者看到的是现在的 PRD/ARCH
  （rev32/rev18 等，都是注册过的真实版本）；要求它回填历史 pin 等于强迫伪造阅读对象。
- **字节绑定按制品类型的真实注册口径**：
  - drawing：注册门 `_reviewed_drawing_bytes` 绑的是 `drawings/<id>.md` 文件字节；
    只要该工作稿的机器块 `drawing_hash` 与注册事件一致，`artifact.sha256` 就等于 md 字节 ——
    现在 12 条历史记录就是这么绑的，是对的，**不要**改成要求 `.rev<n>.json` 快照字节。
  - arch：`arch/<id>.rev<n>.md`；prd：`prd/<id>.rev<n>.json`（沿用你现在的实现）。
- **coverage 仍必须覆盖该版本注册事件的 scope**（drawing = 全部 traces 的 REQ/AC + task_ids；
  arch = 组件并集；prd = 全部 REQ/AC）。这条保留。

改完后 `py -m codist.review_debt check --root .` 必须是 **exit 0**，`outstanding` 里不再有那 12 条；
`REVIEW-DEBT` 的 25 条一条不删。

## 2. 把 `ARCH-REV19-P2-01` 也修掉（不另派）

它现在挡着全量套件转绿（closure 门会一直有 open P2）。既然只差这一处形状传播，直接修：
`retro_debt_problems` / `legacy_debt_problems` 必须把**所有**形状错误（含顶层 `/schema`、
`artifact` 缺失/非对象、非空 items 的 COVERAGE）传到 closure，不得过滤掉。
修完把该条 `reviews/P2-DEBT.json` 条目的 `status` 改成 `closed`（这是本轮明确授权你关的唯一一条），
summary 里写清修法与证据。

## 3. 收尾复跑与复审

- `py -m codist.review_debt check --root .` → 0（`run/02-debt-check.out` 重跑）
- `py -m unittest tests.test_review_debt tests.test_review_debt_retro -v` → 0
- `py -m unittest discover -s tests -t .` → 期望 **0 failures**（若还有红，逐条写清；不许改断言）
- `py -m codist.arch check arch/ARCH-0001.md`、`py -m codist.ledger verify --full` → 0
- 再用 **`codex-r4.md`**（新文件，不要覆盖）对「改后的补审判定 + 12 条的消费结果」做一次只读复核，
  0 P0/P1/P2 后更新 `report.md`（追加「裁决后的修订」一节，写清改了哪几条判据、为什么、
  12 条前后状态、以及 `ARCH-REV19-P2-01` 的关闭证据）。
- `HIST-P2-01` 仍未关由我核销；你不要动它。
