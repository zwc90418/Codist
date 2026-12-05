# B1c 报告：DRW-0013「M3 治理与评审判据」候选

> **B1c-fix 注（2026-11-05）**：本文件 §6 的注册步骤已被
> `dispatch/M3/B1c-fix/report.md` 取代。正式命令一律 **strict**（不再使用
> `--no-strict`）；旧 `drawing_hash = 81a2e28f…` 与“严格门只剩 8 条
> `E_AC_UNREACHABLE`”是 B5a 之前的历史状态，已废止。当前候选 hash 与注册步骤以
> `dispatch/M3/B1c-fix/report.md` 为准。

- 轮次：B1c（只做 DRW-0013 候选；不改 `drawings/**`，不写账本、不写 Git）。
- 时间：2026-11-05（Asia/Shanghai）。
- 产物：本报告 + `DRW-0013.candidate.md` + `codex-task.md` / `codex-task-short.md` +
  `dispatch/DRW-0013/dry-run.md`。**`codex.md` 未产出**（配额阻断，见 §5）。

## 1 结论（先行）

**候选完成；图纸级自检通过（`--no-strict` exit 0 / pass），严格门只剩 8 条
`E_AC_UNREACHABLE`——八个测试文件与 `src/codist/evaluate.py` 是 B5 的实现内容，不是图纸缺陷。
本会话拿不到 codex 评审（上游配额 403），P0/P1 状态未知，注册前必须补跑（命令见 §6）。**

- 候选：`dispatch/M3/B1c/DRW-0013.candidate.md`（`codist/drawing@6`，DRW-0013 rev1，M3，
  PRD-0001 rev17，ARCH-0001 rev3 pin）。
- `drawing_hash = 81a2e28f1b184e96f99e4b5e4750465a13201b305f2c475545be88c6b4a17d6a`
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
| 接线 | 20 条 wiring，正/负例齐全；负例走语义夹具（坏能力图 / 命中图 / 缺输入根 / 坏评审记录），不再用 `--bogus` 充数 |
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

### 2.2 codex 未评审时的两轮独立复核

REQ-44 的干跑交给了一个没有出图上下文的只读复核者（子代理），它逐任务核了“建什么 / 落哪个文件 /
哪条命令证明”，给出 8 条缺口；第二个只读对抗复核者再对着现有实现（`drawing.py` / `drawing_selfproof.py` /
`entry_authority.py` / `prd_revision.py` / `checklist.py`）核，给出 2 条 P0、3 条 P1、5 条 P2。
两轮共 13 条，全部处置（细节见 `dispatch/DRW-0013/dry-run.md` §2–§3）：

1. W-01…W-07 的 negative 是用法错，证明不了接线；
2. T02 的 `impact_report` / `scan_impact` 是新符号还是扩 `changed_refs` 没写；
3. T02 的 C-02 在“命中图”夹具上不可能 exit 0；
4. T04 的坏记录路径不存在（声明 `bad/`，命令写父目录）；
5. “注册被拒”的证据落在非门禁的 `evaluate` 上；
6. 能力基线与真实码表/子命令没有对账，`inventory` 来源没写；
7. 同图内多任务共写一个模块的写权口径没写；
8. T07 缺人类可读 `.md` 与独立评审收据路径；
9. **P0**：AC-85 要求四类变化进 `changed_refs`，与图里“`changed_refs` 一字不动”互斥 → 改成“扩到七类、既有三类判据不变”；
10. **P1**：阻断门放在 domain 的 `checklist` 会读账本、破 `forbidden_edges` → 编排移到 service 的 `prd_revision#review_gate`，domain 只留纯函数；
11. **P1**：棘轮“本图入口的开关必须被认领”会自指到 EP-03…EP-06 → 注册口只判 infrastructure 登记，“未认领的新码/开关”归仓库级测试；
12. **P1**：`blind_extraction.at` “早于注册”与 rev17 已注册矛盾 → 判据限定在未注册版本，rev17 的记录是回溯证据；
13. **P0 质疑（已驳回）**：干跑文件没有任务声明会报 `E_DRY_RUN_MISSING` → `_check_dry_run` 只判文件存在/是这一稿/缺口有处置；已用临时根探针复跑，`findings: []`。

