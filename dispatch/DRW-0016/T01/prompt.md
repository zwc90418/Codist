# DRW-0016 / T01（rev4）：AC-141 的 command/manual 边界落地，其余三条证据保持绿

你是本仓施工 worker。工作区 `F:\codist`（Windows，Python 3.12，只用标准库）。
本轮**只做 T01 rev4 的剩余差量**：把 AC-141 的 `ManualPolicy` 做实、把这条判据接进活的校验面、
跑绿四条步骤证据。不碰 PRD/ARCH/图纸/账本/评审记录，不 Git。

## 先说清楚现在是什么状态（都是我刚跑出来的，可复跑）

`drawings/DRW-0016.md` rev4 的 T01 有 4 条步骤证据（C-02…C-05）。其中三条**已经绿了**：

| 证据 | 命令 | 现状 |
|---|---|---|
| C-02 | `py -m codist.drawing check tests/fixtures/audit/cases-static/DRW-0001.md --stage list` | `pass`，exit 0 |
| C-03 | `py -m unittest tests.test_audit_fixes.CasesContract` | `Ran 5 tests OK`，exit 0 |
| C-04 | `py -m unittest tests.test_audit_fixes.CasesExecution` | `Ran 8 tests OK`，exit 0 |
| C-05 | `py -m unittest tests.test_m5b_checks.ManualPolicy` | **红**：`Ran 1 test FAILED (errors=1)`——类不存在 |

也就是说：AC-139 / AC-140 的交付（`closure._run_cases`、`closure_model` 的 cases 判定、
`prd_checks._check_cases`、`drawing_selfproof.check_cases_static`）在上一轮已实现并有真断言；
**本轮真正缺的是 AC-141**：

- `tests/test_m5b_checks.py` 有 8 个既有类（StepIntent…Legacy），**没有 `ManualPolicy`**。
- `src/codist/` 里搜不到 manual 边界的实现：没有「一条命令承载两个判据」的拒绝，
  也没有 `why` / `judge` / `due` 三个字段的校验。
- 判据来源：`prd/PRD-0001.md` 的 **REQ-115 最后一句**（"一条验收不得用单条命令承载两个判据；
  command 只承载单条只读判据；manual 只用于机器判不了且写明为什么判不了、谁判、何时判的条目"）
  与 **AC-141 c1…c5**；交付物形状见 `drawings/DRW-0016.md` 的 D-02 / D-03 / D-08。
- **旧文件是历史，不要信**：`dispatch/DRW-0016/T01/{prompt.md,result.md,receipt.md}` 是 11-08
  （PRD rev28 时代）那一轮的，早于 rev4；`result.md` 里"已完成"的说法不代表 rev4 的 C-05。

## 要做的事（按顺序，只有这些）

1. **`closure_model` 增加 manual/command 边界判定**（`declarations.authority_of` 里的
   `closure_model#case_and_manual_policy`）：纯判定、不读盘。规则恰好是 AC-141 c1…c5：
   - 一条 `command` 若同时承载「合法通过」与「非法拒绝」两个判据 → 拒，并点名是哪条；
   - `manual` 缺 `why`（为什么机器判不了）→ 拒；
   - `manual` 缺 `judge`（谁判）或 `due`（何时/到期）→ 拒；
   - 只承载单条只读判据的 `command` → 通过；
   - `why/judge/due` 齐全且合法的 `manual` → 通过。
   字段名就用 `why` / `judge` / `due`（与 D-02 一致），放进 `verify` 对象的可选字段，
   不要新造一套中文键名。
2. **接进活的校验面**：在 `prd_schema` 提供 `check_cases_contract`（或把 `prd_checks` 的
   cases/manual 判定收拢到它），并让 `py -m codist.prd check prd/PRD-0001.md` **真的走这条判定**。
   **禁止**只在测试里调用、默认门禁不判——那是假绿，评审会打 P1。
