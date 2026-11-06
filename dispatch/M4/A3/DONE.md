# A3 DONE

- `status: done`
- 仓库：`F:\codist`，分支 `main`，开工 `HEAD=ac80ab8`
- 结论：夹具隔离 + `#39` 判据 + 3 条 RUN-DEBT 豁免全部落地；全量 2104 OK；13 图全 0；
  两次 closure `ok=true/gaps=0/event_digest_matches=true`；账本仍 174 行
- 评审：codex `gpt-6-astra` / `high`，只读
  - `codex-round1.md`：P0=0 / P1=4 / P2=1，CHANGES
  - `codex-round2.md`（= `codex.md`）：P0=0 / P1=0 / P2=0，ACCEPT
- 交付物：
  - `src/codist/{closure,drawing_task,drawing_checks,drawing_codes,drawing}.py`、新增 `run_debt.py`
  - `drawings/RUN-DEBT.json`（3 条，due 2026-12-31）
  - `docs/DRAWING-CODES.md`（§8.20 三码）
  - `tests/test_closure_isolation.py`、`tests/test_machine_run_assert.py`、`tests/test_run_debt.py`
  - `docs/capability-baseline.json` + `tests/test_code_capability_trace.py` 冻结摘要
    （REQ-63 库存同步；派工允许清单遗漏，**请督导收口时确认**）
  - `dispatch/M4/A3/logs/`：两次 closure JSON、158 文件三份哈希、13 图 list、DRW-0014 full、
    全量日志、隔离 verdicts
  - `dispatch/M4/A3/report.md`
- 边界：**未写账本、未提交 Git、未改已注册产物**；`ledger/current.jsonl` 174 行且 sha256
  `BC18258A...` 与 HEAD 一致；`prd/**`、`drawings/DRW-*.md`、`drawings/REGISTRY.json`、
  `arch/**`、`docs/plan.milestones.json` 无 diff。
- 已知取舍：
  - `--json` 时 RUN-DEBT advisory 走 stderr（普通输出仍在 stdout，非 finding、不改退出码）；
  - 隔离严格识别 `sys.executable`（派工 §1 形式），图纸都写 `{python}`；
  - 实测 7 条 drawing mutator run 被隔离（派工写 5 条），全部 `isolated=True`；
  - `dispatch/M4/dispatch.md` 与 `dispatch/M4/session_status.py` 是督导本轮开始后写入的，
    不是本轮改动。
- 复跑：见 `report.md` §复跑；夹具哈希用 `logs/fixture-sha256-before.txt` 对照，
  两次 closure 后应逐文件相同且账本仍 174。
