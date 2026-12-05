P0=0 P1=0 P2=2

[P2] 判据2：TODO 末表仍残留“已关闭 26 条”。
  依据：[docs/TODO.md:179](/F:/codist/docs/TODO.md:179)；实际相对 HEAD 新增勾选 **25 条**，静态计数为 **31 未勾选／69 已勾选**；[todo-triage.md:6](/F:/codist/dispatch/PRE-M4/todo-triage.md:6) 已正确写成 25／29／2。
  处置：“26”应为“25”；**不阻塞**，未造成额外误勾选。

[P2] 判据2：两条“不做”的追溯编号写错。
  依据：[docs/TODO.md:177](/F:/codist/docs/TODO.md:177)、[apply-todo.py:249](/F:/codist/dispatch/PRE-M4/tools/apply-todo.py:249) 写 `#33/#59`；实际为 [todo-triage.md:33](/F:/codist/dispatch/PRE-M4/todo-triage.md:33) 的 **#23** 和第 43 行的 **#33**，表内没有 #59。
  处置：两处编号应为 `#23/#33`；**不阻塞**，两条实际状态均为“不做”。

判据1：关闭证据无 P0/P1/P2。25 条逐项核对如下，编号沿用 triage；“通过”指证据可读取核对，不代表本轮运行了测试。

