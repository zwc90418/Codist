## P2-1　#6 把两个文件读取入口搬进了 service

`drawing_audit.test_target_resolver` 直接枚举目录、检查包文件并读取源码来判断 `load_tests`。`drawing_audit.read_document` 直接读取图纸字节。两者都在本次 diff 中从 CLI 搬入 service，并且 `drawing check` 和 `drawing audit` 都会使用。ARCH §3 将 service 定义为经 IO 读取的编排层，rev21 给新模块归层也消不掉这两处直接读取。[目标解析器](F:/codist/src/codist/drawing_audit.py:157) · [源码读取](F:/codist/src/codist/drawing_audit.py:263) · [图纸读取](F:/codist/src/codist/drawing_audit.py:269) · [层规则](F:/codist/arch/ARCH-0001.md:337)

**最小改法**：把目录枚举、包文件探测和文件读取放到 IO，由 service 消费事实并保留现有 finding。CLI 继续直接重导出原入口。`drawing_inputs.py` 已有 390 行，修复时须守住 `<400`。`drawing_prd` 的 PRD 快照直读在 HEAD 已存在，本轮新搬入的是 AC 判定。`drawing_inputs` 会消费解析器返回的 findings 来丢弃无效输入，未发现它新增业务 finding。

## P3-1　`drawing` 丢了原先可导入的项目符号

与 HEAD 对照，`from codist.drawing import parse_document` 现在会触发 `ImportError`。同样消失的还有 `TargetFile`、`TargetResolver`、`strings`、`unreachable_acs`。未找到仓内消费者，故按 Python 导入兼容性问题列 P3。`CheckModule` 和各 CLI 子命令均保留。[现有导入区](F:/codist/src/codist/drawing.py:27)

**最小改法**：从各自权威模块直接重导出这五个项目符号，用 `is` 断言锁定兼容面。

**`known_codes` 调用点**

生产路径全部传入同一个 `KNOWN_REJECT_CODES`，共 275 个码。注册校验从 `drawing.py:198` 进入 `run_checks`。体检从 `drawing.py:1347` 进入 `audit_drawing`，经 `drawing_audit.py:323` 的 `audit_block`、`:126` 的 `run_checks`，到 `drawing_checks.py:146` 的 `check_wiring_negative_codes`，全程原样转发。评审的 `probe`、`reuse`、`backoff` 分别从 `review.py:801`、`:812`、`:1250` 进入，在 `:569` 统一注入全集。

下表列出测试调用的起始行。除最后一行的两个反例外，每一处都传同一全集。

| 被调入口 | `tests/` 下的调用点 |
|---|---|
| `run_checks` | `test_artifact_closure.py:53`、`test_deliverable_trace.py:49,62`、`test_drawing_arch_pin.py:263,276`、`test_drawing_audit.py:155`、`test_drawing_selfproof.py:91`、`test_entry_relabel.py:463`、`test_entrypoint_owner.py:89,110`、`test_impact_matrix.py:394`、`test_m5c_rules.py:1221`、`test_run_debt.py:290`（参数表间接调用） |
| `check_wiring_negative_codes` | `test_arch_progression.py:140`、`test_code_registry.py:55,85`、`test_m5c_rules.py:849,1071` |
| `audit_block` | `test_drawing_arch_pin.py:308`、`test_drawing_audit.py:176,183,193,201,219,231,242,243,249` |
| `audit_drawing` | `test_drawing_arch_pin.py:342`、`test_drawing_audit.py:92,117,120,163,169,261,262` |
| `probe` / `reuse` | `probe` 在 `review_channel/probe.py:38,92`、`test_review_channel.py:58,764`。`reuse` 在 `review_channel/reuse.py:34,45`、`test_review_channel.py:65` |
| `backoff` | `review_channel/backoff.py:51`、`test_review_channel.py:297,301,309,318,339,382,421,437,648,733,745,777` |
| 人工码表 | `test_code_registry.py:119` 注入 `{"E_LOCAL"}`，验证该码放行。`test_review_channel.py:952` 注入全集减 `E_DOC_BOM`，验证 `probe` 拒绝 |

实测 `E_LOCAL` 在全集和删掉 `E_DOC_BOM` 的真子集下都产生 `E_WIRING_NEGATIVE_CODE_UNKNOWN`。只有主动加入 `E_LOCAL` 才能使它通过。评审三个入口也分别实测过，删掉 `E_DOC_BOM` 后均在 IO 前抛出 `ValueError`。其校验要求覆盖本模块闭集，返回拒绝结果时还会再次检查本模块闭集。[接线门](F:/codist/src/codist/drawing_checks.py:1628) · [评审入口校验](F:/codist/src/codist/review_channel.py:116)

**其余验收结果**

- **对象与行为**：运行时 `is` 全部通过，覆盖四个 `load_*`、`CheckModule`、`_unreachable_ac_findings`、图纸 `read_document` 和目标解析器、PRD 两个读取函数、`PLAN_SCHEMA`、`FORWARD`。四个装载器的函数体 AST 与 HEAD 相同，默认值、文档和异常分支保留。`load_checker` 的参数类型注解改为 `_CheckerSpec`。不可达 AC 判定的函数体相同，路径提取改用的 `items` 与原过滤逻辑等价。
- **派生顺序**：HEAD 与当前 `derive` 都按 PRD → 图纸 → 事件 → 编辑判断各调用一次，当前随后调用 `fold`。实测调用顺序一致。若按整次 `plan` CLI 计数，非空账本路径会先读事件判空，再由 `derive` 读一次，迁移前后都是两次。`plan_model` 已无 `ledger_store` 和 `Path(`。`drawing_graph` 的 `qualified`、`resolve_dependency` 及 `plan_render` 的 `compress` 均通过 `is`。[派生入口](F:/codist/src/codist/plan_inputs.py:54) · [CLI 判空](F:/codist/src/codist/plan.py:137)
- **命令与规模**：`check`、`audit`、`close`、`reopen`、`amend`、`registry` 及 `registry rebuild` 的 `--help` 实跑均退出 0。全部已入棘轮的改动文件持平或缩短。`drawing.py` 为 2054 → 1468 行，两个新 IO 模块分别为 390、56 行。计入未跟踪的新模块后，任务生产源码合计净增 13 行。
- **ARCH 与测试**：`arch check` 实跑退出 2，22 条 error 的准确构成为 **3 条未映射、18 条未归层、1 条既有 PRD pin 过期**，另有 6 条 warning，`W_ARCH_LAYER_IMPORT_STALE` 为 0。允许清单恰删指定七条。测试 diff 未见放宽既有断言。此次仅运行 `tests.test_code_registry`，9 项全部通过。

REVIEW: blocked