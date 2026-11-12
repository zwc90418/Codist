STATUS: done

- `claims check --strict`：**171 → 0**，exit **0**；非 strict `check` 仍 **0**；
  `claims init --project reqdiscuss/codist` 仍报「新增 0 条，保留 1303 条」。
- 只改 `reqdiscuss/codist/claims.json`：51 条（48 条补 `text`/`kind`/摘要，3 条 heading
  补 `body_digest`，其中 2 条 `out_of_scope` 删掉误指的 `target=REQ-122`）。
  verdict 计数不变：prd 836 / out_of_scope 467 / to_prd 0 / undecided 0。
- **proposal：0 条**。17 条 `E_REQ_NO_CLAIM` 全部在 `source_refs` 锚点里找到承载 clause；
  对照原文见 `req-claims.md`。唯一边界案例 REQ-106 已在 `proposal.md` 记建议。
- 测试：11 个 claims 测试 153 条 OK；全量 `unittest discover` **2497 条 OK / 0 失败**
  （督导基线的 1 条既有失败已由 `e55671b` 修掉，本轮未碰那条测试）。
- 与督导前提不符：4 份文档自引入提交起逐字未变（四条 `git diff` 全空）；48 条不是正文
  被重写，是 M3 部分回填缺 `text`/`kind`/全量摘要。仍逐条重读，见 `reread.md`。
- 本轮（r3 轮）复核：`py -m codist.claims check --strict` 仍 **exit 0**（无输出）；
  `refresh.py --check` 报「当前文件待修 0 条」、exit 0；`claims.json` 复算 1303 条、
  prd 836 / out_of_scope 467、`stats.clauses=1203`。本轮只改本任务目录的报告文档，
  未动数据、`refresh.py`、PRD、ledger、`claims_check.py`、切分器与测试。
- 自评审（codex 只读，评审者均未跑测试套件），三轮全部有产物：
  - **r1**（`codex-r1.md`）：P0 0 / P1 2 / P2 2 / P3 0。P1 是旧回填 `digest` 守卫挡不住
    续行正文变化、REQ-106 的 heading 认领证据不足；P2 是 baseline 读取失败退回当前文件、
    两条背景条款仍判 `prd`。P1-1、P2-1 已修；P1-2 作为边界登记并被 r2 接受；P2-2 按
    “锚点是 REQ 来源不许降级”的合同保留。
  - **r2**（`codex-r2.md`）：P0 0 / P1 1 / P2 2 / P3 0。P1 是 report 提前宣告复审完成；
    P2 是 `--check` 用 `baseline → proposed` 算退出码可能漏报、收据局部数字与数据不符。
    三项均已修，r2 对 r1 全部四项也逐条核过（见其「r1 修复核对」）。
  - **r3**（`codex-r3.md`）：P0 0 / P1 0 / P2 0 / P3 0，**结论「可接受」**。逐项确认
    r2 的 P1/P2 已修，且未因这些修复引入新的混用（`pending` 与 `changes` 分工、
    `--emit --check` 同时给出的返回路径）。无 P0/P1/P2，故不需要 r4。
  - **合计三轮发现**：P0 0 / P1 3 / P2 4 / P3 0，全部已修或按合同登记。
- 更正：上一版报告的评审计数没有产物支撑，已按本轮实测改写。旧报告写「r1/r2 已完成、
  最终全 0」；当时 `codex-r2.md` 还没落盘，r1 实际记的是 2 个 P1 + 2 个 P2（r2 的 P1）。
- 未做：PRD / ledger / `uses`/`documents` 结构 / `claims_check.py` / 切分器均未改；
  未 `git commit`。