- **#1 REQ-37：通过。** [test_prd_revision.py:721](/F:/codist/tests/test_prd_revision.py:721) 的 `NewRevisionPinsLatestTest` 实有 **8** 用例，覆盖历史 revision、旧 PRD 拒绝和最新 PRD 放行。
- **#2 七条新码：通过。** [codes.py:61](/F:/codist/src/codist/codes.py:61) 与 [drawing_codes.py:151](/F:/codist/src/codist/drawing_codes.py:151) 起的对应定义均存在；两份 `test_*codes_have_fix.py` 有逐码检查。
- **#3 六块实现：通过。** glossary、字段互指与词表、关系层、干跑门、baseline、里程碑起止状态均有对应实现；证据在 `prd_checks.py:218`、`checklist.py:37`、`drawing_relations.py`、`drawing_schema.py:34`、`docs/plan.milestones.json`，所列测试模块均存在。
- **#4 DRW-0001 重出：通过。** [DRW-0001.md:185](/F:/codist/drawings/DRW-0001.md:185) 为 `@6/rev28`，REGISTRY 与账本 seq154 一致。
- **#5 里程碑划分：通过。** `docs/plan.milestones.json` 有 M1–M6、90 条需求归属；账本有 17 条确认事件。命令复核限制见判据2。
- **#7 REQ-40：通过。** [test_skip_resume.py:61](/F:/codist/tests/test_skip_resume.py:61) 起有 **5 类／31 用例**，覆盖跳过、复活、改指、授权与跨图依赖。
- **#8 五码与预算码：通过。** [drawing_codes.py:299](/F:/codist/src/codist/drawing_codes.py:299) 起五个码全部存在；[flow_model.py:33](/F:/codist/src/codist/flow_model.py:33) 包含 `BLOCK_AMEND_BUDGET`。
- **#9 drawing amend：通过。** [test_drawing_amend.py:45](/F:/codist/tests/test_drawing_amend.py:45) 起实有 **4 类／20 用例**；`drawing amend --help` 实跑 exit 0。
- **#10 PRD 版本回溯：通过。** [test_prd_revision.py:727](/F:/codist/tests/test_prd_revision.py:727) 起的正反例与关闭描述相符；`prd_revision scan --help` exit 0。
- **#11 REQ-36：通过。** [test_multi_drawing.py:32](/F:/codist/tests/test_multi_drawing.py:32) 的跨图依赖、86 行的跨图环、129 行的排序测试均存在。
- **#16 进度报告认领：通过。** `DRW-0001.md:293、3024` 有 `plan_model` 声明与移交；[DRW-0004.md:179](/F:/codist/drawings/DRW-0004.md:179) 有实际 plan 入口，323 行有检查命令。
- **#32 切段透明需求：通过。** [PRD-0001.md:675](/F:/codist/prd/PRD-0001.md:675) 的 REQ-47 与 1841 行 AC-63 已认领；验收指向真实 `tests.test_ledger_read`。
- **#35 历史读取面需求：通过。** 同一 REQ-47／AC-63；[test_ledger_read.py:18](/F:/codist/tests/test_ledger_read.py:18) 明确断言轮转前后消费者结果一致。
- **#36 recovered 发起者：通过。** [PRD-0001.md:686](/F:/codist/prd/PRD-0001.md:686) 明确 validator、幂等键及角色限制；`test_ledger_recover.py:264` 起有能力正反例。
- **#37 环境谓词：通过。** [checklist.py:212](/F:/codist/src/codist/checklist.py:212) 已实现；`test_contract_checklist.py:258` 有安装／未安装两态断言。
- **#38 空段轮转语义：通过。** [PRD-0001.md:708](/F:/codist/prd/PRD-0001.md:708) 的 REQ-50 与 1868 行 AC-66 已明确认领该语义；该项关闭的是需求缺口。
- **#40 import 迁移口径：通过。** [PRD-0001.md:719](/F:/codist/prd/PRD-0001.md:719) 的 REQ-51／AC-67 已明确 `import_only` 边界。
- **#41 import_only 判定器：通过。** [scope_drift.py:232](/F:/codist/src/codist/scope_drift.py:232) 为实际检查入口；`test_scope_drift.py:58、61` 分别断言纯 import 放行、实现行拒绝。
- **#44 claims 条款级：通过。** 正式 JSON 实读 **1129 条、738 clause／391 section、schema @2**；`claims check --strict` 实跑 exit 0；[A2/report.md:15](/F:/codist/dispatch/M3/A2/report.md:15) 的数字及第 113 行正式检查记录一致，测试实有 47 条。
- **#48 REQ-74：通过。** [test_drawing_reopen.py:142](/F:/codist/tests/test_drawing_reopen.py:142) 验证重开解除冻结；361、376、425 行起覆盖任务种类、已受理内容与模块回收；[DRAWING-CODES.md:239](/F:/codist/docs/DRAWING-CODES.md:239) 已登记三码。
- **#49 --help 弱证据：通过。** [DRW-0004.md:136](/F:/codist/drawings/DRW-0004.md:136) 的 EP-01 已是实际 `drawing check --stage list` 命令。
- **#51 错误码映射：通过。** [M2-EXECUTABILITY-DESIGN.md:423](/F:/codist/docs/M2-EXECUTABILITY-DESIGN.md:423) 的映射与 `entry_authority.py:19、157` 对应。
- **#52 CLI 家族：通过。** [test_entry_relabel.py:345](/F:/codist/tests/test_entry_relabel.py:345) 有家族正反例；[DRAWING-CODES.md:173](/F:/codist/docs/DRAWING-CODES.md:173) 已明确家族判据，225 行 fix 同步。
- **#53 家族边界重复项：通过。** 同 #52；`dispatch/M3/A6a/report.md` 与 `A6a-fix/report.md` 均存在，后者记录显式模块家族修正。
- **#54 REQ-74／弱证据重复项：通过。** 同 #48／#49；[A3/report.md:15](/F:/codist/dispatch/M3/A3/report.md:15) 起记录实现、测试及候选，正式注册另由账本 seq151 证明。

上一轮 P1 已修正：[TODO.md:90](/F:/codist/docs/TODO.md:90) 保持未勾选，[triage:49](/F:/codist/dispatch/PRE-M4/todo-triage.md:49) 的 #39 为“仍开／M4”；[drawing_task.py:277](/F:/codist/src/codist/drawing_task.py:277) 确实只检查 run 存在及 evidence 关联，没有内容断言检查。

