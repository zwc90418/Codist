# toolfix-b8 · 允许写集 bug（B17）+ 三个同批工具缺陷

本班职责：按 REQ-161 / AC-187 的既有口径修掉「允许写集」这条错门，并同批清掉 B15/B16/B14 三个已定性缺陷。
**不改需求、不改 AC、不改图纸、不写账本**。工作区当前有 T03 的未提交改动（`src/codist`、`tests`），那是别人正在评的
交付，**不要 commit、不要回退、不要格式化它们**；你只按下面清单改你该改的文件。

## 0. 环境

```powershell
cd F:\codist
$env:TEMP='F:\codist\.tmp'; $env:TMP='F:\codist\.tmp'
$env:PYTHONPATH='F:\codist\src'
```
`{python}` = `E:\python\python.exe -X utf8`（本机无 `py`）。

## 1. B17（主任务）：`codist.next preflight` 的允许写集 → 禁止写集

**设计原文（不得偏离）**

- REQ-161：「派工合同、沙箱及提交门**均不得设置允许写集**……`declared` 仅用于影响面评审，不作为允许写集拦截合法施工。」
- AC-187/c1：「新建模块、拆分业务代码或补测试夹具通过**禁止写集**核查，**不要求路径白名单**」，
  其验收用例 `tests.test_worker_entry.WorkerEntry.test_legitimate_workspace_edits_without_allowlist` 现在是绿的。

**现状（错）**：`src/codist/next.py:516` 把图纸 `declarations.created/modified` 当允许写集，`:574` 对越界路径报
`E_PREFLIGHT_WRITE_UNAUTHORIZED`（阻断）；`tests/test_next_preflight.py::test_preflight_blocks_write_outside_declarations`
把错行为锁死。

**要改成**

1. `contract` 模式：**只核禁止写集**。命中以下任一即阻断（错误码沿用/新增一个稳定码，写进 `codes.py` 与
   `tests/fixtures/emitted-codes.json`）：
   `ledger/**`、`**/REGISTRY.json`、`drawings/**`、`arch/ARCH-*`、`prd/PRD-*`、`reviews/**`、`OWNERS.json`、`.codist/agents.json`。
2. 写了 declared 之外的合法路径 → **warning 级**（新增 `W_PREFLIGHT_WRITE_UNDECLARED` 之类），列出路径供影响面评审，
   **不阻断**。
3. `order` 模式（`codist/repair-order@1` 的 `write`/`no_write`）：保持现状不动，但在函数 docstring 里注明
   「order 是显式修补单，不是派工合同的允许写集」，并把这条张力写进 `docs/TODO.md` 供后续裁定。
4. 重写 `test_preflight_blocks_write_outside_declarations`：拆成①「declared 外合法路径 → 通过 + warning」、
   ②「命中禁止写集 → 阻断」。**不许删用例**，只改方向。
5. `src/codist/supervisor_adhoc.py:122` 的同病一并修：`_write_scope` 不再当允许写集，改为禁止写集口径；
   「活跃图纸 + 当前任务授权」这些约束保持不变。
6. `docs/DISPATCH-TEMPLATE.md` 里「合同白名单」一句改成禁止写集口径（一行为限）。

## 2. B16：`drawing amend --apply` 事件顺序

`src/codist/drawing_rituals.py:185-191` 先 append `task.activated` 再 append `drawing.activated`，导致 amend 成功后
`_derive_snapshot(drawing_id, task_id=None).task_id is None`（图已激活、当前任务为空），下一次 amend 必撞
`E_SCOPE_FROZEN: apply requires the active, non-terminal task on the base`。两行对调即可。
**加用例**：amend 落地后 `supervisor_authority._derive_snapshot(...).task_id` 必须等于本次 task_id。

## 3. B15：`arch register` 后不写影响面记录

`arch register` 成功不会创建 `arch/impacts/<PRD>__<ARCH>.json`，于是当前对判 major + hold，下一次图纸 amend 被
`E_IMPACT_HOLD` + `E_ALIGNMENT_REQUIRED` 挡（本次真发生）。**做法二选一，倾向 A**：
A）`codist.doctor --preflight supervisor` 增一条检查：当前 (prd, arch) 对缺影响面记录 → 非零退出并给 fix 提示；
B）`arch register` 成功路径校验该文件存在，缺则非零退出。两种都要有用例。

