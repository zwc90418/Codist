# C8-B r4：关闭 astra r1 的 P2-1、P3-1

先读 `dispatch/C8-B/codex-r1.md`。

## P2-1：`drawing_audit`（service）里还有两处直接读盘

`test_target_resolver`（枚举目录、探测包文件、读源码）与 `read_document`（读图纸字节）本轮从 CLI 搬进了 `drawing_audit`（service）。service 层的合同是「经 io 读、不做磁盘细节」。

改法：把这两个读盘函数搬到 **IO 层**。`drawing_inputs.py` 已 390 行，不要再塞；新建 `src/codist/drawing_readers.py`（**io** 层，<400 行）承接 `test_target_resolver` 与 `read_document`（连同它们私有的目录/包探测与字节读取助手），`drawing_audit` 改为 `from .drawing_readers import ... as ...` 重导出（对象同一性保持）。
- 判据：`git grep -n "read_text\|read_bytes\|iterdir\|glob(" src/codist/drawing_audit.py` 必须为空（或只剩注释/类型）；
- `drawing_readers` 里不得出现 finding 判定，只返回事实。

## P3-1：`drawing` 丢了 5 个项目符号

`from codist.drawing import parse_document` / `TargetFile` / `TargetResolver` / `strings` / `unreachable_acs` 现在 ImportError。请从各自的权威模块按对象重导出（`parse_document` 来自 `drawing_parse`，`TargetFile`/`TargetResolver` 来自新的 `drawing_readers`，`strings`/`unreachable_acs` 来自它们现在的位置），不要包装成新函数。

## 收尾

1. 复跑：`tests.test_drawing_audit tests.test_drawing_checks tests.test_drawing_selfproof tests.test_drawing_contract tests.test_deliverable_trace tests.test_artifact_closure tests.test_m5c_rules tests.test_arch_progression tests.test_code_registry tests.test_review_channel tests.test_run_debt -q` 全绿。
2. `arch check`：error 集合只多出「`drawing_readers` 未归层」相关的几条（预期，督导 rev21 注册），不得有别的变化；`W_ARCH_LAYER_IMPORT_STALE` 仍为 0。
3. 行数：`drawing_audit` 必须降到 400 行以内且不再含读盘；`drawing_readers` <400；棘轮文件不增长。
4. 不写 Git；不跑全量；不 nest codex；不改 ARCH/ratchet/ledger/reviews/milestones/drawings/PROGRESS。

报告 `dispatch/C8-B/report-r4.md`，首行 `STATUS: done|blocked`，含 grep 判据、行数、测试输出。