3. **`tests/test_m5b_checks.py` 新增 `class ManualPolicy(unittest.TestCase)`**，逐字实现 AC-141
   `cases[*].cmd` 点名的 5 个方法（方法名必须完全一致，验收按名字解析）：
   - `test_two_criteria_rejected`
   - `test_missing_why_rejected`
   - `test_missing_judge_or_due_rejected`
   - `test_single_readonly_command_accepted`
   - `test_complete_manual_accepted`
   写法照同文件既有类的风格：构造 PRD 块/verify 字典 → 调判定 → 断言码与点名内容。
   **不改既有 8 个类**的任何断言。
4. **回归**：C-02/C-03/C-04 必须仍然绿；`tests.test_audit_fixes.CasesContract` 与
   `CasesExecution` 的断言不许改弱、不许 skip。
5. **`tests/fixtures/audit/cases-nonportable/`**（rev4 `declarations.created` 声明的目录）：
   目前不存在。用最小可行方式落盘并让它有用途；**注意**仓库对 `tests/` 有可移植性扫描，
   不要为满足声明把带盘符/绝对路径的文件真写进 `tests/`——如果这样做会撞别的门禁，
   就放一个说明文件（写明"反例在运行时用字符串拼接构造，落盘文件本身必须可移植"），
   并在 `report.md` 里写清理由。
6. **不许改 PRD 来让门变绿**（见下面的「预期冲突」）。

## 预期冲突：prd check 会变红，这是要上报的发现，不是要你抹平的

REQ-115 要求 manual 必须写 why/judge/due，但**已注册的 PRD rev31 里 4 条 manual AC
（AC-40 / AC-43 / AC-46 / AC-47）只有 `steps`**，没有这三个字段。你把判定接进 `prd check` 之后，
对 `prd/PRD-0001.md` 跑一次就会红——这是**PRD 自身的契约缺口**，由督导在下一轮用 PRD 新 revision 修。

所以：

- **不要**改 `prd/`；**不要**给存量 AC 开豁免、降级成 warn、或写"legacy 列表"绕过——那等于把判据做假；
- 把 `py -m codist.prd check prd/PRD-0001.md` 的**原始输出**（前 40 行）贴进 `run/03-prd-check.out`，
  并在 `report.md` 的「已知冲突」一节点名是哪 4 条 AC、缺哪几个字段；
- 在 `propose.md` 里给出**最小 PRD 补丁**：4 条 AC 各自建议的 `why` / `judge` / `due` 值（照 AC 原文写，别编需求）。

## 硬规矩（违反任一条本轮作废）

1. **只能在范围内写**：`src/codist/`、`tests/`、`dispatch/DRW-0016/T01/`。
   不碰 `prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`、`docs/`、`dispatch/` 其它目录。
2. **不 Git**：不 `git add`、不 `git commit`、不 reset/checkout/clean。
3. **不伪造证据**：不编造命令输出、不手改账本/REGISTRY/图纸机器块、不把没跑的测试写成已跑。
4. **报告只能在评审产物落盘后写**：`codex-r*.md` 存在且被报告引用前，只能写
   `blocked.md`（首行 `STATUS: blocked`）；**不要提前创建 `report.md`**。
   `report.md` 首行 `STATUS: done`，逐份引用评审文件路径，P0/P1/P2 计数必须与落盘文件逐字对得上。
5. **`gates.log` 只许命令/工具追加**：每条非 `ANNOTATION` 行带 `out=run/<seq>-<slug>.out` 与
   64 位 sha256；人工补记必须带 `ANNOTATION` 且**不写精确时刻**；旧行不得改写。
6. **验收不可删**：不许删步骤/删 case/把 red 改成 green/改弱断言来凑绿；卡住写 `blocked.md`。
7. **不外溢**：不新建 `docs/blocked.md`（本仓已有别的约定），卡住写在 `dispatch/DRW-0016/T01/blocked.md`。

## 要读的文件

