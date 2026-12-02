STATUS: done

# DRW-0049 rev14 / T04 第四轮回执

两处闭集断言已修正：`tests/test_arch_schema_versions.py:150` 精确断言 46 类并点名 `arch.module.provisional`；`tests/test_ledger_core_closure.py:158` 将同一事件加入历史差集，仍与 31 类历史集合做等值比较。

本轮未改生产代码、层白名单或 AC-210 用例。rev13 的 `ledger_core.provisional_layer_violations` 仍是唯一判定；追加及回读直调该规则，`arch_headroom.validate_provisional_layer` 仍只委派，一致性测试通过。

## 实测证据

`py` 通过临时虚拟环境选用本机 CPython 3.12.9（含既有时区数据），`PYTHONPATH=src`，禁写字节码。实跑如下：

| 命令 | 退出码与结果 |
|---|---|
| `py -X utf8 -m unittest tests.test_m10_provisional` | 0，8 通过 |
| `py -X utf8 -m unittest tests.test_event_payload_shapes` | 0，22 通过 |
| `py -X utf8 -m unittest tests.test_arch_schema_versions tests.test_ledger_core_closure` | 0，24 通过 |
| `py -X utf8 -m unittest tests.test_m10_ratchet_engine tests.test_m10_ratchet_config` | 0，45 通过 |
| `py -X utf8 -m unittest tests.test_arch_review tests.test_arch_v4_gates tests.test_arch_ratchet_anchor` | 0，35 通过 |
| `py -X utf8 -m unittest tests.test_ledger_read tests.test_ledger_split tests.test_ledger_recover tests.test_ledger_head` | 0，60 通过 |
| `py -X utf8 -m codist.arch headroom --json` | 0，158 个文件的路径和行数逐项与独立 `splitlines()` 复算一致；默认行限 400 |
| `py -X utf8 -m codist.arch check arch/ARCH-0001.md --json` | 0，`findings: []`；仅既有 `W_ARCH_BUDGET_UNCALIBRATED` 警告 |
| `git diff --check` | 0；有其他任务日志访问权限提示及既有换行符提示，无空白错误 |

首次使用 3.13.12 的临时环境时，两组涉及账本验证的命令因缺少 `Asia/Shanghai` 时区数据返回 1；之后在 3.12.9 下完整重跑，退出码以表内实测为准。

实测行数／硬上限：`arch` 169/400、`arch_headroom` 191/400、`ledger_core` 1070/1070、`ledger_shapes` 580/580、`ledger_store` 410/545、`ratchet_inputs` 327/400，均未超限。

`ledger/current.jsonl` 与 `ledger/HEAD.json` 验证前后 SHA-256 不变。未写账本、ARCH 或注册制品；未运行外部评审或宿主 Goal。
