# 评审：DRW-0003 / T02

> 对象：三层判据、check/confirm 拆分与 M1 正式收口（`drawings/DRW-0003.md` T02）。
> 施工：DSH 子代理 `87e46270`。评审：codex `gpt-6-astra` / high，`--sandbox read-only`。
> 第一轮结论：**不能收**（4 条 P1，0 P0）。本文件记录逐条处置与复核。

## 1. 第一轮 4 条 P1 与处置

| # | P1 | 处置 | 验证 |
|---|---|---|---|
| 1 | `TimeoutExpired` 分支没有赋值 `result`，超时会 `UnboundLocalError` 崩掉，而不是 L1 缺口 | 已改 `src/codist/closure.py`：超时返回 `actual_exit=None` + `timeout:true`，由 L1 记缺口；`check`/`confirm` 退 2 | `tests/test_closure_idempotent.py::test_timeout_becomes_a_gap_instead_of_a_crash` |
| 2 | 输出摘要无差别吞掉所有数字；POSIX 临时路径又没归一化 | 已改：`evidence_digest` 的稳定口径保持 seq 75 已冻结的行为（Windows 路径替换 + 数字折叠），**新增** POSIX 临时路径归一化；另加 `content_sha256`（只换已声明的易变元数据、保留有效数字）写进 `evidence[]`，不参与 `evidence_digest`。理由：M1 的 `milestone.closed` 已冻结，改稳定口径会让幂等失效；有效数字变化由 `content_sha256` 暴露 | `test_stable_digest_ignores_timings_and_counts`、`test_content_digest_keeps_meaningful_numbers`、`test_posix_temp_paths_are_normalized`、`test_temp_paths_are_normalized_in_both_digests` |
| 3 | revision 变异测试同时改步骤/证据，只证明 digest 冲突，没证明 revision 冻结 | 已拆：该测试改名 `test_different_evidence_after_close_is_rejected`，只证明“收口后证据变化 → digest 不同 → 拒”；revision 冻结归 T04 的 `tests/test_milestone_frozen.py`，在 T02 里写明 | `test_different_evidence_after_close_is_rejected` 通过 |
| 4 | `closure.py` 518 行 > 图纸 `ceilings.file_lines: 400`，只列残留风险不算正式例外 | 已走正式例外：`DRW-0003` 升 **rev4**（seq 76），`ceilings.ratchet_exceptions` 登记 `src/codist/closure.py` 518 行、owner=supervisor、due=DRW-0005；任务/scope/wiring/断言不动 | `drawing check drawings/DRW-0003.md --require-checks` 通过；账本 seq 76 |

## 2. 督导独立复核

| 命令 | 退出码 | 结果 |
|---|---|---|
| `{python} -m unittest tests.test_milestone_close tests.test_closure_idempotent` | 0 | 22 tests OK（P1 修复后） |
| `{python} -m unittest discover -s tests -t .` | 0 | 889 tests OK / 0 skip |
| `{python} -m codist.ledger verify --full` | 0 | 通过；账本 76 条（74 + M1 收口 + DRW-0003 rev4） |
| `{python} -m codist.plan --check` | 0 | 一致（rev4 后已 `plan --write`） |
| `{python} -m codist.closure check --milestone M1 --json` | 0 | 缺口 0；6 条红转绿控制按配对规则放行；digest 见 §3 |
| `{python} -m codist.prd_revision scan --root .` | 0 | pass |
| `{python} -m codist.portability check --all` | 0 | 清理 0 / 冻结 69 |

## 3. M1 收口事实

- 账本 seq **75**：`milestone.closed`，payload 恰好 `{milestone_id:"M1", evidence_digest:"ea5c7ec5…"}`，
  actor `validator/codist.closure`。
- `docs/closure/M1.json`：`status:"closed"`、`ledger_seq:75`、`not_an_event:false`、186 条 `evidence[]`；
  `ac_deferred` 两条（AC-02→M5、AC-61→M3）原样保留；`exceptions`/`review`/`manual`/`basis` 保留。
- 收口后 `prd_revision._closed_milestones('.')` 读到 `{'M1'}`，M2 的里程碑门据此放行。
- `check --milestone M1` 复跑后 **digest 与 seq 75 不一致**（`6f5896fe…` vs `ea5c7ec5…`）：
  逐条比对 186 条证据，差异只在 11 条含全量/组合 `unittest` 输出的条目——新测试让进度行
  与用例数变化，摘要随测试套件增长而漂移。seq 75 是已冻结的历史事件，不改写；处置见 §4。
