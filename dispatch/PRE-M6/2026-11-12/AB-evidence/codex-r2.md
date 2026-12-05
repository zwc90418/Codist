结论：**P0＝0，P1＝0，P2＝0。r1 两个 P2 均已修复；原 P3 已修正，未发现新增 P3。** 以下为只读代码审查与静态推演，未运行测试、未修改文件或提交。

**① 两个 P2 的修复证据**

- **中文紧邻 case 点名：已修复。** [drawing_checks.py:1573](/F:/codist/src/codist/drawing_checks.py:1573) 改用标识符 lookaround，中文不会阻断匹配。[test_m5c_rules.py:1106](/F:/codist/tests/test_m5c_rules.py:1106) 用 `证明AC-149/c1`、`AC-149/c2通过` 覆盖两个 case，并断言过滤后的 `E_AC_CASE_UNPROVEN` 为空；随后用 `AC-149/c9不存在` 断言恰有一个 `E_STEP_CASE_UNKNOWN`。恢复原来的 `\b` 会使这两部分断言失败。
- **测试绕过总入口：已修复。** [test_m5c_rules.py:1194](/F:/codist/tests/test_m5c_rules.py:1194) 直接调用 `run_checks`，分别断言 `E_WIRING_NO_NEGATIVE_CODE` 和 `E_AC_CASE_UNPROVEN` 存在。删除 [drawing_checks.py:146](/F:/codist/src/codist/drawing_checks.py:146) 的 wiring 调用或紧接的 case 调用，对应断言就会失败。

**② 修复未引入新的 P0/P1/P2**

正则行为静态推演：

| 输入 | 结果 |
|---|---|
| `证明AC-149/c1`、`AC-149/c2通过` | 完整提取合法点名 |
| `AC-149x`、`AC-149x/c1` | 不匹配；数字后必须接规定分隔符 |
| `XAC-149/c1` | 不匹配；前置 `X` 被 lookbehind 拦住 |
| `AC-149/c10` | 完整提取 `c10`，不会截成 `c1`；回退到 `c1` 时，后面的 `0` 会被 lookahead 拦住 |

`c10` 是否存在随后按完整 case ID 校验；不存在就报未知 case。上述 ASCII 反例目前没有新增测试锁定，但实现行为正确。

总入口测试**不会因其他 finding 噪音而偶然通过**：它检查两个精确码；生产代码中，这两个码的发出位置分别只有 [drawing_checks.py:1620](/F:/codist/src/codist/drawing_checks.py:1620) 和 [drawing_checks.py:1760](/F:/codist/src/codist/drawing_checks.py:1760)。夹具虽不完整、会产生其他 finding，也无法替代这两个码。

合法 wiring 码测试 [test_m5c_rules.py:1070](/F:/codist/tests/test_m5c_rules.py:1070) 使用 helper 默认的 `E_CMD_NOT_PORTABLE`，逐一断言缺码、未知码、复用警告均为空，补上了 r1 指出的正例覆盖缺口。

三条 schema 推导断言也有效：

| 断言位置 | 不传 `version` 的检查 | 门控移除后的结果 |
|---|---|---|
| [test_m5c_rules.py:965](/F:/codist/tests/test_m5c_rules.py:965) | `check_steps`，schema 为 `@6` | CLI red 触发新码，`assertNotIn` 失败 |
| [test_m5c_rules.py:1061](/F:/codist/tests/test_m5c_rules.py:1061) | wiring 缺码，schema 为 `@6` | findings 非空，断言失败 |
| [test_m5c_rules.py:1184](/F:/codist/tests/test_m5c_rules.py:1184) | case 未点名，schema 为 `@6` | findings 非空，断言失败 |

准确地说，它们锁住了“省略参数时，`@6` 不应用新规则”。它们单独不能区分正确推导出 `6` 与错误返回 `None` 后跳过；当前版本解析与门控实现正确，未发现实际缺陷。

**③ skill 正反例与判据一致**

[SKILL.md:140](/F:/codist/skills/codist-flow/SKILL.md:140) 已明确复用只警告、每个 case 至少由本任务一步点名，以及 manual 整条跳过。

[正例:159](/F:/codist/skills/codist-flow/SKILL.md:159) 在文中声明的入口条件下，满足测试命令、断言、非零 red 退出码与真实边匹配；两步覆盖 `c2`。若任务还认领其他 case，仍须由其他步骤覆盖。

[反例说明:177](/F:/codist/skills/codist-flow/SKILL.md:177) 正确触发 `E_STEP_RED_NOT_TEST`，并已将未证明 case 的报错限定为“没有其他步骤覆盖”。**未发现新增 P3。**

**④ 除已修项外，其他 P0/P1/P2：无。** 此结论限于本轮 PRE-M6 A+B 复审范围。