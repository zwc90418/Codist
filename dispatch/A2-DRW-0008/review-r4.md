**P0：0；P1：1；P2：1。不可以注册为 DRW-0008 rev5。**

第三轮的 **9 closed / 1 open 属实**。P1 是另一件事：T01/C-02 与 T03/C-01 共用一条 PRD 指定的注册回归，两处都要求退出 `0`，收据却只记了 `deferred`。当前 `--stage list` 实跑退出 `2`，唯一机器阻塞是 `E_PLACEHOLDER_MISSING`。补占位能处理这道门，但两步的验收证据仍然缺失。

**1．十条分句对账**

实仓基线使用 `python -m codist.arch check arch/ARCH-0001.md --json`。反例只在内存中替换真实入口读到的单项输入，保留实际解析、检查和退出码逻辑。以下退出码均为本人复跑所得。第三轮原表见 [03-audit-matrix.out:28](F:/codist/dispatch/A2-DRW-0008/run/03-audit-matrix.out:28)。

| 分句 | 结论 | 实测证据 | 残留 |
|---|---|---|---|
| AC-101.5 | closed | 两个独立 CLI 进程均退出 `0`，stdout 的 SHA-256 均为 `e311bafb…`。[原收据:2](F:/codist/dispatch/A2-DRW-0008/run/08-r3-targets.out:2) | — |
| AC-102.1 | closed | 删除证据、换假路径、删除差距、删除退役期限，四次均退出 `2`，分别命中 `E_ARCH_EVIDENCE_MISSING`、`E_ARCH_EVIDENCE_UNKNOWN`、`E_ARCH_GAP_MISSING`、`E_ARCH_GAP_INCOMPLETE`。[变异定义:71](F:/codist/tests/test_arch_v4_gates.py:71) | — |
| AC-102.3 | closed | 将现状断言的唯一证据改为 `plan`，退出 `2`，命中 `E_ARCH_PLAN_ONLY_CLAIM`。[变异定义:73](F:/codist/tests/test_arch_v4_gates.py:73) | — |
| AC-103.2 | closed | 分别删除优先级、冲突规则，均退出 `2`，对应 `E_ARCH_DRIVER`、`E_ARCH_CONFLICT_RULE`。[变异定义:28](F:/codist/tests/test_arch_v4_gates.py:28) | — |
| AC-103.3 | closed | 实仓退出 `0`，`findings=[]`，`W_ARCH_BUDGET_UNCALIBRATED` 只出现在 `warnings`。[原收据:73](F:/codist/dispatch/A2-DRW-0008/run/09-r3-contract.out:73) | — |
| AC-103.4 | closed | 向扫描器读到的源码加入 `time.time()`，退出 `2`，命中 `E_ARCH_CLOCK_READ`。[生产门:77](F:/codist/src/codist/arch_clock.py:77) | 只证明读钟门有效 |
| AC-104.1 | closed | 从 ARCH 去掉 `arch_clock` 映射并保留源码文件，退出 `2`，命中 `E_ARCH_MODULE_UNMAPPED`。[完整性检查:58](F:/codist/src/codist/arch_model.py:58) | 按当前源码集核对 |
| AC-104.4 | closed | 向 `arch_schema` 加入清单外的 `from . import arch`，退出 `2`，`E_ARCH_LAYER_IMPORT` 定位到变异后的源码第 491 行。[生产门:367](F:/codist/src/codist/arch_layers.py:367) | — |
| AC-104.5 | closed | 删除组件的 `rejects`，退出 `2`，命中 `E_ARCH_BOUNDARY_MISSING`。[变异定义:86](F:/codist/tests/test_arch_v4_gates.py:86) | 覆盖声明缺失 |
| AC-104.3 | **open** | 用 `wraps` 探针运行真实 CLI，退出 `0`。`arch_evidence.check` 收到两个位置参数 `(block, '.')`，关键字参数为空。与原探针一致。[生产调用:226](F:/codist/src/codist/arch_register.py:226) · [原探针:238](F:/codist/dispatch/A2-DRW-0008/run/08-r3-targets.out:238) | `G-3`，supervisor / M3 |

**2–7．图纸复核**