5 条 P2（ARCH 模块子集、`capability_ref` 锚点、M3 收口、fixtures 归属、expected 闭集）逐条核过，
都不成立或已被 `check` 覆盖；逐条核对结果见 dry-run §3.1。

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

### 3.1 派工验收对照

| 派工要求 | 证据 |
|---|---|
| scope 覆盖 REQ-63/66/68/78/79/80/81/89，AC 按 PRD 实际 | 机器块 `scope` + 8 个任务的 `traces`；`check_traces` 全绿（strict 只剩 AC 可达性） |
| 每个任务 deliverables(req_refs)、expected(machine 绑 run/manual)、must_not、steps、done_when.evidence、touches、traces | 结构自检：7 个任务的 machine `run` 全部是本任务真实 `steps[].run.id`，且全在 `done_when.evidence` 里；`drawing_task` 零 finding |
| 入口 `codist.evaluate` / `prd_revision scan` / 测试类步骤 | EP-01…EP-06；`E_STEP_CMD_UNRESOLVED` 零 finding；`e2e` 与 `invoke` 逐字同签名 |
| wiring 正/负例 | 19 条，全部带 `e2e` 与 `negative`；负例是语义夹具（坏能力图/命中图/缺输入根/坏评审记录） |
| `@6` + ARCH pin + 模块/层 ⊆ ARCH rev3 | `arch{ARCH-0001,3,42e3bd4f…}`；5 个模块与 2 层都在 ARCH rev3；`drawing_arch_pin` 零 finding |
| `confirmation` 不写 | 机器块无 `confirmation`；full 报 `E_CONFIRMATION_MISSING`（预期） |
| codex 只读评审到无 P0/P1 | **未完成**：配额 403（§5）；注册前必须补跑 |

## 4 边界与工作区

`git status --short`（本会话结束前）：

```
 M dispatch/DRW-0013/dry-run.md
 M dispatch/M3/B1c/DRW-0013.candidate.md
 M dispatch/M3/B1c/report.md
```

- 督导会话在 08:1x 把当时的 B1c 产物提交为 `6f7d3ab`（“M3 B1c 候选（blocked：codex 配额耗尽 + 待 B5a）”）。
  之后本会话又按独立复核的 8 条处置改了候选（T01 拆两层判据、wiring 负例改语义夹具、T02/T04/T05/T06/T07
  的缺口），所以这三份文件相对 `6f7d3ab` 是 modified。**没有**新写 Git。
- 只写了 `dispatch/M3/B1c/**` 与 `dispatch/DRW-0013/dry-run.md`。
- `drawings/`、`prd/`、`reqdiscuss/`、`arch/`、`ledger/` **无任何改动**；`git status --short -- drawings prd reqdiscuss arch ledger` 为空。
- 没有写账本、没有改 `OWNERS.json`、没有改 `drawings/**`。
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
2. 复核图纸级门（B1c-fix 后正式命令，strict）：
   `py -m codist.drawing check --stage list dispatch/M3/B1c/DRW-0013.candidate.md --root <根>` → 期望 exit 0。
3. **先补实现，再走 full**：B5a 已落 `src/codist/evaluate.py` 与八个测试文件，strict 门现在
   exit 0；若从旧快照复跑仍见 8 条 `E_AC_UNREACHABLE`，说明缺的是 B5a 产物，不是放宽 strict 的理由。
4. 应用候选：把 `dispatch/M3/B1c/DRW-0013.candidate.md` 整份复制为 `drawings/DRW-0013.md`（含围栏，机器块一字不改）。
5. 在机器块加 `confirmation`：`by` 用 `operator`，或 `supervisor` + 非空 `capability_ref`；`at` 用实际签名时间；
   `drawing_hash` 以 `dispatch/M3/B1c-fix/report.md` 的当前值为准（该报告记完整值与前 8 位），
   旧 `81a2e28f…` 已废止。
6. 复跑 `py -m codist.drawing check --stage full drawings/DRW-0013.md --root <根>` → 期望 exit 0；
   随后按现有注册链落 `drawing.validated`。
7. 复跑 `py -m codist.drawing audit DRW-0013 --root <根> --json` → 期望 `findings: []`。
8. 干跑文件已按首次注册门写好：`dispatch/DRW-0013/dry-run.md`（`rev1` + 当前 `1c0887e6`，缺口 1–22 有处置）。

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
