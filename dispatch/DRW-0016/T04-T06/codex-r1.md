结论：本轮指定判据未发现 P0/P1/P2；两项已知口径偏差可以接受，但不能表述为满足任务书的字面要求。审查全程只读，未运行测试、未使用 Git。

**① 三条探针**

1. **no-src：通过。** [probe.py:56](/F:/codist/tests/drawing/check_file/no_src/probe.py:56) 使用 `subprocess.run([sys.executable, "-m", ...])` 调真实 CLI；不是字面调用 `py`，而是复用当前解释器。
   - 第194–209行调用 `codist.drawing check --stage list`，断言 exit 2、`codes[0] == E_STEP_CMD_UNRESOLVED`，并核对步骤 path 和 `E_AC_UNREACHABLE` 的 `/acceptance/0/verify/cmd`。
   - [第242行](/F:/codist/tests/drawing/check_file/no_src/probe.py:242)确认根上仍无 `src/`，随后断言 exit 0、findings 为 `[]`。
2. **ghost：通过详细判据。** [probe.py:84](/F:/codist/tests/drawing_selfproof/check_selfproof/ghost/probe.py:84)真实调用 `drawing_selfproof.check_selfproof`；两条反例分别在第114–115、141–142行断言目标码恰好一条、path 为 `/architecture/entrypoints/0/invoke`。
   - 第121、148行还断言真实 CLI exit 2。
   - **CLI 层没有断言首条码**，而是筛选目标码并核对数量；这满足本题①.2的具体要求，不能宣称三条探针都锁定了 CLI 首码。
   - [第169行起](/F:/codist/tests/drawing_selfproof/check_selfproof/ghost/probe.py:169)确实构造 `is_new=True` 并调用 `ownership.judge_file`。
3. **stale-pin：通过。** [probe.py:109](/F:/codist/tests/milestones/check/stale_pin/probe.py:109)调用真实 `codist.milestones check --root …`，断言 exit 2、stdout 首码 `E_MS_PRD_MISMATCH` 及 `/prd/rev`。
   - [第115行起](/F:/codist/tests/milestones/check/stale_pin/probe.py:115)断言坏账本 exit 2、stderr 首码 `E_SEGMENT_TAMPERED`、stdout 无非空白内容。
   - [第124行起](/F:/codist/tests/milestones/check/stale_pin/probe.py:124)在同一夹具临时副本中注册 rev2，最终断言 exit 0、stdout 无非空白内容。准确地说，它**重建账本并补 PRD 产物、REGISTRY 和 ARCH 注册**，不是只追加一条 PRD 事件。

三份探针未发现 `skipTest`、`assertTrue(True)`、吞异常继续通过或只检查“有 finding”的替代断言。no-src 的 `assertIn(AC_CODE, codes)` 是补充检查，没有替代步骤首码断言。

**② T04 的反例覆盖**

- **缺 `src/` 不短路：覆盖。** 负例在无 `src/` 前提下同时断言两种拒绝码；正例也无源码。正例除 `path_prefix` 外还补 wiring、authority 声明，因此证明的是“完整声明足够即可通过”，不是“只改一个字段”。证据：[probe.py:180](/F:/codist/tests/drawing/check_file/no_src/probe.py:180)、[第216行](/F:/codist/tests/drawing/check_file/no_src/probe.py:216)。
- **`is_new` 不豁免：覆盖。** 非属主新建 → `E_SCOPE_DRIFT`；属主新建 → `None`；无主新路径 → `E_OWNER_UNKNOWN`，见 [ghost/probe.py:153](/F:/codist/tests/drawing_selfproof/check_selfproof/ghost/probe.py:153)。
- **两侧都判：覆盖。** DRW-0001 为“有覆盖没声明”，DRW-0002 为“声明了没覆盖”；两条直接入口断言均核对指定 invoke path，见 [第100行](/F:/codist/tests/drawing_selfproof/check_selfproof/ghost/probe.py:100)、[第127行](/F:/codist/tests/drawing_selfproof/check_selfproof/ghost/probe.py:127)。

对照 [DRW-0016.md:1963](/F:/codist/drawings/DRW-0016.md:1963)，实际还有第四条“入口自解析不能代替模块声明”；DRW-0001 的缺声明反例也覆盖了这一方向。

**③ grant-channel 夹具**