| 项 | 结论 | 实测证据 | 残留 |
|---|---|---|---|
| 2．G-3 挂账 | 挂账属实，有一处表述问题 | T01、T05 的 `must_not` 和 `done_when.fail` 均点名 AC-104.3、G-3、属主和期限，也明确排除了时钟扫描与 builder 单测。与 ARCH 的差距记录一致。[T01 禁令:449](F:/codist/drawings/DRW-0008.md:449) · [T01 失败条件:512](F:/codist/drawings/DRW-0008.md:512) · [T05 禁令:1130](F:/codist/drawings/DRW-0008.md:1130) · [T05 失败条件:1194](F:/codist/drawings/DRW-0008.md:1194) · [ARCH:2430](F:/codist/arch/ARCH-0001.md:2430) | **P2**：T05/D-01 在沿用的已交付文件 `shape` 中仍无条件列出“上下文注入”。实际 `check(block)`、`check_imports(block, root)` 均未接收 ctx，单读交付物会误判。[图纸:1070](F:/codist/drawings/DRW-0008.md:1070) · [源码:27](F:/codist/src/codist/arch_layers.py:27) · [源码:367](F:/codist/src/codist/arch_layers.py:367) |
| 3．Pin 与 scope | 通过 | 按对象取账本最后一次注册，逐字比较完整哈希。PRD rev33 `133accf1…`、ARCH rev20 `77086050…` 均相等。scope 仍为 REQ-82..85 / AC-101..104。[账本:244](F:/codist/ledger/current.jsonl:244) · [账本:283](F:/codist/ledger/current.jsonl:283) · [图纸:10](F:/codist/drawings/DRW-0008.md:10) · [图纸:30](F:/codist/drawings/DRW-0008.md:30) | 无 |
| 4．Wiring | 三条抽查通过 | W-02 是 `main → check_report` 直接调用。W-05、W-11 经 `check_report → check_block` 分别到 `arch_evidence.check`、`arch_clock.check`，方向成立。模块表中没有已移交的 `drawing`。[图纸:190](F:/codist/drawings/DRW-0008.md:190) · [模块表:74](F:/codist/drawings/DRW-0008.md:74) · [CLI:73](F:/codist/src/codist/arch.py:73) · [转调:252](F:/codist/src/codist/arch_register.py:252) · [两条检查边:226](F:/codist/src/codist/arch_register.py:226) | 无 |
| 5．`done_when` | **P1，收据不完整** | 用步骤命令逐字匹配收据。T02/C-02、T04/C-04、T05/C-02 分别指向第 31、109、116 行，实际及期望均为 `0`。[收据:31](F:/codist/dispatch/A2-DRW-0008/run/09-r3-contract.out:31) · [收据:109](F:/codist/dispatch/A2-DRW-0008/run/09-r3-contract.out:109) · [收据:116](F:/codist/dispatch/A2-DRW-0008/run/09-r3-contract.out:116) | T01/C-02、T03/C-01 都执行整模块 `unittest tests.test_arch_register` 并期望 `0`，两处 `receipts` 均缺该键。原始记录只有 `deferred`，没有退出码。可确认未验，不能据此断言会挂死。[步骤:470](F:/codist/drawings/DRW-0008.md:470) · [步骤:824](F:/codist/drawings/DRW-0008.md:824) · [收据表:504](F:/codist/drawings/DRW-0008.md:504) · [收据表:869](F:/codist/drawings/DRW-0008.md:869) · [原始记录:8](F:/codist/dispatch/A2-DRW-0008/run/09-r3-contract.out:8) |
| 6．rev4 → rev5 | 指定项目无退步 | 解析 `git show HEAD:drawings/DRW-0008.md` 与当前机器块，按 T01–T05 比较。原交付物文件名全部保留，原交付物的 REQ 引用无删减，各任务 traces 的 REQ/AC 相同，旧 `must_not` 全部保留。模块声明撤下了 `drawing` 和 `check_context`，T05 仍保留 `check_context.py` 交付物。[图纸:74](F:/codist/drawings/DRW-0008.md:74) · [交付物:1080](F:/codist/drawings/DRW-0008.md:1080) · [移交表:1225](F:/codist/drawings/DRW-0008.md:1225) | 无 |
| 7．三道机器门 | 当前仅剩占位，`minor` 成立 | 重算 rev19→20 的 `codist.impact diff`，退出 `0`，结果与影响记录的 `evidence.diff` 完全一致。新增 10 个映射，无组件增删、模块删除或换层，驱动差异为 `calibrated`。干跑记录的 `86a7dfcd` 也与本稿重算哈希吻合，pin、wiring、G-3 均对上。[影响记录:25](F:/codist/arch/impacts/PRD-0001.rev33__ARCH-0001.rev20.json:25) · [干跑:59](F:/codist/dispatch/DRW-0008/dry-run.md:59) | 本图确实引用受影响的 `arch_clock`。实查 `impact status` 显示通道③可用：同一 PRD 下 ARCH 单边升版且判为 `minor`，按现行代码整对放行。当前 `drawing check … --stage list` 退出 `2`，只报 `E_PLACEHOLDER_MISSING`。历史三项见[旧收据:1](F:/codist/dispatch/A2-DRW-0008/run/10-r3-check-list.out:1)，放行规则见[通道条件:1286](F:/codist/src/codist/arch_impact.py:1286)及[门禁:1365](F:/codist/src/codist/arch_impact.py:1365)。 |

**最小修复面**

1. **P1**：由有权角色在隔离夹具执行一次 PRD 原定的 `python -m unittest tests.test_arch_register`，留存命令、输出及实际退出码。成功后，让 T01/C-02 和 T03/C-01 引用同一张收据，并更新两处“尚未产生收据”的文本。PRD 明定了整模块命令，不能用其中一个方法的绿灯代替。[PRD:2936](F:/codist/prd/PRD-0001.md:2936) · [T01:513](F:/codist/drawings/DRW-0008.md:513) · [T03:877](F:/codist/drawings/DRW-0008.md:877)
2. **P2 与注册门**：将 T05/D-01 的注入能力明确标为 `G-3 / M3` 目标。对修订后的图纸重算干跑哈希，再由有权角色落对应稿的评审记录或占位，复跑 `--stage list`。[交付物:1070](F:/codist/drawings/DRW-0008.md:1070) · [现稿干跑哈希:67](F:/codist/dispatch/DRW-0008/dry-run.md:67)