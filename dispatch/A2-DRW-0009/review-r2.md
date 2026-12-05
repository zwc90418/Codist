CONCLUSION: fail  
FINDINGS: 1

**A2-R1-01：部分修复，P1 未关闭。** 真实 M2 输出已有交付物，临时注册也确实使用生成值；但生成器仍会把含非法字符的模块参数改写成另一个路径，不报缺口。  
**A2-R1-02：已修复。** 图纸文首、X-01 和 C-01 均准确区分临时根真实注册与仓库图纸未执行 full 注册，未见相反表述。见 `drawings/DRW-0009.md:5`、`drawings/DRW-0009.md:209`、`drawings/DRW-0009.md:222`。

| severity | id | path:line | 复核证据 | 为什么 | 怎么修 |
|---|---|---|---|---|---|
| P1 | A2-R1-01 | `src/codist/scaffold_model.py:17`；`src/codist/closure.py:238` | 只读调用 `propose`，给一个 AC 的 `verify.cmd` 传入 `{python} -m unittest tests\test_x`。实际产出 `tests/teststest_x.py`，没有 `deliverable_gaps`。对同一命令调用正式执行器的 `_argv`，末参仍是 `tests\test_x`。 | 生成器的 `shlex.split` 先吃掉反斜杠，再校验模块名；执行器不做这种转义。于是本应列为缺口的输入得到一个错误交付物，违反「非法字符必须进缺口」的合同（`dispatch/A2-DRW-0009/prompt-r4.md:12`）。 | 按正式执行器的参数语义校验模块名，不要先消除非法字符。补此反例，断言任务只列该 AC 的缺口、不产交付物；同时校正 `tests/test_scaffold_gate.py:53` 对带引号参数的预期。 |

NOTES:
- **语义与 pin。** 分别与 Git `HEAD` 的 rev2、归档 r1 签字件解析比对：`scope`、任务数、`task_id`、`kind`、`depends_on`、`must_not`、整个 `done_when` 完全一致。仍是 1 个任务、2 步、2 条接线；D-01/D-02 未删未改名，较 rev2 仅新增 D-03，登记既有验收测试。顶层与 T01 均钉 PRD rev33，哈希与实算 `133accf1…be9c29a5` 相同，回指仍为 REQ-67 / AC-86。ARCH rev19 在 `architecture.arch`，与其他 `@7` 图一样无需顶层 `arch`。见 `drawings/DRW-0009.md:19`、`:33`、`:153`、`:242`。
- **生成器与真实 M2。** `propose` 原有五个任务字段的派生方式未变；两个新键只在非空时写入。合法的 `tests.test_x.TestClass.test_method` 只导出 `tests/test_x.py`，`discover` 走缺口。独立解析 C-02：24 个任务，23 个有交付物，23 条路径均为 `tests/*.py`；唯一缺口为 T01 的 AC-55。REQ-67 确实产出回指 AC-86 的 `tests/test_scaffold_gate.py`。这些事实成立，但不能覆盖表中的反例。见 `src/codist/scaffold_model.py:35`、`tests/test_scaffold_gate.py:89`、`dispatch/A2-DRW-0009/run/dryrun/C-02.out:15`、`:191`。
- **`@7` 判据与负例。** 两步均为 `green`、期望退出 0，同时要求可观察的 JSON、哈希或注册结果；C-02 命令与 EP-01 的 `invoke` 一致。两条拒绝码均在 `KNOWN_REJECT_CODES`。W-01 用合法参数读入非 PRD 文件，实际报 `E_BLOCK_MISSING`，不是参数解析失败；W-02 经 `main` 调用真实 `propose` 后删依赖，图检查报 `E_ENTRY_UNREACHABLE`，恢复后 findings 为空。W-02 的退出 0 是负例断言通过，不是注册成功。见 `drawings/DRW-0009.md:109`、`tests/test_scaffold_gate.py:165`、`dispatch/A2-DRW-0009/run/negatives/W-01.out:2`、`dispatch/A2-DRW-0009/run/negatives/W-02.out:7`。
- **AC-86 四句均有合同证据，不是夹具自证。** ① 已注册 M2 的真实 CLI 输出由 `json.loads(first.stdout)` 解析，注册产物目录和里程碑表前后不变；④ 两次比较的是原始 stdout 字节，不只是哈希（`tests/test_scaffold_gate.py:129`）。③ 临时正例先清空夹具交付物，再从 CLI 草稿逐项装配，调用默认 `full` 的生产入口 `drawing.check_file`；断言账本恰好新增一条 `drawing.validated`，并核对 ID、版本、任务、图哈希和落盘 JSON 哈希（`tests/test_scaffold_gate.py:261`、`:284`；`src/codist/drawing.py:891`）。② 同一前置状态的副本只删 T02 依赖，正式入口仅报 `/tasks/1/depends_on`，无新事件、产物或索引（`tests/test_scaffold_gate.py:299`）。正反结果均见 `dispatch/A2-DRW-0009/run/02-target-tests.out:7`。
- **干跑与签字。** Git 中 rev1/rev2 的 **867 字节**原样保留为干跑记录前缀；rev3 所记 C-01/C-02/W-01/W-02 退出码 `0/0/2/0` 与留存输出一致。list 退出 2，唯一 finding 为允许保留的 `E_PLACEHOLDER_MISSING`（`dispatch/DRW-0009/dry-run.md:29`；`dispatch/A2-DRW-0009/run/01-check-list.out:2`）。签字 Markdown 实算 **9468 字节**，SHA-256 为 `28b7cb94f2509c3cfabb1708d0acc5c3f57e889a81394bb56a152660d21340d8`；调用 `drawing_hash` 排除 `confirmation` 后得 `4324391cdfbf59b8df9674e7f8871ad2b926884f3e8e2a0e784bba7a57f62bf6`，与签字一致。`run/` 最晚落盘的是 `facts.json`，时间为 **2026-11-18 17:59:28.8598031 +08:00**，早于签字 **17:59:52 +08:00**（`drawings/DRW-0009.md:279`）。

本次仅做只读复核与内存反例核验，未运行测试套件、未写文件、未执行 Git 写操作。