**P0: 0, P1: 1, P2: 1。CONCLUSION: fail。**

r3 指定的两处实现已修复，但只读判据仍漏掉已有写入口，且回归测试未覆盖任务描述中的完整组合。本次仅静态审查与文件哈希比对；未修改文件、未操作 Git、未运行测试套件。

**P1 — 第 2 项：已有写操作仍被判为只读。**

位置：[closure_model.py:429](/F:/codist/src/codist/closure_model.py:429)。判定只匹配固定 token 和少数模块，以下命令最终返回 `None`：

- `{python} -m codist.review_placeholder wake tests/fixtures/impact/lower-bound-bad/arch/ARCH-0001.md --at 2026-11-14T00:00:00Z`  
  CLI 在 [review_placeholder.py:484](/F:/codist/src/codist/review_placeholder.py:484) 接受 `wake`，第 539 行调用它；[第 460 行](/F:/codist/src/codist/review_placeholder.py:460) 调用 `note.post`，后者在 [note.py:213](/F:/codist/src/codist/note.py:213) 写入 inbox。`wake` 未被覆盖。
- `{python} -m codist.sources baseline --wr`，统一入口 `-m codist sources baseline --wr` 同样受影响。  
  [sources.py:262](/F:/codist/src/codist/sources.py:262) 使用默认允许缩写的 argparse，第 268 行声明 `--write`，因此 `--wr` 会使 `args.write=True`；写路径见 [sources.py:217](/F:/codist/src/codist/sources.py:217)。判定器只认完整的 `--write`。
- `{python} -m codist.drawing check drawings/DRW-0001.md --stage list --sta=full`，统一入口同样受影响。  
  [drawing.py:1792](/F:/codist/src/codist/drawing.py:1792) 的 argparse 接受 `--sta=full`，最终阶段为 `full`；判定器忽略它，仍保留 `list`。
- `{python} -m codist.dsh_bridge new --title audit --prompt-file dispatch/DRW-0016/T01/prompt.md --workspace demo`  
  [dsh_bridge.py:340](/F:/codist/src/codist/dsh_bridge.py:340) 定义该入口，第 372–374 行创建会话并发送提示；当前判定没有覆盖这个有副作用的入口。需要有效环境配置才能实际执行。

**级别理由：**与 r3 的 P1 同类：仓库已有、CLI 可接受的写操作没有被只读契约真正拦住。

**最小修法：**补齐上述模块/动作；对已支持 CLI 的参数采用一致的解析语义，包括缩写和最终值，或明确拒绝无法可靠判定的形式。为这些反例补充错误码、路径及操作点名断言。

用户列出的完整拼写 `impact record`、`flow dispatch`、`sources baseline --write`、`drawing amend` 均会被 token 集拦截。当前 `claims` CLI 只有 `check/init`，没有 `merge`；未找到 `codist.review` CLI，不能把 `review waive` 当作已存在入口的覆盖证据。

**P2 — 第 1 项：实现修复通过，但回归覆盖不完整。**

按 [closure_model.py:437](/F:/codist/src/codist/closure_model.py:437) 的归一化及后续分支静态推导：

| 命令形式 | 模块入口 / 统一入口 |
|---|---|
| `--stage list --stage=full` | 均拒绝 |
| `--stage=full --stage list` | 均通过 |
| `--stage list` | 均通过 |
| `arch rebuild` | 均拒绝，并点名 `缺 --dry-run` |
| `arch rebuild --dry-run` | 均通过 |

但 [test_m5b_checks.py:1918](/F:/codist/tests/test_m5b_checks.py:1918) 实际只覆盖空格形式重复 stage、单独 `--stage=full`、模块入口的 arch rebuild 等，**没有**混合形式重复参数、最后值为 list、统一 drawing/arch 入口，以及单独 stage list 正例。拒绝循环确实断言了 `E_AC_UNVERIFIABLE`、准确路径和“只读”，但没有断言 `缺 --dry-run`。

**级别理由：**实现具备指定行为，缺的是关键边界回归检查，不能用“五个方法通过”证明这些组合已受测。  
**最小修法：**在现有方法内补齐上述矩阵，并对 arch 拒绝消息断言 `缺 --dry-run`。

**第 3 项 — PASS：生产调用链共用一份判据。**

[prd.py:82](/F:/codist/src/codist/prd.py:82) → [prd_checks.py:278](/F:/codist/src/codist/prd_checks.py:278) → 第 357 行 `check_cases_contract` → [prd_schema.py:198](/F:/codist/src/codist/prd_schema.py:198)。调用发生在 list/full 分流返回之前；未见 AC-141 的测试专用旁路或存量豁免。

**第 4 项 — PASS（当前断言）；逐字未改无法证明。**

八个既有类仍在。[CasesContract:1094](/F:/codist/tests/test_audit_fixes.py:1094) 的五个测试与 [CasesExecution:1280](/F:/codist/tests/test_audit_fixes.py:1280) 的八个测试仍检查退出码、错误路径、未执行事实、setup 阻断、执行顺序及确定性收据，未见当前断言空化。

没有施工前源码快照，且本轮禁止 Git，**无法证明只追加 import/末尾新类，也无法证明方法体逐字未改**。此外，共用 `sample_block()` 的适配确实会改变既有测试输入。

**第 5 项 — PASS：已知红适配仍有具体约束。**

[测试适配](/F:/codist/tests/test_contract_e2e.py:378) 将 block 限定为 `E_AC_UNVERIFIABLE` 和三类已知政策消息；其他相关测试要求 exit 2、manual 缺项，锁测试还排除 `E_LEDGER_BUSY`。不是任意非零即通过，但没有逐项冻结全部 109 条错误。

核对文件中未见生效的 `skip`/`expectedFailure`。[support.py:34](/F:/codist/tests/support.py:34) 只修改深拷贝并重算摘要；[黄金向量](/F:/codist/tests/test_prd_sample.py:28) 仍使用 `compliant=False`。

**第 6 项 — PASS：不可移植夹具描述与代码一致。**

[build_case.py:17](/F:/codist/tests/fixtures/audit/cases-nonportable/build_case.py:17) 在运行时拼接盘符、冒号、反斜杠；落盘源码没有该完整机器路径。README 明确其只提供反例形状；`CasesContract.c4` 自行构造同类反例，并断言 `E_CMD_NOT_PORTABLE` 和准确路径。

**第 7 项 — PASS：当前证据文件匹配。**

[gates.log:16](/F:/codist/dispatch/DRW-0016/T01/run/gates.log:16) 的 `01f–10f` **全部与实算 SHA-256 一致**，03 完整输出的 hash 也一致。

- [05:75](/F:/codist/dispatch/DRW-0016/T01/run/05-unittest-all.out:75)：`Ran 2592 tests in 401.506s`，第 77 行 `OK`。
- 03 恰好是完整输出前 40 行，包含 `E_AC_UNVERIFIABLE`；日志记录 exit 2，其余九项记录 exit 0。
- 08 为零字节，匹配空内容 SHA-256。
- 完整输出支持 109 条错误、48 个 AC；manual 90 条、command 19 条，与 `propose.md` 的 30/18 个 AC 口径一致。AC-43 建议迁 cases，AC-06/66 保留具体切段判据。

这些核对证明当前文件与记录一致；不能独立证明历史退出码或日志从未被改写。

**CONCLUSION: fail**