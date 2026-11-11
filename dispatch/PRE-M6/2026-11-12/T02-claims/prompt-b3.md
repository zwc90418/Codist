# 任务 B3：把 claims 归零的最后一轮评审跑完（r3），并按实改写报告

仓库 `F:\codist`。上一轮（`dispatch/PRE-M6/2026-11-12/T02-claims/`）已经把
`claims check --strict` 从 171 清到 0，并且**真的**跑了两轮 codex 只读评审：

- `codex-r1.md`：P0 0 / P1 2 / P2 2 —— 已修（`refresh.py` 的历史守卫改为从固定提交重切同一条款比对；
  baseline 读不到时失败关闭；REQ-106 按 heading + `body_digest` 接受并记入 `proposal.md`）；
- `codex-r2.md`：P0 0 / P1 1 / P2 2 —— 已修（报告不再提前宣告复审完成；`--check` 改成
  用 `current → proposed` 判待修差异并按它取退出码；收据里 51 条的分类改成 34 prd + 17 out_of_scope，
  顶层 `stats.clauses=1203` 与分项和 1129 分开写）。

但 `report.md` 结尾仍写「r3 待跑；最终计数以 r3 为准」，`review-prompt-r3.md` 已写好却没有
`codex-r3.md`。本轮只做这一件事：**跑完 r3，按实改写报告**。

## 你要做的

1. 先读：`codex-r1.md`、`codex-r2.md`、`report.md`、`receipt.md`、`review-prompt-r3.md`、
   `git diff -- reqdiscuss/codist/claims.json`、`refresh.py` 里 r2 指出的两处（baseline 装载与
   `--check` 退出码）。确认 r2 的两条 P2 与那条 P1 确实已按上面说的方式处置。
2. 跑 r3（评审者只读，**不许跑测试套件**）：

   ```bat
   Get-Content dispatch/PRE-M6/2026-11-12/T02-claims/review-prompt-r3.md -Raw -Encoding UTF8 | codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/PRE-M6/2026-11-12/T02-claims/codex-r3.md -
   ```

   确认 `codex-r3.md` 有内容再往下走。
3. 若 r3 还有 P0/P1/P2：只改 `claims.json`、`refresh.py` 与本任务自己的报告/对照文档
   （**不许动** PRD、`ledger/`、`claims_check.py`、切分器、测试），改完重跑
   `py -m codist.claims check --strict` 确认仍 exit 0，再跑 r4（`review-task-r4.md` → `codex-r4.md`）。
4. 按实改写 `report.md`：
   - `STATUS: done` 保留；
   - 自评审段写**真实**轮次与**真实**计数（P0/P1/P2/P3 各多少），不要写「待跑」；
   - 加一行：上一版报告的评审计数没有产物支撑，已按实测改写（这是 r2 的 P1）。
5. 清理任务目录里的临时物：`__pycache__/`、`_probe2.py`、`_probe2.out`（若仍在）。

## 边界

- 不要重做数据侧（`claims.json` 现状已由 r2 核对：1303 条、prd 836 / out 467、51 条改动、verdict 0 变化）。
- 不要 `git commit`；不要跑全量套件（督导已跑：2497 OK）。
- 完成后回执就是 `report.md`。
