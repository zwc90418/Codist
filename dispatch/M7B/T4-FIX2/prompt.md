# M7B T4-FIX2 派工单（定向收尾 + 有界复审 + 提交）

你接手的是 M7B T4 的第二轮修复。上一轮 T4-FIX1 已完成原 r2 的 6 P1 + 4 P2 修复，但 4 轮自审后 r4 仍余 **P0=0 P1=8 P2=3 P3=1**，因此**未提交**。本轮只做定向收尾并提交。

## 0. 现状（施工前先自己确认，不要凭本节断言）

- `HEAD = e672b80`；T4 全部改动仍在工作树（`git status` 可见）。
- 已读材料：`dispatch/M7B/T4-FIX1/report.md`（上一轮逐条修法与回归位置）、`dispatch/M7B/T4-FIX1/review/codex-r4.md`（本轮 11 条）、`dispatch/M7B/T4/review/codex-r2.md`（原始 11 条）、`docs/M7B-IMPACT-ALIGNMENT-DESIGN.md` §T4 与 §2.3。
- 上一轮实跑：定向 130 测试全绿；全量 `Ran 3442 tests`，**唯一失败** `tests.test_s12fix2_write_isolation.test_m6_check_adds_no_prd_resigned_to_copy_ledger`（原因：`arch/ARCH-0001.md` 仍把 `alignment.py` 标 `planned`，实仓 M6 收口报 `E_ARCH_MODULE_UNMAPPED`）。

## 1. 本轮必须闭环的 11 项（全部有可复现反例，逐条给回归测试）

按 `codex-r4.md` 编号：

| 编号 | 位置 | 要求 |
|---|---|---|
| F1 | `alignment.py:95-96` | 旧图模块表外的**无法解析模块名**不得回退构造 `src/codist/{m}.py` 当退役目标；区分「旧文档给了具体文件」与「只有无法解析的模块名」，后者不构成清账证据 |
| F2 | `alignment.py:98` | 末段无 `.` 不等于目录：具体文件 `bin/worker` 不得让 `absent_file("bin/worker/unused")` 命中 |
| Q1 | `alignment.py:98` | 显式目录前缀要同时接受规范化后的**目录本身**与边界内后代（`src/codist/pkg` 与 `src/codist/pkg/...`） |
| F3 | `alignment.py:45` | 普通任务收缩 `req_refs`/`ac_refs` 时，被撤出的**仍有效**认领必须有候选 `align` 承接或可核验的退役依据；无人接手不得算「有新工作」 |
| F4 | `alignment.py:154` | 相邻修订的 align 任务表按 ID 全量对比：从 `prev_sub` 剔除消失或已非 `align` 的 task_id，消失后原样重建视为新工作、不得继承旧受理 |
| F5 | `alignment.py:101` | 旧侧已有具体符号/字面量/文件目标证据时，退役谓词必须绑定该**具体目标**，不能只绑定所在文件（同文件里任意不存在的名字不得替另一项义务作证） |
| F6 | `drawing_prd.py:109-118` | 先确定最近的前图，再对该图决定「用可信 pin」「走既定回退」「拒绝证明」，不得先按 pin 过滤事件再选版本 |
| F7 | `alignment.py:181-196` | 只释放有**已对齐图归属证据**的模块；无任何图能解释的锥内独立模块（`cone_m - al_m`）不得随最后一张图清零 |
| F8 | `closure.py:916,921` | `actual_exit` 先要求非布尔整数（`isinstance(x, int) and not isinstance(x, bool)`）再与 `expect_exit` 比较，`False` 不得冒充 `0` |
| Q3 | `tests/test_alignment_flow.py:1603` | 当前头后继回归：同一候选**带一个实质新增 align**、仅改 `revision`，成对断言「当前 revision 拒 / 当前头+1 放行」 |

每条要有能在修复前失败、修复后通过的用例；用例名写进回执。

## 2. 明确不采纳项（1 条）

- **Q2（`arch_impact.py:1296-1297,1337` 的 O(E×R) 事件重扫 / 预加载历史）**：判为 `rejected-overengineering`，本轮**不做**。理由：
  1. 没有任何实测耗时证据；当前账本约 300 条事件、锥内图版本个位数，单次判门是毫秒级，属开发期可接受；
  2. 按「先建索引 + 按需加载」重写事件选取会改动 `arch_impact.py` 的核心加载路径（1510/1567 行），风险大于收益，且无真实反例；
  3. 已记入 `report.md` 的 `rejected-overengineering` 段并留 owner/到期：M7B 收口后若出现可测延迟再评估。
- 若复审再次把 Q2 报为 P1/P2，**可以引用本节拒绝**，但要在回执里记下评审员的原话与你的裁定依据。

## 3. 规模规则（硬约束，`arch check` 是唯一判据）

