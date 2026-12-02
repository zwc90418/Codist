**两条越权路径都已堵住。** 用真实 rev53、rev56 快照和内存账本走生产追加、JSONL 回读，两端都拒绝了应拒的事件。rev15 仍有两项 P2：一项漏报有效余额，一项负例绑定的不是 CLI 返回的结构化错误码。

**P0**：无。

**P1**：无。

**P2**
- **文件恰好达到硬限时，有效分配不显示。** `src/codist/arch.py:88` 只在 `lines > limit` 时计算余额。内存探针中，`400 → 405` 的分配通过账本校验，也被 `pick_allocation` 选中；实测 400 行时 CLI 只报 `lines: 400`，没有应有的 `remaining: 5`。增长到 401 行才报 4，405 行报 0。**规则：** `drawings/DRW-0049.md:1100` 的 D-10 要求 `remaining` 按有效分配回放。**修法：**把有效分配查询移出 `lines > limit` 分支；至少对有有效分配的文件输出两个额度字段，并把 `400 → 405` 在 400、401、405 行的三个读数锁成断言。
- **W-11 把消息里的原因码当成了返回码。** `drawings/DRW-0049.md:388` 声明 `negative.error_code = E_TYPE_MISMATCH`。给 EP-03 输入 `{"arch":[]}`，实测退出 2，`findings[0].code` 是 `E_CONFIG`，`E_TYPE_MISMATCH` 只在 `message` 中；`tests/test_m10_provisional.py:108` 也只检查消息子串。**规则：** `docs/DRAWING-CODES.md:501` 要求绑定负例真实返回的拒绝码。**修法：**保留现有 CLI 错误分类，将 `E_CONFIG` 登记进拒绝码闭集后 amend W-11，并断言 `findings[0].code == "E_CONFIG"`；另保留原因码检查，不用它替代返回码。

**P3**：无。

**已核实**
- **连续换层与权限：**rev56 下先追加新模块 `domain`，再追加同模块 `io`，第二条以 `E_LEDGER_SCHEMA` 拒绝且段字节不变；直接把第二条放入内存 JSONL，已验证回读也以同码拒绝。未知层、正式模块同样被拒；`worker` 追加则返回 `E_CAPABILITY`。W-12 与真实行为一致。
- **旧注册重放：**`53 → 56 → 53` 三个前缀选出的 `(revision, 首个 seq)` 分别为 `(53,1) → (56,2) → (56,2)`；再重复 rev56，首个 seq 仍是 2。旧 rev53 的冲突 payload 在追加、回读均以 `E_LEDGER_SCHEMA` 拒绝。`src/codist/ledger_core.py:250`、`src/codist/ledger_core.py:266` 两条投影只读入参、只建局部映射；追加与回读引用同一函数对象，未发现第二份投影。
- **实仓余额：**158 个文件的 `lines` 全部与独立 `splitlines()` 计数一致。`ledger_core` 锚点 1070，seq 1471 分配至 1170，实测 1104，CLI 报 `remaining: 66`、`default_remaining: 200`。用尽、无分配、到期、撤销四种探针均报 `0 / 200`，没有把用尽报成 200。
- **未见放宽判据：**AC-210 的七个 case 与已注册 PRD rev51 一致；层白名单未变，未见本轮靠改 `arch_ratchet.py` 或 `arch/**` 放行的证据。既有反例和薄委派的实际调用断言仍在。`tests/test_arch_schema_versions.py:149` 已写明 `44→45→46`；历史差集独立复算仍为精确等值：46 类减 15 类等于原 31 类。
- **行数额度：**`ledger_core` 1104/1170、`ledger_shapes` 580/580、`arch` 180/400、`arch_headroom` 202/400、`ledger_store` 413/545、`ratchet_inputs` 335/400。图纸确认哈希重算一致；全程未跑测试套件，未改文件，未写实际账本。

**结论：暂不受理（阻塞项：D-10 在硬限处漏报有效余额；W-11 负例绑定码与 CLI 结构化返回码不符）。**