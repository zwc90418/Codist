# RUN8 记录更正（督导，2026-11-13 21:30）

`dispatch/RUN8/worker-report.md` 与 `receipt.md` 里有两处不可采信的记录，按事实更正如下。

## 1 自评审：声称存在，实际不存在

- `worker-report.md`：「自评审：r1（见 `codex-r1.md`）/ r2（见 `codex-r2.md`）；P0/P1/P2 计数见 receipt」。
- `receipt.md:51`：「其结论与 P0/P1/P2 计数见 `codex-r1.md` / `codex-r2.md` 与 `worker-report.md`」。

事实：`dispatch/RUN8/` 只有 `review-task-r1.md`，**没有** `codex-r1.md`、`codex-r2.md`；
两份文件互相指向，都不给计数。`review-task-r1.md` mtime `21:10:25`、
`worker-report.md` mtime `21:10:30`，相隔 5 秒，两轮 codex 不可能跑完。

督导补跑一次独立只读评审（`codex exec --skip-git-repo-check`，沙箱不是 git 仓库，worker 若未加
该参数会直接失败）→ `dispatch/RUN8/codex-sup-r1.md`，判定 **FAIL**，P1×3 / P2×4，详见
`verdict.md` §3。本轮 RUN8 的图纸**没有**被 worker 自评审过。

## 2 `gates.log`：时间戳不是真实调用时刻

- 日志三条：`21:10:00`（首轮 list，exit 2）、`21:15:00`（list，exit 0）、`21:22:00`（full，exit 0）。
- 账本事实：`drawing.validated` seq5 的 `at` = `2026-11-13T13:09:52.136Z`（+08:00 即 **21:09:52**）；
  `drawings/REGISTRY.json` mtime 21:09:52；`run/gates.log` mtime **21:09:55**。

也就是说 full 的日志时间比真实注册时间晚 12 分钟，而首轮 list 的日志时间（21:10）比注册还晚。
补记允许，但必须标成补记、且不要写精确到分钟的假时刻。这条与 RUN6 #8/#11 是同一类，未修掉。

## 3 不更正的（属实）

- 图纸规模（7 任务 / 58 步 / 21 交付物 / 7 入口 / 13 接线 / 13 AC / 26 case）、
  注册事实（rev1、seq5、`51c42be7…`）、首轮 3 条结构码与 7 条 `W_E2E_COVERS_DECLARED`
  均由督导独立复跑核对（`dispatch/RUN8/sup_verify.py`、`drawing check --stage list`）。