判据2：除上述两处 P2，指定数字一致。

- 静态扫描 `tests/**/*.py` 的 `^\s*def test_`：**1808**。
- JSONL 实读 **165 条**；[ledger/current.jsonl:164](/F:/codist/ledger/current.jsonl:164) 和第 165 行均为 `milestone.closed M3`。
- `milestones.confirmed` 共 **17 条**；最新 [seq85](/F:/codist/ledger/current.jsonl:85)：plan rev6／`prd_rev=16`。
- [plan.milestones.json:59](/F:/codist/docs/plan.milestones.json:59) 已钉 rev17。
- 图版本及 hash 在正文、REGISTRY、账本一致：0001 rev28／seq154；0002 rev25／seq157；0003 rev16／seq158；0004 rev5／seq151。
- [交接文档:45](/F:/codist/docs/HANDOFF_TWO_MACHINES.md:45) 的 §0 与第 57、58 行表格均为 165／1808；第 64 行保留 149／1270 历史快照。
- TODO 第 8 行与 triage 第 73 行均明确 1808 的静态计数口径。

`plan --check` **本轮未能复现 exit 0**：真实 Python 3.12.9 执行时，在 [plan.py:57](/F:/codist/src/codist/plan.py:57) 获取 `ledger/.lock` 被只读权限拒绝。补充只读调用 `render(derive(root))`，与 `docs/PROGRESS.md` 比较结果为 **True**；历史 exit 0 记录存在于 [B6/report.md:44](/F:/codist/dispatch/M3/B6/report.md:44)。此为评审环境限制，不计作仓库缺陷。

判据3：无 P0/P1/P2。

依据：[design-notes.md:10](/F:/codist/dispatch/PRE-M4/design-notes.md:10) 明确夹具方案是 M4 首轮工作，29 行为未来验收；43 行为 G-2“不接”的决定；58、64 行将 G-1 留待 M4+、需要时再升契约。未声称已修改实现。[设计文档:377](/F:/codist/docs/M2-EXECUTABILITY-DESIGN.md:377) 第 7 条明确“设计件：未完成”，第 13 条仅摘要并指向 design-notes。

判据4：无 P0/P1/P2。

依据：开始及结束 `git status --porcelain` 均仅列三份允许文档和 `dispatch/PRE-M4/`；`git diff --stat` 为 **3 文件、107 增／52 删**，暂存区差异为空。逐份 diff 和 HEAD 原文比对确认：

- 实际新增关闭的 **25 条**均保留原正文，仅换勾选并追加关闭说明。
- [apply-todo.py:23](/F:/codist/dispatch/PRE-M4/tools/apply-todo.py:23) 仅替换勾选标记；`replace_once` 用于当前状态段和欠账表，没有删除这些历史条目。
- 交接旧数字保留并标历史快照。
- 设计文档 §8 之外逐字一致；§8 只给第 7 条追加状态、末尾新增第 13 条，未重排列表。

判据5：无 P0/P1/P2。

依据：对题列 **19 个正向路径**逐一执行 `Path.is_file()`，全部为 True；另外必备的 `dispatch.md`、`prompt.md`、`tools/apply-todo.py` 也全部存在。`reviews/DRW-0004.rev5.md` 为 **False**；[prompt.md:45](/F:/codist/dispatch/PRE-M4/prompt.md:45)、TODO 第 167 行、triage 第 64 行均明确说明“不存在”，证据已改指真实 A3 报告，没有伪造路径。

上一轮其余三项修正均确认：测试数 **8／20** 已同步至 TODO、triage、脚本；交接表 DRW-0004 rev5 为 **`@5`**；prompt 已补不存在路径的说明。

结论：**可交付；两项 P2 均不阻塞。** 本轮未修改文件，未写 Git／账本，未运行全量测试或 closure。