- `drawings/DRW-0016.md`（T01 的 steps / deliverables / `declarations.authority_of` / `created`）。
- `prd/PRD-0001.md` 的 REQ-115、REQ-116、AC-139 / AC-140 / AC-141（机器块，别改）。
- `src/codist/closure_model.py`（cases 判定，`_items`/`setup` 附近）、`src/codist/prd_checks.py`
  （`_check_verify` 的 manual 分支、`_check_cases`）、`src/codist/prd_schema.py`、
  `src/codist/drawing_selfproof.py:602` `check_cases_static`、`src/codist/closure.py:493` `_run_cases`。
- `tests/test_m5b_checks.py`（既有 8 个类的风格）、`tests/test_audit_fixes.py`（`CasesContract`/
  `CasesExecution` 的写法可抄）。
- `skills/codist-flow/SKILL.md` §「验收要写成正反两例」。

## 证据（每条都要 `> run/NN-*.out 2>&1`，按硬规矩 5 追加到 `gates.log`）

```bat
set PYTHONPATH=src
set PYTHONIOENCODING=utf-8
py -m unittest tests.test_m5b_checks.ManualPolicy -v            > run/01-manual-policy.out 2>&1
py -m unittest tests.test_audit_fixes.CasesContract tests.test_audit_fixes.CasesExecution -v > run/02-cases.out 2>&1
py -m codist.prd check prd/PRD-0001.md                          > run/03-prd-check.out 2>&1
py -m codist.drawing check tests/fixtures/audit/cases-static/DRW-0001.md --stage list > run/04-cases-static.out 2>&1
py -m unittest discover -s tests -t .                           > run/05-unittest-all.out 2>&1
py -m codist.drawing check drawings/DRW-0016.md --stage list    > run/06-drawing.out 2>&1
py -m codist.plan --check                                       > run/07-plan.out 2>&1
py -m codist.claims check                                       > run/08-claims.out 2>&1
py -m codist.drawing registry rebuild --check                   > run/09-registry.out 2>&1
py -m codist.review_debt check                                  > run/10-review-debt.out 2>&1
```

判定口径：01/02/04/05/06/07/08/09/10 必须 exit 0（05 的尾巴是 `OK`，用例数应在 2586–2592 之间）；
**03 预期非 0**，按上面「预期冲突」处理，不算本轮失败。

## 自评审（必须；评审未落盘不得写 done）

写 `dispatch/DRW-0016/T01/review-task-r1.md`：让评审者只读审查——①AC-141 五条是否逐条真判
（不是把断言写成"调用没抛错"）；②判定是否真的接进了 `prd check`（而不是只在测试里用）；
③有没有给存量 PRD 开豁免/降级；④既有 8 个类与 C-03/C-04 断言有没有被改弱；
⑤`cases-nonportable` 的处理是否诚实。**要求评审者不要跑测试套件。**

```bat
Get-Content dispatch/DRW-0016/T01/review-task-r1.md -Raw -Encoding UTF8 | codex exec --skip-git-repo-check -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/DRW-0016/T01/codex-r1.md -
```

P0/P1/P2 修完再复审（`codex-r2.md`、`codex-r3.md`…），直到 **没有 P0/P1/P2**（P3 记录即可）。
每次复审前把当轮要验的点写成 `review-task-rN.md`。

## 回执

- `dispatch/DRW-0016/T01/receipt.md`：逐条改动 → `file:line` → 依据（REQ/AC/D-0x）；
  每条证据命令的退出码与原始输出文件名；`ManualPolicy` 五个方法名与各自断言；没碰的目录；没 Git。
- `dispatch/DRW-0016/T01/report.md`（首行 `STATUS: done`）：结论、改了什么、证据表、
  全量套件 `Ran/OK`、评审计数（r1/r2/…与各自 P0/P1/P2）、**已知冲突**（PRD rev31 的 4 条 manual AC）、
  没做/留给督导的事。
- 收尾时（`report.md` 写完之后）给督导发一条消息：
  `py scripts/send_session.py --session-id session-5e9d7bf4-5488-4182-b7fd-4454d82028e6 --text "DRW-0016/T01 done: dispatch/DRW-0016/T01/report.md"`
  这条只是通知，**报告文件才是验收依据**。
