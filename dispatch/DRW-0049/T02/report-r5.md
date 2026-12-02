# DRW-0049 / T02 第五轮施工回执（rev9）

**`propose(repair)`**：r2 的无锚反例已关；实仓 ARCH 检查无阻断，8 笔旧额度断言通过。十组中八组全绿；另两组有四个旧用例要求无锚时信任工作副本，与 rev9 规则冲突。这两个测试文件不在写集，未修改，不能报全绿。

## 唯一生产改动

`src/codist/arch_ratchet.py:265` 的 `check_repository` 在 `marker is None` 时直接沿用 `_select_baseline` 返回的空基线，不读取工作副本；有 marker 时仍核验 `arch/ratchet.json` 的 SHA-256。棘轮算法、额度算术、历史基线固定 400 口径均未改。源码 326/400 行。

## 三条对照回归

1. **无锚、缺省配置、无分配**（`tests/test_m10_ratchet_config.py:137`）：400 行通过；长到 450 行后，手填工作副本条目 `{"owner":"x","lines":450}` 前后都报同一个 `E_ARCH_RATCHET_NEW`。新用例在修复前复现写入条目后退出 0，修复后通过，未被 `E_CONFIG` 提前截断。
2. **真实注册 450 行锚**（`tests/test_m10_ratchet_config.py:158`）：同一条目真实注册、事件归档后，无分配且显式及缺省 400 均通过。`tests/test_m10_ratchet_engine.py:69` 将依赖历史锚的夹具改为实际注册，保留额度、锁内读取和回放断言。
3. **首锚与旧门禁**：`tests/test_arch_ratchet_anchor.py:120` 的旧夹具在无锚的 rev22 注册前已把五个文件写到 400 行以上，旧断言要求注册通过；现在正确报 `E_ARCH_RATCHET_NEW`。另在临时仓验证了符合新规则的顺序：rev22 在 400 行注册 → 超限后无锚阻断 → rev23 无授权被拒 → 授权后首锚成功，注册及复查均保留四条 `W_ARCH_RATCHET_APPROVED`。`tests/test_arch_v4_gates.py:244`、`tests/test_arch_v4_gates.py:262`、`tests/test_arch_v4_gates.py:284` 三个用例仍要求无锚工作副本提供存量上限或审批，与本轮规则直接冲突。

## 十组证据

`py -0p` 未发现已登记解释器。用本机 Python 3.12.9 执行指定的 `-X utf8 -m unittest` 模块组合，设置 `PYTHONPATH=src`、`PYTHONDONTWRITEBYTECODE=1`。共 155 项，其中 151 项通过；四个用例产生八条失败记录（含子用例）。

| 模块 | 通过 / 总计 |
|---|---:|
| `tests.test_m10_ratchet_config` | 14/14 |
| `tests.test_m10_ratchet_engine` | 31/31 |
| `tests.test_arch_cli_json` | 10/10 |
| `tests.test_event_payload_shapes` | 22/22 |
| `tests.test_arch_schema_versions` | 18/18 |
| `tests.test_ledger_core_closure` | 6/6 |
| `tests.test_m10_grant` | 20/20 |
| `tests.test_arch_review` | 4/4 |
| `tests.test_arch_v4_gates` | 8/11（七条失败记录） |
| `tests.test_arch_ratchet_anchor` | 18/19（首锚旧夹具） |

- `-X utf8 -m codist.arch check arch/ARCH-0001.md --json` 退出 0，`findings=[]`，仅 `W_ARCH_BUDGET_UNCALIBRATED`，`arch.line_limit=400`。
- 旧额度断言原样保留并单独复跑通过：seq 1418–1421、1424–1427 共 8 笔 `limit=400` 的旧额度在缺省和合法显式行限下均能回放（`tests/test_m10_ratchet_config.py:320`）。
- 未写实仓账本、配置或注册产物，未执行 Git 写操作，未运行 `scripts/review.py`，未启用宿主 Goal。

**下一步**：请督导授权将两个测试文件加入写集。对 rev22 夹具改用 400 行合法起步，保留首锚授权与四条警告的断言；v4 的历史基线与审批用例改用已注册锚，无锚用例继续断言超限阻断。无需放宽生产规则。
