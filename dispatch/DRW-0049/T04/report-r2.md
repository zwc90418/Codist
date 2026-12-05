STATUS: blocked

# DRW-0049 rev12 / T04 回执

**申请 repair，不申请受理。** 两处必经面可以共用语义，但 rev12 要求它们直接调用 `arch_headroom.validate_provisional_layer`，与已注册 ARCH 的依赖规则冲突。事件闭集、角色及 `GOOD` 保持原样，避免只开放形状而让坏事件通过。

## 门禁实证

`ledger_store` 和 `ratchet_inputs` 都归 `io`，`arch_headroom` 归 `service`，`io` 只允许依赖 `domain`。`probe-r2-arch-imports.py` 只在内存中分别向两个调用面加函数内 import，然后跑实际 ARCH 检查：未注入时退出 0，两次注入分别以 `E_ARCH_LAYER_IMPORT` 退出 2。探针还用静态扫描确认两条环：

- 追加直接导入：`ledger_store → arch_headroom → grant → ledger_store`。
- 回读导入，或追加经回读模块共用导入：`ratchet_inputs → arch_headroom → grant → ledger_store → ratchet_inputs`。

**请求裁定：**允许把纯规则下沉到 `domain`（可用已在写集的 `ledger_core`），两处从领域层调用同一个实现；解禁 `arch_headroom.py` 仅用于让原公开函数转调领域规则，保留原 API 和错误语义。持锁验快照、按事件顺序回放、闭集与正例仍按 rev12，不调整层白名单。

## 已完成与验收

- `tests/test_m10_provisional.py:79` 分别断言未知层与已有模块被拒，并分别断言账本段、`HEAD` 字节不变。`:90` 加入绕过追加的反例：临时账本中直接写入重算哈希的坏事件，要求链校验通过、`VerifiedLedgerReader` 以未知层拒绝。另用内存模拟只登记闭集和形状，确认夹具在回读未拒绝时失败（`LedgerError not raised`），不会把链损坏当成语义拒绝。
- `py -0p` 未发现解释器；以下用已安装的 CPython 3.12.9 执行同样参数，`PYTHONPATH=src`，禁写字节码。

| 命令参数（`-X utf8`） | 实测 |
|---|---|
| `-m unittest tests.test_m10_provisional` | 退出 1；headroom 通过，事件用例因类型未登记未达语义断言 |
| `-m unittest tests.test_event_payload_shapes` | 退出 0；22 通过，现有闭集 |
| `-m unittest tests.test_arch_schema_versions tests.test_ledger_core_closure` | 退出 0；24 通过 |
| `-m unittest tests.test_m10_ratchet_engine tests.test_m10_ratchet_config` | 退出 0；45 通过 |
| `-m codist.arch headroom --json` | 退出 0；行限 400，158 个文件逐个与 `splitlines` 对照一致，50 个超限 |
| `-m codist.arch check arch/ARCH-0001.md --json` | 退出 0；无阻断，仅既有预算校准警告 |
| `dispatch/DRW-0049/T04/probe-r2-arch-imports.py` | 退出 0；两条越层拒绝与导入环的断言通过 |

生产源码未改。`ledger_core` 1046/1070、`ledger_store` 396/545、`ratchet_inputs` 295/400、`ledger_shapes` 578/580，未消耗额度。实际账本各 JSONL 段及 `HEAD.json` 验证前后 SHA-256 一致；未写注册制品或 Git，未运行评审或宿主 Goal。
