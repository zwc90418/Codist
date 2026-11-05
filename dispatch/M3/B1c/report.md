# B1c 报告：DRW-0013「M3 治理与评审判据」候选

- 轮次：B1c（只做 DRW-0013 候选；不改 `drawings/**`，不写账本、不写 Git）。
- 时间：2026-11-05（Asia/Shanghai）。
- 产物：本报告 + `DRW-0013.candidate.md` + `codex-task.md` / `codex-task-short.md` +
  `dispatch/DRW-0013/dry-run.md`。**`codex.md` 未产出**（配额阻断，见 §5）。

## 1 结论（先行）

**候选完成；图纸级自检通过（`--no-strict` exit 0 / pass），严格门只剩 8 条
`E_AC_UNREACHABLE`——八个测试文件与 `src/codist/evaluate.py` 是 B5 的实现内容，不是图纸缺陷。
本会话拿不到 codex 评审（上游配额 403），P0/P1 状态未知，注册前必须补跑（命令见 §8）。**

- 候选：`dispatch/M3/B1c/DRW-0013.candidate.md`（`codist/drawing@6`，DRW-0013 rev1，M3，
  PRD-0001 rev17，ARCH-0001 rev3 pin）。
- `drawing_hash = 8af71ea82cd50cd44cef6addc0688154eb4b3658d404a6c71e0654c587e8e3de`
  （不含 `confirmation`，督导签名不会改变它）。
- 独立干跑（REQ-44）已做：`dispatch/DRW-0013/dry-run.md` 记了 8 条缺口与逐条处置，8 条全部落进候选。

## 2 候选内容

| 项 | 值 |
|---|---|
| 图纸 | `dispatch/M3/B1c/DRW-0013.candidate.md` |
| schema / revision / milestone | `codist/drawing@6` / 1 / M3 |
| PRD pin | `PRD-0001` rev17 `fbf19548…c447` |
| ARCH pin | `ARCH-0001` rev3 `42e3bd4f…eeab` |
| scope.req_refs | REQ-63 / 66 / 68 / 78 / 79 / 80 / 81 / 89 |
| scope.ac_refs | AC-82 / 85 / 87 / 97 / 98 / 99 / 100 / 108（PRD 里全部是 command 型） |
| 任务 | T01 能力棘轮；T02 影响面七类；T03 评估器；T04 原子性+架构契合；T05 中间能力+盲抽取；T06 非专家问答；T07 集成（kind=integration，最后） |
| 入口 | EP-01 `drawing check --no-strict`；EP-02 `prd_revision scan`；EP-03/04/05/06 `codist.evaluate`（用 `--root` 区分签名） |
| 接线 | 19 条 wiring，正/负例齐全；负例走语义夹具（坏能力图 / 命中图 / 缺输入根 / 坏评审记录），不再用 `--bogus` 充数 |
| 模块 | `checklist`(domain) / `prd_revision`(service) / `evaluate`(service) / `prd_duplicates`(domain) / `arch_review`(domain)，均在 ARCH rev3 |
| handover | 5 条：`checklist`→T01、`prd_revision`→T02、`evaluate`→T03、`prd_duplicates`→T04、`arch_review`→T06 |
| confirmation | **未写**，留给督导 |

### 2.1 边界与顺延

| 项 | 处置 |
|---|---|
| REQ-72 / REQ-14/15/17/57 评审记录机器化 | **不做**：M4；本图只产出 M3 临时记录 `reviews/PRD-0001.rev17.review.json` + `.md`，M4 迁 `review.jsonl` |
| PRD 注册口（`sources_model.gate_findings`）接评审门 | **顺延 M4**：M3 无 review 模块（ROADMAP D2）。同一批 validator 落在“该 PRD 版本首张图注册”这个可执行点；已注册版本（rev17）不追溯（REQ-37/ADR-009） |
| 新增 `E_REVIEW_*` 专用码 | **不做**：`drawing_codes` / `sources_model` 写权不在本图；复用既有裁决/追溯码，§3 逐条给了复用理由；专用码随 M4 的 review 模块登记（owner supervisor，due M4） |
| `drawing` / `drawing_codes` / `sources*` 的修改 | **不做**：`drawing`/`drawing_codes` 的写权在 DRW-0012 的 B4；本图入口全部复用既有 CLI 或新增 `codist.evaluate` |

