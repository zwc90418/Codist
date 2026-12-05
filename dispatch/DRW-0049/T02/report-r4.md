# DRW-0049 / T02 第四轮施工回执（rev8）

**`propose(continue)`**：三条复审偏差均有回归覆盖。指定十组共 154 项通过；实仓 ARCH 检查退出 0、无阻断，8 笔旧额度仍有效。

## 逐条对照

| 偏差 | 实现与复核 |
|---|---|
| 1．启动拒绝的配置仍能签额度 | `ratchet_inputs.effective_line_limit` 是启动与追加唯一的生效行限入口。它读取项目配置，从核验账本取得已注册锚，实测非豁免文件，再交给 `arch_review.resolve_line_limit`。新用例证明：实测 400、配置 399 时，启动以 `E_CONFIG` 拒绝，额度以 `E_LEDGER_SCHEMA` 拒绝，临时账本及 HEAD 字节不变；调高到 500 后，未获准的增长仍被拦下。 |
| 2．未登记工作副本冒充历史豁免 | 无注册锚按空基线；有锚则核对事件钉住的 ARCH 正文快照及其 marker，并核验基线快照和 `arch/ratchet.json` 的 SHA-256。工作副本手填 `{"owner":"x","lines":450}`、无事件时，显式 400 启动被拒；同一条目实走 `arch register` 后，即使注册事件已归档，启动也通过。三份文件分别改一字节均被拒。 |
| 3．占位阻断让旧行限判定漏出 | 首遍检查的额度回放已使用运行时行限，沿用原占位门追加结果，不再二次检查或替换 findings。锚 450、实测 451、配置 600、有效额度到 651 时，加 `--placeholder` 只多 `E_PLACEHOLDER_MISSING`。实测 651 仍仅有该占位阻断；涨到 652 后，真实的 `E_ARCH_RATCHET_GROWTH` 不被占位门吞掉。 |

已核验的账本扫描仍由同一实现负责读写两端；底层配置 JSON 读取复用原形状校验，不依赖通道加载。复查了改动接缝，未新增运行时导入环。

## 十组证据

本机 `py -0p` 未发现已登记解释器，使用本机 Python 3.12.9，保留 `-X utf8` 并设置 `PYTHONPATH=src`、`PYTHONDONTWRITEBYTECODE=1`。各组独立执行 `-m unittest <模块>`，均退出 0。

| 模块 | 通过 |
|---|---:|
| `tests.test_m10_ratchet_config` | 13 |
| `tests.test_m10_ratchet_engine` | 31 |
| `tests.test_arch_cli_json` | 10 |
| `tests.test_event_payload_shapes` | 22 |
| `tests.test_arch_schema_versions` | 18 |
| `tests.test_ledger_core_closure` | 6 |
| `tests.test_m10_grant` | 20 |
| `tests.test_arch_review` | 4 |
| `tests.test_arch_v4_gates` | 11 |
| `tests.test_arch_ratchet_anchor` | 19 |

`-m codist.arch check arch/ARCH-0001.md --json` 退出 0：`findings=[]`，`arch.line_limit=400`，仅有 `W_ARCH_BUDGET_UNCALIBRATED` 警告。保留并单独复跑实仓断言：seq 1418–1421、1424–1427 共 8 笔 `limit=400` 的旧额度，在各笔记录时刻以缺省和合法显式行限回放均有效。

补充：账本切段、HEAD、恢复与旧额度断言共 54 项通过。额外探测发现指定十组之外的存量失败：配置写入两条及 ARCH 注册夹具 `E_SAMPLE` 拒绝均以改前代码复现；段引用清单也报未改文件的存量引用。本轮未改这些测试或写入流程。

## 行数与边界

- 源码实际行数／上限：`agents_config.py` 372/410、`arch.py` 129/400、`arch_review.py` 351/400、`arch_headroom.py` 189/400、`ratchet_inputs.py` 295/400、`ledger_store.py` 396/545；`ledger_core.py` 未改，1046/1052。
- 测试实际行数：`test_m10_ratchet_config.py` 314、`test_m10_ratchet_engine.py` 607；`test_arch_cli_json.py` 未改，147。
- 改动限定于 rev8 写集。未写实仓账本、配置、注册产物或 Git；未运行 `scripts/review.py` 或启用宿主 Goal。
