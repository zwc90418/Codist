# A3 施工报告：DRW-0004 rev5（REQ-74 + close/reopen + EP-01 真命令）

## 0 结论

**本轮完成，交督导应用/注册。** REQ-74 的三条实现缺口已落到代码与测试；`codist.drawing` 已有真实写入口 `close` / `reopen`；EP-01 的 `--help` 已换成会进入 `check_file` 业务路径的 `check --stage list`；DRW-0004 rev5 候选整份备好，`check --stage list` 实测 `pass` / exit 0，`audit` 0 findings；全量离线测试 **1354 / OK**。

codex 只读评审共三轮：**最终 P0=0 / P1=0 / P2=1**。唯一 P2 是已知的固定 fixture 持久性（T05 的 C-12/C-13 重复跑满 3 次重开会撞预算），已在 `drawing-diff.md` 与下文写明处置。

本轮**没有**写 Git、没有写真实账本、没有改 `drawings/**` / `prd/**` / `reqdiscuss/**`；DRW-0004 的修改只在候选文件里。

## 1 改了哪些文件

| 文件 | 改动 |
|---|---|
| `src/codist/drawing_checks.py` | 新增 `ReopenState` / `reopen_state` / `check_reopen`：重开后恢复写权、只许 repair/fix-only、已受理任务整任务冻结、回收已移交模块（close 快照 + 注册承接图 + 最后一条生效 handover + `operator.override` + 历史正文 fallback fail-closed）；`run_checks` 接收 `ledger_events` / `root` |
| `src/codist/drawing.py` | `drawing_closed` 改按 `reopen_state`；`close_drawing` / `reopen_drawing` 加锁、状态门、幂等、预算、批准人、写权去向快照；新增 `close` / `reopen` CLI 子命令与退出码 |
| `src/codist/drawing_schema.py` | `TASK_KINDS` 加 `repair` / `fix-only`（REQ-74 的任务类别；authority 检查同步） |
| `src/codist/drawing_arch.py` | `authority_of` 必填范围扩到 `repair` / `fix-only` |
| `src/codist/drawing_codes.py` | 新增 `E_REOPEN_TASK_KIND` / `E_REOPEN_ACCEPTED_CHANGED` / `E_REOPEN_OWNER_RECLAIM` 与 fix |
| `src/codist/drawing_audit.py` | 把已读账本事件传给 `run_checks`，体检也复核重开边界 |
| `docs/DRAWING-CODES.md` | 新增 §8.16.1 与三个码的逐行登记（新码必须进文档；见 §8 的边界说明） |
| `tests/test_drawing_reopen.py` | 重开冻结（含 seq 乱序与多次 close）、repair-only、整任务冻结、收口产物 fail-closed、回收正/反例、预算、事件形状 |
| `tests/test_drawing_close_cli.py` | close/reopen CLI 的退出码、stderr 首行码、幂等、预算、事件增量；全部临时 root |
| `tests/test_drawing_lifecycle.py` / `_e2e.py` | 跟随有效 hash、`approved_by` 与新状态门；期望未放宽 |
| `tests/test_drawing_contract.py` | `repair` / `fix-only` 种类可被 schema 接受，未知 kind 仍拒 |
| `tests/fixtures/close-cycle/` | EP-06/EP-07 e2e 的模板根（初始只有 `drawing.validated`；不指向真实账本） |
| `dispatch/M3/A3/DRW-0004.rev5.candidate.md` | rev5 整份候选 |
| `dispatch/M3/A3/drawing-diff.md` | rev4 → rev5 逐指针差异 |
| `dispatch/M3/A3/codex-task.md` / `codex.md` / `codex.round1.md` / `codex.round2.md` | 三轮只读评审的输入与收据 |
| `dispatch/M3/A3/fullsuite.log` | 全量测试原始输出 |
| `dispatch/DRW-0004/dry-run.md` | 只追加 rev5 干跑段（缺口 12–17 与处置） |

## 2 候选图与检查