### 2.2 codex 未评审时的独立复核

REQ-44 的干跑交给了一个没有出图上下文的只读复核者（子代理），它逐任务核了“建什么 / 落哪个文件 /
哪条命令证明”，并给出 8 条缺口：

1. W-01…W-07 的 negative 是用法错，证明不了接线；
2. T02 的 `impact_report` / `scan_impact` 是新符号还是扩 `changed_refs` 没写；
3. T02 的 C-02 在“命中图”夹具上不可能 exit 0；
4. T04 的坏记录路径不存在（声明 `bad/`，命令写父目录）；
5. “注册被拒”的证据落在非门禁的 `evaluate` 上；
6. 能力基线与真实码表/子命令没有对账，`inventory` 来源没写；
7. 同图内多任务共写一个模块的写权口径没写；
8. T07 缺人类可读 `.md` 与独立评审收据路径。

8 条已全部改成图（细节见 `dispatch/DRW-0013/dry-run.md` §3），当前 hash 即改后 hash。

## 3 检查结果

| 命令 | 结果 |
|---|---|
| `py -m codist.drawing check --stage list dispatch/M3/B1c/DRW-0013.candidate.md --root <根> --no-strict` | **exit 0 / `pass`** |
| 同命令去掉 `--no-strict` | exit 2，**恰好 8 条 `E_AC_UNREACHABLE`**（AC-82/85/87/97/98/99/100/108 的测试文件尚未落盘） |
| `py -m codist.drawing check --stage full …` | exit 2：8 条 `E_AC_UNREACHABLE` + 1 条 `E_CONFIRMATION_MISSING`（签名留给督导） |
| `py -m codist.drawing audit … --json` | exit 2：同样只有这 8 条（体检不跑注册态门，所以没有 confirmation） |
| `dispatch/DRW-0013/dry-run.md` 的缺口/处置解析 | 8 个缺口、8 条处置、无 `未处置/TODO/待定/open` |

`--no-strict` 只关 REQ-64 的 AC 可达性这一条（`drawing.validate_machine`），**没有放宽**其它任何检查；
严格门保持默认开启。B5 落完八个测试后，list/audit 会转 0，full 只剩 `E_CONFIRMATION_MISSING`。

## 4 边界与工作区

`git status --short`（本会话结束前）：

```
?? dispatch/DRW-0013/
?? dispatch/M3/B1c/
```

- 只写了 `dispatch/M3/B1c/**` 与 `dispatch/DRW-0013/dry-run.md`。
- `drawings/`、`prd/`、`reqdiscuss/`、`arch/`、`ledger/` **无任何改动**；`git status --short -- drawings prd reqdiscuss arch ledger` 为空。
- 没有写 Git、没有写账本、没有改 `OWNERS.json`。
- 候选、codex-task、dry-run 均为 UTF-8 无 BOM。

## 5 codex 只读评审：**未完成（环境阻断）**

- 模型/参数按派工：`-m gpt-6-astra -c model_reasoning_effort="high" -s read-only`。
- 第一次（`codex-task.md` 全文）：读了大量文件后中途失败——
  `403 Forbidden: Not enough quota to pre-consume for this request: ¥0.212806 remaining, ¥0.227990 required`
  （`tokens used 377,035`）。
- 第二次（`codex-task-short.md`，只判 4 件事）：仍失败——
  `403 Forbidden: Not enough quota … ¥0.018786 remaining, ¥0.072260 required`（`tokens used 42,768`）。
