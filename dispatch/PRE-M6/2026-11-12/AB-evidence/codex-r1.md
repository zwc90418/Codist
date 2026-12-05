结论：**发现 2 项 P2、1 项 P3；未发现 P0/P1。** 正常入口没有把新判据误用到 `@1–@6`；主要问题是中文紧邻 case 编号时误判，以及新增测试未覆盖总入口漏调。以下是只读审查与静态推演，未运行测试套件、未改文件或提交。

**① 版本门控与正例**

- 门控正确：red 调用在 [drawing_checks.py:270](/F:/codist/src/codist/drawing_checks.py:270) 检查 `resolved >= 7`；wiring、case 分别在第 1605、1724 行调用 `_needs_v7`，其定义 [第 545 行](/F:/codist/src/codist/drawing_checks.py:545) 同样要求版本 ≥7。
- 未发现有效版本 `<7` 时 emit 六个新码的生产路径。显式传 `as_if_version=7` 会覆盖旧 schema，这是已有接口语义；正常 audit 在 [drawing_audit.py:58](/F:/codist/src/codist/drawing_audit.py:58) 将旧图最多抬到 `@5`，不会意外升级到 `@7`。
- [_clean_at7_block:119](/F:/codist/tests/test_m5b_checks.py:119) 的两步都是 green；两条负例分别使用 `--bad`、`--value bad`，都有合法码。其认领的 AC-01 是 command 型，因此不会触发新增 case 覆盖检查。
- 只读扫描五组夹具得到 **25 份 @7 图纸、66 条 wiring**：全部补了 `E_CMD_NOT_PORTABLE`，没有不同 `to` 复用相同命令；没有 red 步，配套 PRD 没有 cases 型 AC。因此本轮六码不会误伤这些夹具，但它们也不能证明 red/cases 正例可通过。

**P2：case 正则的 Unicode 单词边界误伤中文点名，并漏报未知 case。**  
位置：[drawing_checks.py:1571](/F:/codist/src/codist/drawing_checks.py:1571)。

正则两端使用 `\b`，Python 的中文字符属于 Unicode 单词字符：

- 合法 `expect="退出 0；AC-149/c1通过"` 无法提取 `AC-149/c1`，随后错误地产生 `E_AC_CASE_UNPROVEN`。
- `expect="退出 0；AC-999/c9不存在"` 同样提取不到，反向检查不会产生 `E_STEP_CASE_UNKNOWN`。
- `证明AC-149/c1` 也会被开头的 `\b` 挡掉。

这属于文本识别问题，无需实现语义执行。建议采用明确的 ASCII 标识符边界，并补中文紧邻正反例；现有 PRD 的 [prd_checks.py:552](/F:/codist/src/codist/prd_checks.py:552) 已使用这种边界。

**② “形式正确、语义空”的范围**

三种情况均能通过**对应的新检查**：

| 写法 | 当前检查实际证明什么 |
|---|---|
| `-m unittest tests.nonexistent`，expect 含断言词 | 命令和 expect 符合文本形态 |
| 填合法 `error_code`，命令实际不返回它 | 码属于 `DRAWING_CODES` |
| expect 点名 `AC-149/c1`，命令不执行 c1 | 本任务存在该 case 的点名 |

依据分别是 [drawing_checks.py:1821](/F:/codist/src/codist/drawing_checks.py:1821)、[第 1621 行](/F:/codist/src/codist/drawing_checks.py:1621)、[第 1733 行](/F:/codist/src/codist/drawing_checks.py:1733)。这不代表整图必然通过：例如不存在且没有创建声明的测试目标，还会被 `E_CREATED_COVERAGE` 拦截。

**这里不另报缺陷，也不要求本轮增加语义执行。** [drawing_codes.py:506](/F:/codist/src/codist/drawing_codes.py:506) 的 red、两种 wiring error、case coverage fix，以及 [DRAWING-CODES.md:374](/F:/codist/docs/DRAWING-CODES.md:374) 的对应文案，已经明确说明“只约束形式／不执行命令／只判 expect 点名”。其余两码是复用警告、归属校验，没有承诺执行证明。

**③ 14 条测试的回退敏感性**

