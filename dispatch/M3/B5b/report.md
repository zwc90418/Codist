# B5b 报告：DRW-0013 T07 集成收据与收据级 codex 复核

- **派工**：`dispatch/M3/B5b/prompt.md`（B5b 施工会话）。
- **执行者**：B5b 施工会话（DSH agent）；`py` = Python 3.12.9；`$env:PYTHONPATH='F:\codist\src'`；仓库根 `F:\codist`；日期 2026-11-05（Asia/Shanghai）。
- **图纸**：`DRW-0013` rev1（`codist/drawing@6`，`drawing_hash` 前 8 位 `1c0887e6`）；PRD-0001 rev17 `fbf19548…`；ARCH-0001 rev3 `42e3bd4f…`。
- **写权**：只写 `dispatch/DRW-0013/T07/**` 与 `dispatch/M3/B5b/**`；未写 Git、账本、`drawings/**`、`prd/**`、`reqdiscuss/**`、`arch/**`；未改实现。

## 1 结论（先行）

- T07 的 **14 步（C-01…C-14）14/14 实跑**，`expect_exit=0` 全部命中；八个 AC 测试模块 8/8 exit 0。
- 八条 AC + `tests.test_review_record` + `tests.test_review_gate_roots` 合并复跑：**`Ran 153 tests … OK`，exit 0**。
- 全量 `py -m unittest discover -s tests`：**`Ran 1797 tests … OK`，exit 0**（与派工基线 1797 一致）。
- strict `drawing check --stage full drawings/DRW-0013.md` → **0 / pass**；`drawing audit DRW-0013` → **0 / 0 findings**。
- `evaluate --root F:\codist --record reviews/PRD-0001.rev17.review.json --json` → **0**；machine **8/8（1.0）**；`review.pending[]` **空**。
- 收据级 codex 复核共四轮：第 1 轮 `P0=1 P1=1 P2=0`；第 2 轮 `P0=0 P1=0 P2=0`；第 3 轮 `P0=0 P1=0 P2=2`；第 4 轮（最终）**`P0=0 P1=0 P2=0`**。**无 blocked。**

## 2 交付物

| 交付物 | 路径 | 状态 |
|---|---|---|
| T07 集成收据 | `dispatch/DRW-0013/T07/receipt.md` | 已写 |
| T07 codex 评审收据 | `dispatch/DRW-0013/T07/codex-review.md` | 已写 |
| 收据级复核任务 | `dispatch/M3/B5b/codex-task.md` | 已写 |
| 收据级复核输出（最终） | `dispatch/M3/B5b/codex.md` | `P0=0 P1=0 P2=0` |
| 收据级复核输出（第 1…3 轮存档） | `dispatch/M3/B5b/codex-round1.md`、`codex-round2.md`、`codex-round3.md` | P0=1/P1=1/P2=0；0/0/0；0/0/2 |
| 机器证据日志 | `dispatch/M3/B5b/logs/` | 32 个文件（见 §4） |
| 本报告 / 完成标记 | `dispatch/M3/B5b/report.md`、`DONE.md` | 已写 |

## 3 实跑汇总

| 类别 | 命令（在 `F:\codist`） | exit | 结果 |
|---|---|---|---|
| EP-01 | `py -m codist.drawing check --stage list dispatch/M3/B1c/DRW-0013.candidate.md --root F:\codist` | 0 | `pass` |
| EP-02 | `py -m codist.prd_revision scan --root tests/fixtures/prd-revision-impact` | 0 | `pass` + 七类 impact |
| EP-03 | `py -m codist.evaluate --root tests/fixtures/evaluate --json` | 0 | machine 8/8；pending 2（夹具刻意） |
| EP-04 | `py -m codist.evaluate --root tests/fixtures/prd-review --record tests/fixtures/prd-review/record.json --json` | 0 | machine 8/8；pending 空；warnings 3 |
| EP-05 | `py -m codist.evaluate --root tests/fixtures/hidden-review --record tests/fixtures/hidden-review/record.json --json` | 0 | machine 8/8；pending 空 |
| EP-06 | `py -m codist.evaluate --root tests/fixtures/arch-novice --record tests/fixtures/arch-novice/record.json --json` | 0 | machine 8/8；pending 1（`new_req`） |
| AC-82 | `py -m unittest tests.test_code_capability_trace` | 0 | 18 tests |
| AC-85 | `py -m unittest tests.test_prd_revision_impact` | 0 | 13 tests |
| AC-87 | `py -m unittest tests.test_evaluate` | 0 | 20 tests |
| AC-97 | `py -m unittest tests.test_req_atomicity` | 0 | 10 tests |
| AC-98 | `py -m unittest tests.test_req_architecture_fit` | 0 | 13 tests |
| AC-99 | `py -m unittest tests.test_hidden_requirements` | 0 | 12 tests |
| AC-100 | `py -m unittest tests.test_blind_extraction` | 0 | 22 tests |
| AC-108 | `py -m unittest tests.test_arch_novice` | 0 | 26 tests |
| 记录形状 | `py -m unittest tests.test_review_record` | 0 | 14 tests |
| 可达性/单缺陷 | `py -m unittest tests.test_review_gate_roots` | 0 | 5 tests |
| 合并 | 上述 10 个模块一次跑 | 0 | `Ran 153 tests … OK` |
| 全量 | `py -m unittest discover -s tests` | 0 | `Ran 1797 tests … OK` |
| strict check | `py -m codist.drawing check --stage full drawings/DRW-0013.md --root F:\codist` | 0 | `pass`；`--json` 为 `[]` |
| audit | `py -m codist.drawing audit DRW-0013 --root F:\codist` | 0 | 0 findings |
| scan | `py -m codist.prd_revision scan --root F:\codist` | 0 | `pass` |
| 全根 evaluate | `py -m codist.evaluate --root F:\codist --record reviews/PRD-0001.rev17.review.json --json` | 0 | machine 8/8、`pass_rate=1.0`、pending 空、warnings 空 |

