# DRW-0016 rev4 只读复审（r2）

你是只读评审者。只做静态复核，**不要运行测试套件**，不要修改任何文件。仓库 `F:\codist`，
工作树里是待注册的 rev4（`drawings/DRW-0016.md`，`revision: 4`，候选 `drawing_hash` 前 8 位
`17433b5f`）。

## 上一轮（r1）结论与已做的修复

r1 结论：P0 无、P1 无、3 项 P2。本轮只按 r1 的最小修法改这三项，未改其它语义：

1. **P2-1（T07 新旧权限合同冲突）**：r1 指出旧禁令「不得把评审命令写成会改制品/账本的路径」与
   新要求「督导经 `codist.review request/tick/argue/waive` 落账」不能同时满足。
   **修法**：把该条改成按**主体**限定——「不得让评审者改制品或账本：评审命令只写报告，账本写入只走
   督导经 codist.review 的授权路径」；并新增一条「不得让 worker 绕过 propose/argue 直接写账本，也不得让
   request/tick/argue/waive 不经督导经 codist.review 按同一能力表落账」。T07 `must_not` 仍为 5 条。
2. **P2-2（W-08 负例声明超出证据）**：r1 指出 W-08 的 `negative_case` 扩了「一条 command 承载两判据」，
   但 e2e/negative 没有对应断言。
   **修法**：保留 W-08 的新目标符号 `closure_model#case_and_manual_policy`，把 `negative_case` 恢复为原来的
   收据模型语义（case 期望退出码不符写不出失败条目）；command/manual 五形态只由 T01 C-05 承担。
3. **P2-3（静态边界披露缺失）**：r1 指出干跑记录声称「已在 §5 与收据残留写明」但 §5 没有该说明。
   **修法**：§5 新增「静态检查的边界」一条：`drawing check` 只做文件级覆盖；C-05 的类级目标
   `tests.test_m5b_checks.ManualPolicy` 在 `--stage list` pass 不证明 `ManualPolicy` 存在；
   `ReviewRecord` 目前只到 c1…c4，C-01 类级命令退 0 不证明 c5/c6 已执行；施工验收必须核对实际方法与逐 case 收据。
   干跑记录第 11 行的完成式陈述改成「§5 已写明；注册收据与施工轮的逐 case 收据随后据实记录」。
   干跑绑定已更新到当前候选 hash `17433b5f`。

## 请回答

1. **三项 P2 是否真的关闭？** 逐项给文件:行，确认没有引入新的自相矛盾。
2. **T07 的 5 条 `must_not` 是否同时满足 PRD-0001 rev31 REQ-127 的主体边界**（评审者只读、worker 只
   propose/argue、request/tick/argue/waive 由督导经 `codist.review` 按同一能力表落账）？有没有把
   「评审命令不许写账本」误读成「督导也不能写账本」？
3. **W-08 的 `negative_case` 与 e2e/negative 现在是否一致**？`closure_model#case_and_manual_policy`
   这个符号改名后，W-08 的 `to`、T01 `authority_of`、D-02/D-03 shape 是否一致、没有悬空？
4. **§5 的静态边界说明是否准确、是否与 `E_CREATED_COVERAGE` 的类级豁免一致**（`drawing_checks.py`
   的 `method is None` 分支）？有没有把「已知边界」写成「已证明」？
5. **三项修复有没有破坏 r1 已确认的 14 项落点**：pin/12 个 prerequisites、scope 23 条 + T01 AC-141、
   D-08 不使用 `created`、C-01 删除与 C-05、T02 c1…c6、T08 的「同一输入快照」限定、§5 的 DRW-0019 去向？
6. **是否还有会在 `amend`（`_full_findings` / `strict`）阶段被静态拒的项**？只做静态推理。

## 输出

按 P0 / P1 / P2 / P3 列 findings；每条给文件:行、为什么、最小修法。P0/P1/P2 之外不要展开长文。
若某项无 finding，用一行「无」带过。不要运行测试套件，不要改文件。