- 6 条红转绿控制：`DRW-0001/T01/C-01`、`T02/C-01`、`T04/C-01`、`T05/C-01`、`T06/C-01`、`T07/C-01`
  （expect=1、actual=0，pair 均 C-03），按配对规则放行并写入 `evidence[]`。

## 4. digest 漂移的处置（第二轮）

- **事实**：M1 收口事件 seq 75 的 digest 是 `ea5c7ec5…`；T02 施工后全量测试从 862→889，
  含 `unittest` 输出的 11 条证据摘要变了，`check` 复算出 `6f5896fe…`。
- **判定**：事件是历史事实，不改写、不追加第二条；`confirm` 对已收口里程碑按
  **milestone_id 幂等**（退 0、不追加），不再用本次 digest 去拒绝历史事件。
  `check`/`confirm --json` 仍报告 `event_digest_matches`，让人看得到漂移。
- **为什么不是“同 digest 才幂等”**：digest 含全量测试输出，测试一增长就必然漂移；
  用 digest 做幂等键等于“以后永远 confirm 失败”。幂等键是 `milestone_id`，digest 是证据指纹。
- **为什么不是改 stable 归一化**：M1 事件已冻结，改算法只会让历史事件永远对不上；
  `content_sha256` 保留有效数字变化，供评审比对。
- 新增测试：`test_different_evidence_after_close_is_idempotent`（证据再变也退 0、只一条事件）、
  `test_stable_digest_ignores_timings_and_counts`、`test_content_digest_keeps_meaningful_numbers`、
  `test_posix_temp_paths_are_normalized`。

## 5. 第二轮 codex 复核（P1×3 + P2×1）与处置

| # | 第二轮问题 | 处置 |
|---|---|---|
| P1-1 | 锁内竞争分支仍调用已删的 `_digest_conflict`，会 `NameError`；同 digest 分支不更新 `data["event"]`，误报 `closed:false` | 已改：锁内外统一按 `milestone_id` 幂等，锁内发现事件就 `data["event"]=event` 后退 0；`_digest_conflict` 已删 |
| P1-2 | `content_sha256` 算了但公开面看不到；重复 confirm 不保存本轮摘要 | 已改：`closure_model.content_digest(entries)` + `check/confirm --json` 的 `content_digest` 字段；首次收口的投影也写 `content_digest`；M1 的历史投影不回填 |
| P1-3 | rev4 例外记 518 行，实际 548；`closure_model.py` 402 也超 400 | 已改：`DRW-0003` 升 **rev5**（seq 77），例外更新为 `closure.py:548` + `closure_model.py:402`（owner=supervisor、due=DRW-0005） |
| P2-1 | 普通文本 `check` 不显示 digest 漂移 | 已改：`check` 打印本轮内容摘要；有历史事件且 digest 不同时打印“事件是历史事实、不改写”的提示 |

复核：`drawing check drawings/DRW-0003.md --require-checks` 通过（seq 77）；全量 889 tests OK；
`ledger verify --full` / `plan --check` / `portability --all` 全 0。

## 6. 第三、四轮（收敛到能收）

| 轮 | 结论 | 处置 |
|---|---|---|
| 第三轮 | 不能收：例外 548/402 又落后实际 560/417；file 证据没有 content_sha | 已改：file 条目补 `content_sha256`；`DRW-0003` 升 **rev6**（seq 78），例外对齐 **560 / 418** |
| 第四轮 | **能收**：行数 560/418 与例外一致；file 内容变化会改变 `content_digest`、不改变 `evidence_digest`；rev6 只改例外/revision/hash。仅 1 条 P2：两处注释仍写旧幂等口径 | 已改注释（不增删行，行数仍 560/418）；全量 889 tests OK，ledger/plan/portability 全 0 |

## 7. 残留风险

1. `closure.py:560`、`closure_model.py:418` 的例外来自 rev6 的 `ratchet_exceptions`（owner=supervisor、due=DRW-0005）。
2. T02 的测试把 revision 冻结面交给 T04；T04 必须补 `tests/test_milestone_frozen.py`。
3. `sources baseline --write` 在本仓非幂等（首跑会补锚点），T02 已隔离复跑；后续任务不得在真仓库跑它。
4. M1 事件 seq 75 的 digest `ea5c7ec5…` 是历史事实；当前证据复跑会得到不同 digest（全量测试输出随用例数漂移），
   `confirm` 按 `milestone_id` 幂等，`check --json` 的 `event_digest_matches` 报告漂移。不改写事件。