- 第三次（同短版，隔约 2 分钟再试）：仍失败——
  `403 Forbidden: Not enough quota … ¥0.024724 remaining, ¥0.067272 required`（`tokens used 12,918`）。
- 结果：`dispatch/M3/B1c/codex.md` **没有产出**，所以 **P0/P1/P2 未知**。本会话不能声称“无 P0/P1”。
  独立干跑（§2.2）顶替不了 codex：它只判任务边界与可执行性，不判评审口径。

## 6 给督导的注册步骤

1. **先补跑 codex**（配额恢复后）：
   ```powershell
   Get-Content dispatch/M3/B1c/codex-task.md -Raw -Encoding UTF8 | codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C <仓库根> -o dispatch/M3/B1c/codex.md -
   ```
   把 P0/P1 改到 0；若只能跑短版，用 `codex-task-short.md`（同参数），但**必须**另跑一次完整版才算过。
2. 复核图纸级门：
   `py -m codist.drawing check --stage list dispatch/M3/B1c/DRW-0013.candidate.md --root <根> --no-strict` → 期望 exit 0。
3. **先补实现，再走 full**：8 条 `E_AC_UNREACHABLE` 要求先落
   `tests/test_code_capability_trace.py`、`test_prd_revision_impact.py`、`test_evaluate.py`、
   `test_req_atomicity.py`、`test_req_architecture_fit.py`、`test_hidden_requirements.py`、
   `test_blind_extraction.py`、`test_arch_novice.py` 与 `src/codist/evaluate.py`（B5 的 T01–T06）。
   这与 B1a 的顺序问题同型：B1a 当年也是等 B2a 落了 `codist.flow` 才转 0。**不要**为了注册放宽 strict。
4. 应用候选：把 `dispatch/M3/B1c/DRW-0013.candidate.md` 整份复制为 `drawings/DRW-0013.md`（含围栏，机器块一字不改）。
5. 在机器块加 `confirmation`：`by` 用 `operator`，或 `supervisor` + 非空 `capability_ref`；`at` 用实际签名时间；
   `drawing_hash` 用 `8af71ea82cd50cd44cef6addc0688154eb4b3658d404a6c71e0654c587e8e3de`（签名不进 hash）。
6. 复跑 `py -m codist.drawing check --stage full drawings/DRW-0013.md --root <根>` → 期望 exit 0；
   随后按现有注册链落 `drawing.validated`。
7. 复跑 `py -m codist.drawing audit DRW-0013 --root <根> --json` → 期望 `findings: []`。
8. 干跑文件已按首次注册门写好：`dispatch/DRW-0013/dry-run.md`（`rev1` + `8af71ea8`，缺口 1–8 有处置）。

## 7 遗留与提示

- **codex 未过（§5）**：这是本报告唯一的未完成验收项；注册前必须补跑并把 P0/P1 改到 0。
- **`handover` 收归 4 个已注册图持有的共享模块**（`checklist` 原属 DRW-0003、`prd_revision` 原属 DRW-0002/0003、
  `prd_duplicates` 原属 DRW-0007、`arch_review` 原属 DRW-0010）。这些图都已收口（M1/M2），本图按 B1b 的
  同一做法用 `handover[]` 显式收归；若督导认为其中某个模块应由别的图继续持有，请在注册前让操作员复核。
  本图**没有**碰 `drawing`/`drawing_codes`，所以不会抢 B4（DRW-0012）的写权。
- **评审门的落点是 M3 临时形态**：PRD 注册口接线与 `E_REVIEW_*` 专用码顺延到 M4（owner supervisor，due M4）；
  M4 接线时同一批 validator 直接复用，记录容器换成 `review.jsonl`。
- **`evaluate` 的退出码**：0 = 出报告（有差距也是 0），2 = 输入记录/产物根不合法，3 = 用法或内部错。
  不要把它当门禁；门禁是 `checklist.check`。
- 图纸 8 条 AC 全为 command 型，这是 PRD rev17 的实际形态；没有 manual AC 需要人工步骤。
