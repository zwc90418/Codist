# A6 收口执行单（督导，M4）

> 前置：`drawings/DRW-0014.md` 已注册（`drawing.validated` 事件存在、`--stage list` 0）；
> `arch check` 0；`plan rev10` @2；账本 173（172 + 图纸注册 1）。
> 本单由督导执行；每步记命令、退出码、关键输出，收据进 `dispatch/M4/A6/`。

## 1 收口前检查

```text
py -3 -m codist.drawing check --stage list drawings/DRW-0014.md        # 0
py -3 -m codist.closure check --milestone M4 --json                    # 记录 gaps
py -3 -m codist.arch check arch/ARCH-0001.md                           # 0
py -3 -m codist.milestones check                                       # 0
py -3 -m codist.plan --check                                           # 0
```

`closure check` 的 `counts` 必须是 `reqs=12 / acs=17 / task_evidence>0`；`gaps` 逐条对到
`DRW-0014` 的任务/`expected`。若 gap 指向图纸本身（REQ/AC 未认领、expected 未绑 run、模块/层不在 ARCH），
**停止**：图纸要升版，不能靠改测试或删 AC 绕过。若 gap 指向测试缺失/失败，回 A5 补。

## 2 收口

```text
py -3 -m codist.closure confirm --milestone M4
```

- 期望：写 `docs/closure/M4.json`，追加 `milestone.closed`（预计 seq 174），退出 0。
- 若 `E_IMPACT_HOLD`：当前对 (PRD rev19, ARCH rev4) 是 `bootstrap: true`（不参与阻塞），
  出现它说明记录/schema 被动过 → 查 `impact status`，不要手改记录绕过。
- 若 `gaps`：按 §1 处理，不 confirm。

## 3 收口后验证

```text
py -3 -m codist.closure check --milestone M4 --json     # closed:true / gaps:[] / event_digest_matches:true
py -3 -m codist.ledger verify --full                    # 0
py -3 -m unittest discover -s tests -t .                # 全量 OK（0 skip）
```

- `docs/closure/M4.json` 的 `milestone` 是 M4、`status: closed`、`ledger_seq` = 本次 `milestone.closed` seq。
- `milestone.closed` 的 `evidence_digest` / `event_digest` 与 `closure check` 输出一致。
- 记录 `event_digest_matches:true` 是“最新一轮收口”的判据；M1–M3 的 false 是 append-only 预期，不重收口。

## 4 codex 复核

- 只读，任务书 `dispatch/M4/A6/codex-task.md`：判 ①M4 的 12 REQ/17 AC 是否全部有真实证据；
  ②收口记录是否与账本一致；③有没有用 deferred/删 AC 降标准；④全量/门禁是否真跑。
- 到 `P0=0 / P1=0`；收据 `dispatch/M4/A6/codex.md`。

## 5 文档与提交

- 同步 `docs/TODO.md`（M4 状态：收口 seq、账本数、测试数、A3 未做、评审占位/债务）、
  `docs/HANDOFF_TWO_MACHINES.md`（M4 段改为已收口；下一轮 A3 与 M5）。
- `dispatch/M4/dispatch.md` 记：A4 注册 seq、`milestone.closed` seq、提交 hash。
- 提交：图纸、`docs/closure/M4.json`、账本、文档、A6 收据。提交后 `git status` 干净。

## 6 M4 退出判据（逐条勾）

- [ ] `closure check --milestone M4` → `closed:true` / `gaps:[]` / `event_digest_matches:true`
- [ ] M4 的 12 REQ、17 AC 全部有任务证据；AC-91 的 `tests/test_artifact_review.py` 存在且通过
- [ ] `arch check` / `milestones check` / `plan --check` / `prd_revision scan` / `claims --strict` / `sources` / `ledger verify --full` 全 0
- [ ] 13 张图 `--stage list` 全 0
- [ ] 全量测试 OK（0 skip）
- [ ] codex 收口复核 P0=0/P1=0
- [ ] 文档同步、提交、工作树干净