## 3b. b9 遗留：图纸写入口的判门/入账时点

`toolfix-b9` 把 PRD 侧的「判门与入账同一锁内时点」修好了，但它自己报告：**图纸写入口（`src/codist/drawing.py`）
仍接收调用方时钟**，即图纸侧同类问题未闭合。要求：
- 图纸注册/amend 的写路径复用 `review_inputs` 的生效点解析与「锁内同一 moment」，
  使判门与 `drawing.validated` 的 `at` 出自同一时点；`--now` 只保留给只读重放。
- 反例（必须有用例）：`--now` 早于生效点、入账时点晚于生效点 → 拒。
- 如果实现上必须改 `drawing.py`（属主模块），**在报告里写清影响面与为何不可避开**；禁止顺手改无关分支。

## 4. B14：`tests/test_m10_dispatch_wiring` 49 子用例长期红

根因已定位：`tests/test_supervisor_wake.py:147` 的夹具**直写 bundle、不经 publish 记录**，撞上
`supervisor_bundle_state.check_round_consistency:356` 的 fail-closed 判据
（`E_REVIEW_RECORD_STALE / existing bundle unaccounted for by host admission state`）。
这条判据由未受理 WIP `93d35d70` 引入。**先判定谁对**：
- 若「直调派工允许先有 bundle 后有 admission」成立 → 判据放宽成「bundle 与已登记 admission 哈希不符才拒」；
- 若夹具违反正规流程 → 改夹具走 `_publish` 正规通道。
**不许为了绿而删断言**；在报告里写清选了哪条、为什么、有没有削弱半态拦截（给出被拦截的反例仍被拦的证据）。

## 5. 预算（棘轮硬约束，超了就是红）

| 文件 | 当前 | 上限 |
|---|---|---|
| `src/codist/next.py` | 637 | **637（净增 ≤0）** |
| `src/codist/supervisor_adhoc.py` | 400 | **400（净增 ≤0）** |
| `src/codist/ledger_shapes.py` | 604 | 605 |
| `src/codist/doctor.py` | 1380 | 1380（净增 ≤0） |
| `src/codist/drawing_rituals.py` | 228 | 400 |
| `src/codist/supervisor_bundle_state.py` | 399 | 400 |
| `tests/*` | — | 无 |

不许压成一行多语句、不许删解释性注释来凑额度；额度不够就回来 `propose`。

## 6. 禁令

不碰 `ledger/**`、`**/REGISTRY.json`、`drawings/**`、`arch/ARCH-*`、`prd/**`、`reviews/**`、`OWNERS.json`、
`.codist/agents.json`；不 commit、不 stash、不 checkout；不改 T03 那 11 个文件的任何一行。
测试里需要账本一律用临时根（`tempfile`）造，真实账本零写入。

## 7. 验收（证据落 `run/toolfix-b8/`）

| # | 命令 | 判据 |
|---|---|---|
| C-1 | `-m unittest tests.test_next_preflight` | 全绿，含重写后的两条（未声明通过+warning / 禁止写集阻断） |
| C-2 | `-m unittest tests.test_gate_decoupling tests.test_worker_entry` | 全绿 |
| C-3 | `-m unittest tests.test_m10_dispatch_wiring` | **从 49 红变全绿**（或给出为什么仍需保留红的实证） |
| C-4 | `-m unittest tests.test_m10_grant tests.test_drawing_reopen` | 全绿 |
| C-5 | amend 顺序新用例 | 绿（§2） |
| C-6 | `-m codist.arch check arch/ARCH-0001.md --root .` | exit 0 |
| C-7 | `-m codist.drawing check drawings/DRW-0056.md --stage full --root .` | pass |
| C-8 | `-m codist.doctor --preflight supervisor` | exit 0（含 §3 新检查的用例） |
| C-9 | `git diff --check -- src/codist tests docs` | exit 0 |
| C-10 | 行数表 | 满足 §5 |
| C-11 | `git status --porcelain` | 不含 §6 禁写集，也不含 T03 的 11 个文件 |

## 8. 报告（`dispatch/M10/toolfix-b8/report.md`，首行 `STATUS: done`）

逐条：改了什么（file:line）、为什么这么改（引用 REQ-161/AC-187 的原话片段）、B14 判定结论与反例证据、
行数表、C-1…C-11 结果、未做/待裁定项。