**P2：wiring 与 case 测试绕过总入口，无法发现生产接入被删。**  
位置：[test_m5c_rules.py:845](/F:/codist/tests/test_m5c_rules.py:845)、[第 884 行](/F:/codist/tests/test_m5c_rules.py:884)。

两个 helper 直接调用检查函数。若只删除 [drawing_checks.py:146](/F:/codist/src/codist/drawing_checks.py:146) 和第 147 行的 `run_checks` 接入，**这 14 条测试全部仍会通过**，但正常校验将丢失五个新码。应分别增加经总入口触发 wiring、case 新码的负例断言。

逐条静态推演如下。“回退”指删除 red 调用，或将对应 wiring/case 检查函数变为空操作，保留可导入符号：

| 测试（省略 `test_`） | 行号 | 对应实现回退后 |
|---|---:|---|
| `red_cli_negative_rejected` | 894 | 红 |
| `red_unittest_with_assertion_accepted` | 912 | 仍绿 |
| `red_without_assertion_rejected` | 932 | 红 |
| `red_rule_is_v7_only` | 950 | 仍绿 |
| `wiring_negative_requires_error_code` | 964 | 红 |
| `wiring_negative_unknown_code_rejected` | 975 | 红 |
| `wiring_negative_reuse_warns_then_explanation_silences` | 994 | 红 |
| `wiring_negative_rule_is_v7_only` | 1041 | 仍绿 |
| `ac_case_unproven_rejected` | 1054 | 红 |
| `ac_case_named_by_step_accepted` | 1069 | 仍绿 |
| `step_cannot_name_other_task_case` | 1078 | 红 |
| `step_cannot_name_unknown_case` | 1094 | 红 |
| `manual_ac_is_skipped` | 1107 | 仍绿 |
| `ac_case_rule_is_v7_only` | 1127 | 仍绿 |

这些负例先过滤**精确新码**，再断言数量、path 或 message，确实不会因为其他 finding 偶然通过。正例和兼容性测试在移除实现后仍绿，本身符合其测试目的。

三个 `@6` 测试也有效：**只移除版本门控、保留检查逻辑**时，第 950、1041、1127 行各自都会变红。但 helper 总是显式传 `version`，没有锁住“从 schema 推导版本”的分支。

另一个覆盖限制：合法 wiring 码只出现在过滤复用警告的测试里，没有直接断言“不报 `E_WIRING_NEGATIVE_CODE_UNKNOWN`”。

**④ skill 正反例与 prose**

正例在 [SKILL.md:157](/F:/codist/skills/codist-flow/SKILL.md:157)：

- red 命令含 `-m unittest`，expect 含 `AssertionError`，退出码为 1，可以通过新 red 检查。
- 第 165 行明确假设 `EP-01.invoke` 为相应 unittest 入口；在此条件下，真实边点名及命令前缀匹配可以通过旧 `E_STEP_INTENT`。
- green 的 expect 含真实入口和“退出 0”，满足可观察 token。
- 两步只覆盖 c2；若任务还认领其他 case，仍需其他步骤点名。

反例在 [SKILL.md:171](/F:/codist/skills/codist-flow/SKILL.md:171)：

- 确实报 `E_STEP_RED_NOT_TEST`，path 为该步 `/run`。
- 同时因 expect 未点名真实调用边而报 `E_STEP_INTENT`。
- 若任务有未被其他步骤点名的 cases，才另报 `E_AC_CASE_UNPROVEN`。
- `/`、空格分隔及大小写不敏感的说明与实现一致；所写六个码名均正确。

**P3：教学 prose 把部分条件说得过强。**  
位置：[SKILL.md:140](/F:/codist/skills/codist-flow/SKILL.md:140)、[第 150 行](/F:/codist/skills/codist-flow/SKILL.md:150)、[第 176 行](/F:/codist/skills/codist-flow/SKILL.md:176)。

- “写法不对直接拒”应说明复用仅为 warning，不阻断。
- “每步 expect 要点名 case”应改为“每个 case 至少被本任务一步点名”。
- “认领 cases 型 AC 就同时报未证明”应补充“且没有其他步骤覆盖”；反向未知 case 的说明也应注明 manual 整条跳过。