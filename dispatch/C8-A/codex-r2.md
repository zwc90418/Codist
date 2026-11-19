## P1-1：同一行里，用于判定的 `time.time()` 仍能消耗永久时间戳例外

- 证据：只读内存复现中，`ledger_store.py` 的顶层 `uuid7` 函数体为 `enabled = time.time() > 0; stamp = date.today()`。同一行登记一条永久例外和一条 `due=21` 例外，rev21 的 `arch_clock.check` 返回 `[]`。进一步只保留 `enabled = time.time() > 0` 和永久条目，仍返回 `[]`。见 `src/codist/arch_clock.py:97`、`src/codist/arch_clock.py:110`。
- 为什么是问题：排序确实把匹配三元组的调用分给永久条目，但三元组看不到调用结果被拿去写时间戳还是做比较。嵌套函数、方法和 lambda 的函数名为空，会拒绝永久例外，这是收紧。`ast.unparse` 会消除空白差异，`tz=timezone.utc` 则会改变 AST 并触发拒绝。漏判发生在**调用文本完全没变、用途已经改变**时。
- 最小改法：给四个永久位置各绑定已核准的赋值目标和右侧表达式 AST，只允许函数体内匹配该语句的调用消耗永久条目。把上述同一行反例加入回归测试。

## P1-2：第二次读取钉住的 PRD 失败，会让注册门漏审 `REQ-94`

- 证据：未注册版本先在 `src/codist/arch_register.py:76` 核对 registry、当前正文哈希和已有快照。`@2` 门只求值一次 `scope`，但层或模块变化时会再次调用 `_prd_block`，并丢弃其错误。内存复现中，组件新增 `REQ-02` 且层有变化，第二次读取返回 `E_ARCH_REQ_UNREADABLE` 后，实际范围只剩 `["REQ-02"]`，诊断只有 `W_ARCH_SCOPE_UNRESOLVED`。见 `src/codist/review_record_gate.py:129`、`src/codist/arch_register.py:322`。
- 为什么是问题：若首次已核验的 PRD 含 `REQ-94`，而第二次只有工作正文暂时不可读，账本、registry 和快照仍有效，则只覆盖 `REQ-02` 的报告就能通过。空范围门不会触发。`check_report` 和 CLI 均按 severity 正确分流，阻塞错误是在生成 warning 时丢失的。见 `src/codist/review_checks.py:1773`、`src/codist/arch_register.py:244`。
- 最小改法：把首次核验得到的 PRD 机器块传给 `_review_scope`。只有成功核验且确实缺少 `REQ-94` 才发 warning。若保留二读，就用 `GateInputsUnreadable` 原样传出错误。ARCH 正文字节只读一次的不变量仍记录在 `src/codist/review_record_gate.py:90`，本处应对 PRD 复用同样的做法。

## P3-1：旧码还能显示原文，但已无法从码表解出历史修复提示

- 证据：历史收据仍有 `E_ARCH_RATCHET_OVERDUE`。`terminal_rows()` 只合并现行码表，展示端查不到该码时只打印收据自带的 `code/path/message`。见 `dispatch/C8-A/run/04-rev21-before.out:5`、`src/codist/drawing_codes.py:770`、`src/codist/drawing.py:1483`。
- 为什么是问题：旧收据仍可读，但按码查询原 `fix` 的能力已丢失。另外，现行 `W_ARCH_RATCHET_APPROVED` 仍提示“复核本轮审批及棘轮期限”，而规模门已忽略 `due`。见 `docs/DRAWING-CODES.md:107`。
- 最小改法：仅给历史展示保留旧码说明，并把现行 warning 的提示改为复核审批依据与行数上限。基线自改继续按 `docs/TODO.md:977` 单列：改前 `HEAD` 的 `arch_ratchet.py:31` 已读取候选基线，`arch_review.py:269` 已只比较 `actual > lines`。在期限内把源码与基线从 401 同改为 402，旧门同样放行。修复需要为基线指定独立权威，属于已登记的后续工作。

REVIEW: blocked