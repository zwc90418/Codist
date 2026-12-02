STATUS: done

# DRW-0049 rev15 / T04 第五轮回执

- **P1-a 临时映射累计**：`ledger_core.provisional_module_layers` 从生效注册的首个 seq 之后投影同版已接受映射。追加持锁、回读跨段，两者合并正式与临时映射后复用 `provisional_layer_violations`。真实 rev56 反例先接受 `domain` 并归档，再重放同版注册；随后同层重复和 `domain → io` 追加均报 `E_LEDGER_SCHEMA` 且不落盘，手工注入换层也在回读时报同码。
- **P1-b 旧注册重放**：`ledger_core.effective_arch_registration` 取最大 revision，完全相同的重放不移动首个注册 seq；同一 revision 的不同 payload 即使已过时，追加与回读也均报 `E_LEDGER_SCHEMA`。真实 `rev53 → rev56 → rev53` 反例中，旧 rev 追加及手工注入回读均因应使用 rev56 而拒；使用 rev56 也不能把已登记为 `service` 的 `arch_headroom` 挂到 `io`。
- **P2 真实余额**：`headroom` 只读一次已验证事件，按文件分组后把 `arch/ratchet.json` 的已核验锚点交给 `pick_allocation`。`remaining` 只报有效分配的未用行数，未分配、用尽或过期均为 0；`default_remaining` 单独报告常设可申请额度。无分配的 `splitlines()` 反例断言 `0 / 200`；分配反例分别断言部分用量、恰好用尽和过期。
- **验收接线与说明**：按 rev15 的 W-11 验证非法 `arch` 段退出 2，finding 文案含 `E_TYPE_MISMATCH`，不输出默认行限；按 W-12 验证实际追加层拒绝为 `E_LEDGER_SCHEMA`，不改 `E_CAPABILITY`。闭集注释区分 T01（44→45）和 T04（45→46），本文件锁数量与点名、历史差集锁全名。比对已注册 rev55/rev56：机器块除 `revision` 外还变更了 `confirmation.at`、`confirmation.reason`；未改快照。

## 命令证据

| 命令 | 实测结果 |
|---|---|
| `py -X utf8 -m unittest tests.test_m10_provisional` | 0，13 通过 |
| `py -X utf8 -m unittest tests.test_event_payload_shapes` | 0，22 通过 |
| `py -X utf8 -m unittest tests.test_arch_schema_versions tests.test_ledger_core_closure` | 0，24 通过 |
| `py -X utf8 -m unittest tests.test_m10_ratchet_engine tests.test_m10_ratchet_config` | 0，45 通过 |
| `py -X utf8 -m unittest tests.test_arch_review tests.test_arch_v4_gates tests.test_arch_ratchet_anchor` | 0，35 通过 |
| `py -X utf8 -m unittest tests.test_ledger_read tests.test_ledger_split tests.test_ledger_recover tests.test_ledger_head` | 0，60 通过 |
| `py -X utf8 -m codist.arch headroom --json` | 0，0.314 秒；158 个文件逐项复算一致，51 个超限，生效行限 400 |
| `py -X utf8 -m codist.arch check arch/ARCH-0001.md --json` | 0，`findings: []`；仅既有 `W_ARCH_BUDGET_UNCALIBRATED` |
| `git diff --check` | 0；有其他任务路径权限提示和既有换行提示，无空白错误 |

实仓 `src/codist/ledger_core.py`：实测 1104 行，锚点 1070，seq 1471 有效分配 `to=1170`。独立从源文件、锚点和账本复算，`remaining: 66`（1170 − 1104），`default_remaining: 200`（400 ÷ 2）。

行数／硬上限：`ledger_core` 1104/1170、`ledger_shapes` 580/580、`arch` 180/400、`arch_headroom` 202/400、`ledger_store` 413/545、`ratchet_inputs` 335/400。账本段与 HEAD 的 SHA-256 前后不变；未运行外部评审或宿主 Goal。

附加 ARCH 注册回归 `py -X utf8 -m unittest tests.test_arch_register` 退出 1（14 项，1 错误）：`test_unreadable_ledger_blocks_unregistered_arch` 的既有 `task.blocked` 夹具使用不在闭集内的 `E_SAMPLE`，在测试预置阶段即被拒；未改写集外夹具。指定九条证据命令全部通过。