- 零余量/低余量文件：`alignment.py` **≤ 340**（现 339）、`impact_points.py` **≤ 400**（现 398）、`arch_impact.py` **≤ 1567**、`closure.py` **≤ 1440**。
- 新增行必须靠删除错误回退（F1 的默认路径猜测、F2 的目录猜测）、合并分支来腾出；**不允许**改 `arch/ratchet.json`、`arch/ratchet-baselines/**` 抬上限。
- 若确实需要空间，按设计 §2.3 把**整块纯辅助**（例如退役谓词的路径/目标匹配）搬进有余量的模块（`declarations.py` 现 362/400、`drawing_prd.py` 343/400），行为不变、**既有测试一字不改**，再加调用。
- 回执给「改前/改后行数」两列；`python -m codist.arch check arch/ARCH-0001.md` 必须 0 退出。

## 4. 自审规则（本轮的 pass 定义被收紧，必须照做）

1. 用 `codex exec -m gpt-6.2-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/M7B/T4-FIX2/review/codex-rN.md -`，提示从 stdin 传入；**15 分钟超时**，超时杀进程并改用 `gpt-6.2-sol` 重发，不允许无限等待。
2. **评审提示词必须有界**：只内联①本轮 11 项的「修法 + 改动 hunk」、②`git diff HEAD -- <写集>` 的相关片段、③行数对照表。**不要内联全量源码**（上一轮 110–180KB 的提示词导致评审发散、每轮都重新深审全文件）。整份提示词控制在 40KB 以内。
3. 评审提示词里写明约束：本轮只判定这 11 项是否闭环、是否引入回归；**新发现必须附可复现输入（夹具/调用序列），且只计入 P2 advisory，不阻断本轮**；advisory 必须在回执里逐条列出。
4. **pass 判据**：`P0=0` 且 11 项的 `P1=0`。最多 2 轮；第 2 轮仍不满足就如实报告残留，**不许**自己宣布 pass、不许改判据。
5. 允许引用第 2 节驳回 Q2；其他任何驳回都必须给权威依据（已注册 PRD/设计条款原文 + 真实反例）。

## 5. 测试与已知红

- 定向：`tests.test_alignment_flow`、`tests.test_impact_cone`、`tests.test_arch_impact_gate`、`tests.test_arch_unblock`、`tests.test_milestone_hold`、`tests.test_drawing_amend`、`tests.test_layers`、`tests.test_code_capability_trace` → 必须全绿。
- 全量：`python -m unittest discover -s tests -t .`（`Ran 3442 tests` 量级）。**允许且仅允许** `tests.test_s12fix2_write_isolation.test_m6_check_adds_no_prd_resigned_to_copy_ledger` 因 `alignment.py` 仍 `planned` 而红；必须贴出汇总行并证明没有第二个失败。**不许**为让它变绿而改测试、改 `arch/**` 或改 `closure` 的实仓判定。
- 不许跑任何会写 `prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**` 的命令。

## 6. 写集与禁区

可写：`src/codist/alignment.py`、`impact_points.py`、`arch_impact.py`、`closure.py`、`drawing_prd.py`、`declarations.py`、`drawing.py`、`drawing_schema.py`、`docs/DRAWING-CODES.md`、`tests/test_alignment_flow.py`、`tests/test_impact_cone.py`、`tests/test_code_capability_trace.py`、`docs/capability-baseline.json`（仅在新增公开码/CLI 时）、`dispatch/M7B/T4-FIX2/**`。

禁区（零修改）：`prd/**`、`arch/**`（含 `arch/ratchet.json`、`arch/impacts/**`）、`drawings/**`、`ledger/**`、`reviews/**`、`docs/TODO.md`、`drawings/DRW-0016.md`、`dispatch/M7B/OPS-LOG.md`、其他 `dispatch/**`。

> `docs/TODO.md` 与 `drawings/DRW-0016.md` 有他人未提交改动，绝对不要 `git add` 它们。

## 7. 提交

达到第 4 节 pass 判据后**必须提交**（这是本轮与上一轮的差别）：

- 只 `git add` 写集内实际改动文件 + `dispatch/M7B/T4-FIX2/**`；逐文件确认，不用 `git add -A`。
- 单个提交，信息：`M7B T4：对齐/退役/收口门禁收口（astra rN P0=0 P1=0；定向全绿）`，正文列 11 项闭环 + `rejected-overengineering: Q2`。
- 提交后 `git log -1 --stat` 贴进回执；`git status` 必须显示只剩他人文件（`docs/TODO.md`、`drawings/DRW-0016.md` 等）与未跟踪的旧 `dispatch/**`。

## 8. 回执 `dispatch/M7B/T4-FIX2/report.md`（先评审落盘再写）

必须包含：STATUS（`pass` / `partial`，`partial` 要写清残留）；11 项逐条「修法 + 回归用例名 + 证据命令退出码」；Q2 驳回记录；自审逐轮表（轮次/模型/任务文件/评审文件/计数/结论）；门禁命令与结果表（含 `arch check`、定向、全量汇总行、唯一已知红说明）；行数改前/改后对照；提交哈希；未决项。

## 9. 硬约束

- 不新增模块（六个模块已定），不改 PRD/ARCH/图纸/账本/评审目录。
- 不做与这 11 项无关的重构、不改格式、不动无关注释。
- 遇到必须越界才能修的情况：停下来在回执写「卡在哪个对象哪条规则」，不要自行扩权。
- 结论先行、中文、表格不超过两屏。