- 候选：`dispatch/M3/A3/DRW-0004.rev5.candidate.md`
- `revision: 5`，`schema: codist/drawing@5`，`drawing_hash = 73fd15225fc6866f83d6af6f818187a10aafa2d5b4cfa3683906d798b0e911b6`（前 8 位 `73fd1522`）
- `py -m codist.drawing check --stage list dispatch/M3/A3/DRW-0004.rev5.candidate.md --root <仓库根>` → `pass`，**exit 0**，findings `[]`
- `py -m codist.drawing audit dispatch/M3/A3/DRW-0004.rev5.candidate.md --root <仓库根>` → `pass：0 findings`，exit 0
- 干跑门（把候选临时放到 `drawings/DRW-0004.md`、保留 dry-run）模拟：`E_DRY_RUN_*` 0 条

候选只做了这些改动：`revision 4→5`；EP-01 / W-01 换真实 `check --stage list`；新增 EP-06（close）/ EP-07（reopen，`auth:"operator"`）与 W-08/W-09；T03 补 `drawing#close_drawing` / `drawing#reopen_drawing` 属主、C-08 / X-02；T05 的 C-02 跟随 EP-01，补 C-12 / C-13 / X-07 / X-08。scope、REQ-74/AC-93 的 traces、原交付物与步骤、`must_not`、`forbidden` 均未删未缩。`confirmation` 已从候选移除：rev5 首次注册必须由督导用 A3 的 override 授权重新签，避免把 round12 的旧授权带进新版本。

## 3 codex P0/P1/P2 与逐条处置

| 轮 | 结论 | finding | 处置 |
|---|---|---|---|
| round1 | P0=0 / P1=4 / P2=2 | P1-1 已受理任务只冻结三个字段，可换 `steps[].run` 改证据 | 改为整任务冻结（任何字段变化都拒），补“换证据命令”反例 |
| | | P1-2 图内 `capability_ref` 前缀即算批准 | 改为必须同时有账本 `operator.override`（`scope={drawing_id,module}`）与指回本图的新 `handover`；图内字符串不算 |
| | | P1-3 保留向外 handover 被误判为抢回 | 按最后一条生效 handover 判：仍向外移交就放行；只有最后一条指回本图才要求批准 |
| | | P1-4 旧 close 无快照时 fallback 漏移交 | 只从 hash 可核验的当前/历史正文补；补不到 fail-closed |
| | | P2-1 事件列表与 seq 混用 | 每类事件取最大 seq；补多次 close/reopen 乱序测试 |
| | | P2-2 固定 fixture 重复跑撞预算 | 保留为已知 P2（见 §6） |
| round2 | P0=0 / P1=2 / P2=2 | P1-1 混合 handover（`[outbound, self]`）可绕过 | 按同一模块最后一条生效条目判；补正/反例 |
| | | P1-2 CLI 自声明 validator/supervisor 角色 | 按题设信任边界处理：认证属 M5 派发/督导面；本轮把候选 `auth` 从 `none` 改为 `operator`，回收批准改为账本 `operator.override`，actor 角色仍由能力表固定，不由用户参数决定。round3 接受为范围外 |
| | | P2 文档与实现口径不一致 | §8.16.1 改成“账本 operator.override”，与代码一致 |
| | | P2 fixture 持久性 | 同 P2-2 |
| round3 | **P0=0 / P1=0 / P2=1** | P2 仍只有固定 fixture 重复跑 | 已记录；C-12/C-13 在模板上是一次性 e2e，重复验证请先复制 fixture 到临时根；轮末可恢复模板（初始只有 validated 事件） |

round3 原文见 `dispatch/M3/A3/codex.md`；round1/round2 分别留在 `codex.round1.md` / `codex.round2.md`。codex 只读，没有改文件/账本/Git。

## 4 全量测试

```text
Ran 1354 tests in 116.160s

OK
```

