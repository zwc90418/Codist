STATUS: done

# DRW-0049 / T04 第六轮回执（rev16）

- **硬限余额**：`headroom` 只读一次已验证账本，按文件分组，仅对有候选的文件查有效分配。超限或存在有效分配才输出两项余额。临时账本 `400 → 405` 的 CLI 实测：400/401/405 行时 `remaining` 分别是 **5/4/0**，`default_remaining` 均为 **200**。既有 402 行的部分用量与过期断言保留；新增同为 400 行但无分配的文件，不输出余额字段，每次仍只读一次账本。
- **结构化拒绝码**：`OTHER_CODES` 与文档同步登记 `E_CONFIG`（9.10 配置入口 / T04）。既有 `test_headroom_rejects_malformed_arch_section` 保留退出 2 和不回退默认值的断言，新增首个 finding 的 `code == "E_CONFIG"` 及该码已注册的断言；`E_TYPE_MISMATCH` 仍只检查 message。未改断言代码的既有测试中，`test_document_is_a_projection_of_the_constants` 现在比对新增行的组、fix、owner，`test_union_contains_every_existing_table` 现在覆盖 `E_CONFIG` 纳入并集。`W-11` 仍绑定 `E_TYPE_MISMATCH`，留待操作员在 rev17 翻绑定。
- **实仓读数**：`ledger_core.py` 实测 **1104/1170**，`headroom` 返回 `remaining: 66`、`default_remaining: 200`。独立读取源文件与账本 seq 1471 复算：1170 − 1104 = 66，400 ÷ 2 = 200。

## 命令证据

| 命令 | 实测结果 |
|---|---|
| `py -X utf8 -m unittest tests.test_m10_provisional` | 0，13 通过 |
| `py -X utf8 -m unittest tests.test_drawing_codes_have_fix tests.test_code_registry` | 0，22 通过 |
| `py -X utf8 -m unittest tests.test_event_payload_shapes` | 0，22 通过 |
| `py -X utf8 -m unittest tests.test_arch_schema_versions tests.test_ledger_core_closure` | 0，24 通过 |
| `py -X utf8 -m unittest tests.test_m10_ratchet_engine tests.test_m10_ratchet_config` | 0，45 通过 |
| `py -X utf8 -m unittest tests.test_arch_review tests.test_arch_v4_gates tests.test_arch_ratchet_anchor` | 0，35 通过 |
| `py -X utf8 -m unittest tests.test_ledger_read tests.test_ledger_split tests.test_ledger_recover tests.test_ledger_head` | 0，60 通过 |
| `py -X utf8 -m codist.arch headroom --json` | 0，158 个文件，生效行限 400 |
| `py -X utf8 -m codist.arch check arch/ARCH-0001.md --json` | 0，`findings: []`，仅既有 `W_ARCH_BUDGET_UNCALIBRATED` |
| `git diff --check` | 0，无空白错误；有工作区既有权限与换行提示 |

沙箱中的 Windows `py` 启动器未发现已安装解释器；本轮命令由会话内 `py` 函数转发到本机 Python 3.12.9。两条实仓 CLI 以仓库 `src` 为 `PYTHONPATH` 重跑通过，未修改系统配置。

行数／额度：`arch` 182/400，`codes` 276/400；`arch_headroom` 202/400，`ledger_core` 1104/1170，`ledger_shapes` 580/580，`ledger_store` 413/545，`ratchet_inputs` 335/400，后五者未改。实仓账本段、HEAD 及锁文件的 SHA-256 前后不变；未改图纸、AC-210 用例或已通过的越权反例，未运行 `scripts/review.py`，未开宿主 Goal。