1. **HEAD 与事件链一致。** [HEAD.json:1](/F:/codist/tests/fixtures/audit/grant-channel/ledger/HEAD.json:1)的 `last_seq=2`、`last_hash` 等于末事件；首条 `prev_hash` 为64个零，第二条接第一条 hash。只读重算输出：`HEAD_MATCH True`、`CHAIN_LINKS True`、`EVENT_HASHES [True, True]`。
2. **PRD 一致。** 事件、产物、REGISTRY 和 `canonical.prd_hash(machine)` 重算均为 `b25595cf…bbaab1b`。证据：[PRD产物:1](/F:/codist/tests/fixtures/audit/grant-channel/prd/PRD-0001.rev1.json:1)；命令输出 `PRD_HASH … True`、`REGISTRY_MATCH True`。
3. **ARCH 一致。** `content_digest` 重算为 `1c5c87bd…c71a6b26`，等于注册事件；正文与事件的 PRD pin 都指向上述 rev1。快照字节哈希也匹配，且快照等于当前 ARCH 文件。证据：[ARCH:9](/F:/codist/tests/fixtures/audit/grant-channel/arch/ARCH-0001.md:9)、[账本:2](/F:/codist/tests/fixtures/audit/grant-channel/ledger/current.jsonl:2)。
4. **impact 满足指定检查。** [记录:1](/F:/codist/tests/fixtures/audit/grant-channel/arch/impacts/PRD-0001.rev1__ARCH-0001.rev1.json:1)包含目标 pair、`level=major`、`affected.milestones=["M6"]`；`diff_sha256` 重算匹配。注意其 diff 是夹具构造数据，head hash 为64个 `1`，本结论仅证明记录内摘要自洽。
5. **账本隔离成立。** 夹具自带 `ledger/`；扫描未发现绝对路径、盘符、`..` 逃逸或链接重定向。事件中的 `arch/ARCH-0001.rev1.md` 在夹具根下存在。[生成器:41](/F:/codist/dispatch/DRW-0016/T06/make_fixture.py:41)固定夹具根，后续写入均传该根。
6. **授权有效。** [GRANT-001.json:2](/F:/codist/tests/fixtures/audit/grant-channel/arch/grants/GRANT-001.json:2)为 `codist/impact-grant@1`，scope 含 M6，到期时间为 `2026-12-31T23:59:59+08:00`，截至本次审查日期未过期。生成器第85–89行按原字节保存、恢复授权；是否与本轮之前逐字相同，无历史对照无法证明。

两项口径偏差：

- **两事件加记录文件：可接受，不是 P0/P1。** 只读检查输出 `IMPACT_EVENT_SUPPORTED False`；[arch_impact.py:117](/F:/codist/src/codist/arch_impact.py:117)使用独立记录文件。不能为凑“三事件”伪造未登记事件类型。
- **T05 使用实际码：可接受，不是 P0/P1。** [milestones.py:498](/F:/codist/src/codist/milestones.py:498)明确使用 `E_MS_PRD_MISMATCH`；[第407行](/F:/codist/src/codist/milestones.py:407)的 ARCH 门使用 `E_MS_ARCH_STALE`；drawing 的 `E_ARCH_STALE` 位于 [drawing_arch_pin.py:362](/F:/codist/src/codist/drawing_arch_pin.py:362)。额外 arch_gate 用例断言完整码列表及 `/arch/rev`，没有混淆入口。

已有证据中，[通道表第11行](/F:/codist/dispatch/DRW-0016/T06/run/02-grant-status.out:11)明确显示通道④“可用”。四份 `gates.log` 的18条执行记录均记 exit 0，且我重算的输出文件 SHA-256 全部匹配；这不等于本次重新运行测试。

**④ 范围与既有文件**

已抽查当前实现：

- [drawing.py:776](/F:/codist/src/codist/drawing.py:776)：按声明检查 AC，不因缺源码目录直接通过。
- [drawing_selfproof.py:901](/F:/codist/src/codist/drawing_selfproof.py:901)：模块声明与任务覆盖双向检查。
- [milestones.py:776](/F:/codist/src/codist/milestones.py:776)：check 读取已验证账本，账本错误直接拒绝。
- [arch_impact.py:991](/F:/codist/src/codist/arch_impact.py:991)：授权匹配里程碑范围。
- [test_audit_fixes.py:870](/F:/codist/tests/test_audit_fixes.py:870)、[test_audit_impact_channel.py:180](/F:/codist/tests/test_audit_impact_channel.py:180)：存在对应正反例与通道断言。

这些内容与“实现已在仓里”的描述一致，但不能证明修改历史。对 `src/**`、真实账本、PRD、ARCH、图纸、评审、skills 及既有测试：**无法从只读文件判断，但新增文件清单没有越界；无法判断是否被改，未见到新增文件清单包含它们。**

**问题清单**

- **P0：无。P1：无。P2：无。**
- **P3-1（不阻塞）：文档描述应与实际对照一致。** 判据 → 不夸大单变量对照；证据 → [stale-pin/probe.py:125](/F:/codist/tests/milestones/check/stale_pin/probe.py:125)称“只把账本补成已注册 rev2”，实际还重建账本、补产物和 ARCH；修法 → 将说明改为实际准备步骤。两项任务书口径偏差也应由督导在后续合同修订中明确处理，保留当前正确断言。

P0=0 P1=0 P2=0