十个 AC/记录反例（W-01…W-19 的 10 条命令）全部 exit 2，错误码与收据 §2 一致；逐条日志在 `logs/t07-neg-*.txt`。

## 4 证据日志清单（`dispatch/M3/B5b/logs/`）

- `t07-c01.txt` … `t07-c14.txt`：T07 的 14 步；每个文件首行为 `$ py …`，第二行为 `EXIT=`。
- `t07-neg-ac82.txt`、`t07-neg-ac85.txt`、`t07-neg-ac87.txt`、`t07-neg-ac97.txt`、`t07-neg-ac98.txt`、`t07-neg-ac99.txt`、`t07-neg-ac100.txt`、`t07-neg-ac108-w17.txt`、`t07-neg-ac108-w18.txt`、`t07-neg-ac108-w19.txt`：八条 AC 的十组反例，全部 `EXIT=2`。
- `accept-check.txt`、`accept-audit.txt`、`accept-scan.txt`、`accept-review-record.txt`、`accept-review-gate-roots.txt`、`accept-ac-plus-review.txt`、`accept-evaluate-full.txt`：验收命令原始输出。
- `full-suite.txt`：`Ran 1797 tests in 232.455s` / `OK` / `EXIT=0`。

所有日志由 Python `subprocess` 直接捕获 stdout/stderr 后以 UTF-8（无 BOM、LF）落盘，未经人工改写。

## 5 收据级 codex 复核

| 轮次 | 输出 | 结论 | 处置 |
|---|---|---|---|
| 1 | `dispatch/M3/B5b/codex-round1.md` | `P0=1 P1=1 P2=0` | P0：C-05 的 `extraction_diff.items` 写成 2 条（日志 1 条）→ 改为 1；P1：`codex-review.md` 当时不存在 → 重跑前落盘 |
| 2 | `dispatch/M3/B5b/codex-round2.md` | `P0=0 P1=0 P2=0` | 两处修复已核，无新 finding |
| 3 | `dispatch/M3/B5b/codex-round3.md` | `P0=0 P1=0 P2=2` | P2：AC-108 只列省略路径 → 补三条完整命令；§6.3 指代错误 → 点名 `codex-review.md` |
| 4 | `dispatch/M3/B5b/codex.md` | **`P0=0 P1=0 P2=0`** | 两条 P2 已核，完整复核通过 |

- 复核任务：`dispatch/M3/B5b/codex-task.md`。
- 通道：`codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o … -`。
- 复核点：14 条命令是否真跑（日志逐条）、退出码是否与记录一致、8 条 AC 的 verify/正例/反例是否自洽；另核记录数字、machine 8/8、pending 空、pin 与 M4 边界。
- 候选图纸的十轮复审结论（`P0=0/P1=0/P2=0`）已在 `dispatch/DRW-0013/T07/codex-review.md` 摘录；其第 10 轮未独立复跑 Python 测试的限制也如实记录。

## 6 遗留与边界

1. **REQ-78–81 的机器化 `review.jsonl` 留 M4**：M3 只产出临时形态 `reviews/PRD-0001.rev17.review.json` + `.md`，字段名不变、只换容器；PRD 注册口的 `gate_findings` 接线与 `E_REVIEW_*` 专用码随 M4 落地。
2. 本任务只做 T07 的集成核对与收据，不回写 T01–T06 的实现结论，不把人工语义判断写成机器通过。
3. 未发现需要 blocked 的实现缺陷；`drawing check` / `audit` / 八条 AC / 全量 / 全根 evaluate 全部通过。
4. 未新增 Git 提交；工作区新增仅限 `dispatch/DRW-0013/T07/`、`dispatch/M3/B5b/`（含 `logs/`）。本会话未写 `dispatch/M3/manual.jsonl`（督导的收口记录）。
5. **提交快照说明**：复核期间督导提交了 `4a2e2a1`（中途快照），当时 `codex.md` 还是第 3 轮的 `P2=2`，而 `DONE.md` 已是最终计数。本会话随后完成第 4 轮 `P0=0/P1=0/P2=0`，最终状态落在工作区的 `codex-review.md` / `codex.md` / `report.md` 未提交改动里；请督导复核后把这三处一并提交，使 HEAD 与 `DONE.md` 一致。
6. **并发活动**：复核期间同一工作区还有督导/测试进程在跑（`dispatch/M3/manual.jsonl` 的时间戳、`tests/fixtures/{amend-cycle,close-cycle,scope-change}/**` 的改动与 `DRW-9002.rev2.json` / `DRW-9004.rev2.json` 等未跟踪文件）。这些都不在本会话写权内、也不是本会话产物；本会话只写 `dispatch/DRW-0013/T07/**` 与 `dispatch/M3/B5b/**`。如这些夹具改动需要回滚，按 `AGENTS.md` 的 Git 规矩由督导处理，本会话不动它们。
