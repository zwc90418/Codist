# DRW-0013 T07 codex 评审收据

本文件是 T07 交付物 D-04 的落点：先摘录候选图纸的十轮 codex 复审结论，再记录对**收据本身**的只读 codex 复核。两段评审都只读，评审者未修改任何文件、未写账本。

## 1 候选图纸的十轮 codex 复审（B1c / B1c-fix）

- **最终轮输出**：`dispatch/M3/B1c/codex-fix-10.md`（第 10 轮）。
- **最终结论**：**`P0=0 / P1=0 / P2=0`**；两条原 P2 均已修复，无新 finding。
- **轨迹总表**：`dispatch/M3/B1c-fix/report.md` §4、`dispatch/M3/B1c-fix/DONE.md`。
- **评审对象（第 10 轮）**：
  - 候选图纸 `dispatch/M3/B1c/DRW-0013.candidate.md`（`DRW-0013` rev1，`codist/drawing@6`，`drawing_hash` 前 8 位 `1c0887e6`）：7 个任务、6 个入口 EP-01…EP-06、19 条 wiring、`expected` 的 machine/manual 断言、`done_when`；
  - 八个 AC 测试模块（AC-82/85/87/97/98/99/100/108）与 `tests.test_review_record` / `tests.test_review_gate_roots`；
  - M3 临时评审记录 `reviews/PRD-0001.rev17.review.json` 与 `.md`；
  - strict `drawing check --stage list`、`prd_revision scan --root F:\codist`、`evaluate --root F:\codist --record …` 的实跑结果。
- **第 10 轮的复核点**（见 `dispatch/M3/B1c-fix/codex-task-10.md`）：REQ-69 理由里的六项摘要是否与正文逐项对应；“拆成 N 条”是否有 `N = max(AC 数, obligations 数, 2)` 的回归断言。两项都给出“已核，证据在 …”后判 0。
- **该轮的限制**：`codex-fix-10.md` 自己写明——评审环境 `py` 报 `No installed Python found!`，因此第 10 轮**没有独立复跑** Python 测试；`1629 tests OK` 与三个检查属于施工会话提供的结果。本 T07 收据不把这条限制藏起来：本次 B5b 的实际机器证据是 `dispatch/M3/B5b/logs/` 下的原始输出（其中 `full-suite.txt` 为 `Ran 1797 tests … OK`）。

### 1.1 十轮轨迹（摘自 `dispatch/M3/B1c-fix/report.md` §4）

| 轮次 | 输出 | 结论 |
|---|---|---|
| 原始 | `dispatch/M3/B1c/codex.md` | P0=0 / P1=8 / P2=1 |
| 1 | `codex-fix.md` | P0=0 / P1=4 / P2=3 |
| 2 | `codex-fix-2.md` | P0=0 / P1=1 / P2=2 |
| 3 | `codex-fix-3.md` | P0=0 / P1=1 / P2=1 |
| 4 | `codex-fix-4.md` | P0=0 / P1=1 / P2=0 |
| 5 | `codex-fix-5.md` | P0=0 / P1=1 / P2=0 |
| 6 | `codex-fix-6.md` | P0=0 / P1=1 / P2=0 |
| 7 | `codex-fix-7.md` | P0=0 / P1=1 / P2=0 |
| 8 | `codex-fix-8.md` | P0=0 / P1=1 / P2=1 |
| 9 | `codex-fix-9.md` | P0=0 / P1=0 / P2=2 |
| 10 | `codex-fix-10.md` | **P0=0 / P1=0 / P2=0** |

## 2 对收据本身的只读复核（B5b）

- **复核对象**：`dispatch/DRW-0013/T07/receipt.md`。
- **复核任务**：`dispatch/M3/B5b/codex-task.md`（由施工会话写，明确“只读、不写文件、不改账本”）。
- **复核通道**：
  ```
  Get-Content dispatch/M3/B5b/codex-task.md -Raw -Encoding UTF8 |
    codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/M3/B5b/codex.md -
  ```
- **复核要求**：核对三件事——命令是否真跑（14 条步骤与 `logs/t07-cNN.txt` 逐条对）、退出码是否与记录一致（含 strict check / audit / scan / 153 tests / 1797 tests / 全根 evaluate）、AC 对照是否自洽（verify 命令、正例 0、反例 2、错误码与日志一致）。另核对记录形状数字（90 REQ / 86 候选 / 90 verdict / 3 能力 / 2 diff）、`pending` 空、M4 边界与 pin。

### 2.1 第 1 轮

- 输出存档：`dispatch/M3/B5b/codex-round1.md`。
- 结论：**`P0=1 P1=1 P2=0`**。
  - `P0_1`：C-05 摘要把 `extraction_diff.items` 写成 2 条，日志实际 1 条 → 已改为 **1 条**（§3 全根结果的 2 条保持不变，那是真实记录）。
  - `P1_1`：X-07 要求的独立评审收据 `dispatch/DRW-0013/T07/codex-review.md` 当时尚不存在 → 本文件在重跑前落盘。
- 其余核对项（14 条命令同构、全部退出码、8 条 AC 的 verify/正反例、记录数字、machine 8/8、`pending` 空、pin、M4 边界）均与真相源相符。

### 2.2 第 2 轮（重跑）

- 输出：`dispatch/M3/B5b/codex.md`（每轮覆盖写入；第 1 轮另有 `codex-round1.md` 存档）。
- 结论：**`P0=0 P1=0 P2=0`**。两处修复均已核实；14 条命令与日志、全部退出码、8 条 AC 的 verify/正反例、记录数字（90/86/90/3/2）、全根 machine 8/8、`pending`/`warnings` 空、drawing hash、PRD/ARCH pin 与 M4 边界均相符，未发现把人工结论写成机器通过。

### 2.3 第 3 轮（两条 P2）

- 输出存档：`dispatch/M3/B5b/codex-round3.md`。
- 结论：**`P0=0 P1=0 P2=2`**。
  - `P2_1`：AC-108 的说明写“完整命令”却只列省略路径 → 已改为三条逐字命令。
  - `P2_2`：§6.3 “本文件的存在性”指代错误（补建的是 `codex-review.md`，不是收据）→ 已改为点名 `dispatch/DRW-0013/T07/codex-review.md`。

### 2.4 第 4 轮（最终）

- 输出：`dispatch/M3/B5b/codex.md`。
- 结论：**`P0=0 P1=0 P2=0`**。两条 P2 均已核实修复；完整复核（14 条命令、退出码、8 条 AC 正反例、153/1797 tests、记录数字、全根 machine 8/8、pending/warnings 空、hash、pin、M4 边界）全部通过，未发现把人工结论写成机器通过。
- 最终计数：`dispatch/M3/B5b/DONE.md`。
- 四轮只读复核均未改 `logs/` 下的原始机器证据；收据的机器数字与命令自始至终未变，改动仅是记录性措辞与补建本文件。

## 3 人工与机器的边界

- 本文件只转录 codex 的 `P0/P1/P2` 与逐条意见，不改写结论；REQ-78–81 的语义判断仍归评审，未写成机器通过。
- 收据级复核只证明“记录与实跑一致”，不替代 `drawings/DRW-0013.md` 的 strict check、audit 与全量测试；那些门禁的退出码在 `receipt.md` §5 与 `dispatch/M3/B5b/logs/`。
- 这是 T07 的收据，不是 M4 的 `review.jsonl`；M4 迁移时字段名不变，只换容器。