原始输出：`dispatch/M3/A3/fullsuite.log`。命令：`py -m unittest discover -s tests -t .`（`PYTHONPATH=<仓库根>\src`），全部离线，账本与 fixture 写入只用临时 root。

## 5 `git status --porcelain` 实际输出

```text
 M dispatch/DRW-0004/dry-run.md
 M dispatch/M3/A2/report.md
 M docs/DRAWING-CODES.md
 M src/codist/drawing.py
 M src/codist/drawing_arch.py
 M src/codist/drawing_audit.py
 M src/codist/drawing_checks.py
 M src/codist/drawing_codes.py
 M src/codist/drawing_schema.py
 M tests/test_drawing_contract.py
 M tests/test_drawing_lifecycle.py
 M tests/test_drawing_lifecycle_e2e.py
 M tests/test_drawing_reopen.py
?? dispatch/M3/A3/
?? tests/fixtures/close-cycle/
?? tests/test_drawing_close_cli.py
```

- 没有 `drawings/**`、`prd/**`、`reqdiscuss/**`、真实 `ledger/**` 改动；本轮也没写 Git。
- `M dispatch/M3/A2/report.md` 是进入本轮前工作区已有的改动，**不是本轮产生**，本轮未触碰。
- `?? dispatch/M3/A3/` 里含派工方预置的 `prompt.md` / `dispatch.md` 与本轮产出。

## 6 督导应用候选图 + 注册步骤建议

1. 把 `dispatch/M3/A3/DRW-0004.rev5.candidate.md` 整份覆盖到 `drawings/DRW-0004.md`（保留文件其余正文/围栏结构）。
2. 给机器块补 `confirmation`：`by:"operator"`（或带 A3 授权的 supervisor 代签 + `capability_ref`），`drawing_hash:"73fd15225fc6866f83d6af6f818187a10aafa2d5b4cfa3683906d798b0e911b6"`。`confirmation` 不进 `drawing_hash`，补签不会改 hash。
3. `py -m codist.drawing check --stage list drawings/DRW-0004.md --root <仓库根>` 复跑，应为 `pass` / exit 0。
4. 写一条 `operator.override`（A3 预算第 1 条）：`scope` 至少含 `drawing_id:"DRW-0004"`、`revision:5`，`reason` 与 `capability_ref` 非空（M2 已收口，`_milestone_frozen` 需要它）。
5. `py -m codist.drawing check --stage full --require-checks drawings/DRW-0004.md --root <仓库根>`（A3 预算第 2 条：`drawing.validated`）。共 **2 条事件**，不写 close/reopen。
6. 复核：`drawings/DRW-0004.rev5.json`、`drawings/REGISTRY.json` 的 rev5 条目、`audit` 0；其它已注册图不动。本轮候选本身不写账本，也没有重开事件，所以 `E_REOPEN_*` 不会在注册时触发。

## 7 已知边界 / 需要督导裁决

- **CLI 调用者认证**：仓库没有认证层，`Ledger` 只按事件 `actor.role` 与能力表判定。本轮按题设把“谁可以调用 CLI”归 M5 派发/督导面；已做的是候选 `auth:"operator"`、回收必须账本 `operator.override`、close/reopen 的 actor 角色固定（validator / supervisor）。若要求 CLI 自身校验令牌/身份，需要新增 REQ/AC 与认证上下文，不在 A3。
- **固定 fixture**：`tests/fixtures/close-cycle` 是 e2e 模板，C-12/C-13 连续跑满 3 次重开会撞 REQ-39 预算；重复验证请复制到临时根，或轮末恢复模板（当前模板只有初始 `drawing.validated`）。
- **`docs/DRAWING-CODES.md`**：只在 §8.16.1 登记本轮三个新码与 fix。任务 3.1 要求新码必须进“闭集 + fix + 文档”；`tests/test_drawing_codes_have_fix.py` 会逐行比对文档，因此这是必要改动；未改其它章节。
- **`dispatch/M3/A2/report.md`**：既有改动，无法归因本轮；请督导在提交时按来源处理。
