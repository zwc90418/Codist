"""追加 OPS-LOG §51：T06 收口后的 M9 余量重算、ARCH rev41 与两处我自己犯的错。"""

import io
from pathlib import Path

PATH = Path(r"F:\codist\dispatch\M8\OPS-LOG.md")
text = PATH.read_text(encoding="utf-8")

SECTION = """
## 51. T06 收口后的 M9 余量重算 + ARCH rev41（2026-11-26 02:00–02:15）

### 51.1 T06 三笔提交与全量基线

- `d000c32` 代码（`supervisor_budget` 新增、`supervisor`/`supervisor_wake`/`worker_receipt`/`channel_adapter`/`process_tree` 改动、ARCH rev40、`dispatch/DRW-0025/T06`）
- `3c09c8d` 棘轮（基线 481、`FROZEN_BASELINE_DIGEST`、两处 472 字面量、`tests/support.py`、`dispatch/M9/T06-RATCHETS`）
- `7affde1` 账本 `task.completed DRW-0025/T06` seq 444
- 全量套件在**最终树**上：`3727 tests / skipped=3 / 1456.6s / OK`；13 门禁 ALL GREEN。
- `DRW-0025` 六任务 T01–T06 全部 completed。

### 51.2 用机器真相重算 M9 余量（把「gap 数」和「没实现的量」分开）

`closure check --milestone M9` → **91 gap**（T06 前 97）：`E_MILESTONE_NOT_READY` 58 / `E_AC_UNREACHABLE` 31 / `E_ARCH_RATCHET` 1 / `E_TEACHING_MISSING` 1。
把 M9 剩余 11 条需求的 AC `verify.cases[].cmd` 逐条抽出来查「测试方法是否存在」并实跑已存在的那些，得到两条硬结论：

1. **`E_AC_UNREACHABLE` 只有 8 个 AC**：AC-16、AC-195、AC-201、AC-203、AC-204、AC-205、AC-206、AC-207。
2. **REQ-170 / REQ-171 早在 M8C 就落地了**：AC-196 的 3 条、AC-197 的 5 条测试全部存在且 `Ran 8 tests OK`。
   `docs/plan.milestones.json` 把归属记在 M9，于是被算成「无图纸覆盖」（`E_MILESTONE_NOT_READY REQ-170/171`），
   但它们的 AC 是 reachable 的——这跟「没实现」是两件事。

**教训**：gap 计数把「没有图纸/任务覆盖」和「能力没做」混成一个数字，照 97 去排工期会高估三倍。
排期必须落到 AC case 级（真实施工量：`DRW-0026` 3 + `DRW-0028` 9 + `DRW-0029` 10 + `DRW-0030` 8 + `DRW-0027` ≈0 = 30 个 case）。

### 51.3 ARCH rev41：新增三个 planned 域模块（`DRW-0029` 的前件）

`DRW-0029` 要落判断接口、四禁区校验、未收敛阶梯，而 `supervisor.py`（396/400）与 `supervisor_budget.py`（396/400）都已顶格，
`supervisor_reconcile`/`supervisor_queue`/`supervisor_wake` 各有明确职责——只能新开名字。
rev41 只增 `supervisor_judge` / `supervisor_authority` / `supervisor_converge`（`component=supervisor`、`layer=domain`、`status=planned`），
M9 `target_state` 行模块清单 +3、「12 个规划模块」改「15 个」。**不命中四条 ARCH 禁区**（不是删/推翻 ADR、不是删层或既有层间边、不是增删 technology），
督导凭 `operator@2026-11-25:unattended-M9#ARCH41` 自签：`arch.registered seq=445`、`arch_hash=faddc8a8…`。

### 51.4 这一版我连翻两次，都是同一类错：把「上一次的产物」当成本次的输入

1. **impact 记录被 `E_IMPACT_PRD_FLOOR` 拦两次**：`arch_finish.py` 那套「先 record 再手改 `affected` 加宽」在本版必须先给 `--milestones M9`
   （diff 是段落级 `modules` 变化，工具要求点名受影响里程碑），否则 `record` 在写出之前就失败。
2. **`--defenses` 指向 `impact35-defenses.json`**：那份文本写的是 rev35 的「`supervisor`/`supervisor_config` planned→existing」，
   而 rev41 是「新增 planned 模块」，正文与版本不符。**这个复用从 rev36 一直到 rev40 都存在**——五条 impact 记录的 defense 段落
   讲的都是 rev35 的事。已为 rev41 单写 `dispatch/M9/impact41-defenses.json`（D-CH23），历史五条留痕不追改（那是账本式产物，
   改它等于改历史；要让复核看见，登记债务而不是静默修正）。
3. **`write_record` 撞名生成 `.r2.json` / `.r3.json`**：重录两次导致同一 `(PRD rev40, ARCH rev41)` 出现三份记录。
   已把 r3 的内容写回规范名、删掉 r2/r3——因为这三份都是我在两分钟内自己产生的中间态，不是独立证据；
   但**这个动作必须留痕**，所以写在这里（D-CH24）。

### 51.5 我自己的派工书错误：草稿写进 `drawings/` 会把门禁打红

`DRAW-M9B` 的共用规则原本写「每张图一份 `drawings/DRW-00NN.md`」。实际后果：`drawings/*.md` 一出现未注册的图纸，
`09-closure` 与 `12-review-debt` 立刻报 `E_REVIEW_DEBT_COVERAGE: 已注册图纸 DRW-0026 不在债务清单里`（D-CH25）。
正确做法是草稿先落 `dispatch/M9/DRAW-M9B/DRW-00NN.draft.md`，注册时（干跑 + `--stage full`）才移进 `drawings/`——
`DRW-0025` 当年就是这么走的。规则已改，`DRW-0026` 的草稿在施工轮结束后由督导移出。
"""

marker = "## 51."
if marker in text:
    raise SystemExit("section 51 already present")
PATH.write_text(text.rstrip("\n") + "\n" + SECTION, encoding="utf-8", newline="\n")
print("appended; new length", len(PATH.read_text(encoding="utf-8")))
