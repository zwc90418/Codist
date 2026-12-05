# DRW-0019 rev4 只读自评审（第 2 轮）

第 1 轮评审（`dispatch/DRW-0019/rev4/codex-r1.md`）结论是 **fail，P0 0 / P1 1 / P2 1**。
本轮请**只读复审** rev2 候选是否把这两条修掉，并顺带回归六条判据；仍然：不改文件、
不跑测试套件、不跑 `drawing check`/`amend`。

工作区：`F:\codist`。评审对象：`drawings/DRW-0019.md`（rev4 候选，`--stage list` 已
pass）。rev3 备份：`dispatch/DRW-0019/rev4/tmp/DRW-0019.rev3.md`。第 1 轮原文：
`dispatch/DRW-0019/rev4/codex-r1.md`；缺口提议：`dispatch/DRW-0019/rev4/propose.md`。

## 第 1 轮的 P1 与修法（请核对是否真的修掉）

P1 原文：W-06 把规则块过期绑到 `E_CONFIRMATION_STALE`、W-08 把 skill 漂移绑到
`E_TRACE_UNKNOWN`，两者“已登记不等于语义匹配”，要求补领域码或提 repair、不能把近似码
当已解决。

rev4 候选的修法：

1. W-06 改成 `codist.rules check --root tests/fixtures/rules/missing-version` →
   `E_FIELD_MISSING`：负例输入是“规则块缺 version/digest”，码的字面语义就是缺必填字段。
   STALE（版本不一致）面不再由 CLI 负例冒充，留给 C-02 的规则块测试。
2. W-08 改成 `E_STEP_CMD_UNRESOLVED`：负例输入是“skill 引用了工具不支持的
   `{python} -m codist.X`”，码的字面语义就是“命令解析不到”。
3. 新增 `dispatch/DRW-0019/rev4/propose.md`：`propose(repair)` 要求在码表登记
   `E_RULE_STALE` / `E_SKILL_DRIFT` / `E_PROGRESS_STALE`，并写清“登记前不把近似码当
   已解决的负例合同”。
4. 正文 §4.2 / §6.2 / §7 与机器块同步改了；负例码种类从 7 变 6。

请判断：这两个码现在是否**字面成立**？propose 是否足以承接剩余缺口？还有没有别的负例
仍是“近似码”？

## 第 1 轮的 P2 与修法

P2 原文：`review run/tick --root` 的出处不完整，`--artifact` 相对仓库而非 root 的组合
语义没有依据，要求补可核对的参数与路径解析合同、写明由哪个任务实现/如何验证。

rev4 候选的修法：

1. 正文 §4.1 写死 `run`/`tick` 的合同（`--type` 取 REQ-127 闭集、`--artifact` 是仓库
   相对路径、`--root` 是配置/账本/报告的唯一读取基且缺省 `.`、artifact 不从 root 解析）。
2. T02 新增交付物 **D-06 `src/codist/review.py`**：明确 `run`/`tick` 由 T02 在
   DRW-0016 T07 的文件上按子命令区段增加，不改 T07 的 check/argue/waive；验证是
   C-07/C-08 与 W-03/W-04/W-05。
3. 正文 §7 改写：`--root` 不再宣称“从 review check 类推”，而是本图 D-06 的合同。

请判断：这条合同是否足以让施工者实现、让验收者复核？有没有与 DRW-0016 的既有声明冲突
（`codist.review` 的模块/命令归属）？

## 回归六条（同第 1 轮）

1. 入口是不是真实产品面（有没有编子命令/flag）。
2. 负例的码是否已登记、字面成立、能区分相邻边。
3. `e2e.covers` 是否逐条指对边、8/8 覆盖。
4. `file`/`manual` AC 有没有被硬挂 CLI。
5. `scope` / `milestone` / 任务 id / `traces` 的 AC·REQ 集合有没有被动。
6. 步骤里被删掉的旧 EP 还有没有残留引用；red 是否仍是测试 + `expect_exit≠0` +
   点名断言；AC-27/c1…c4、AC-28/c1…c4 是否被 T02 的 `expect` 点名（AC-73 是 command
   型，没有 case）。

## 输出格式

同第 1 轮（`VERDICT` + `P0/P1/P2/P3` 计数 + 分节 + 已核对项）。位置要给到文件 + §
或 JSON path。没有发现就写 0。
