# DRW-0049 rev1 / T01 施工回执

结论：额度引擎、账本载体和棘轮消费已实现，T01 两条离线证据通过；写入时的授权引用核验、真实临时映射事件及既有形状回归夹具仍需督导处理，不报全绿。

## 改动清单

| 路径 | 实测行数 / 上限 | 变化 |
| --- | ---: | --- |
| `src/codist/arch_headroom.py` | 86 / 400 | 新建纯额度及配置判定模块 |
| `src/codist/ledger_core.py` | 984 / 994 | 979 → 984（+5），登记事件、写者能力、回读角色检查 |
| `src/codist/ledger_shapes.py` | 551 / 552 | 540 → 551（+11），登记字段闭集和深校验 |
| `src/codist/arch_ratchet.py` | 384 / 400 | 345 → 384（+39），按已核验流水消费同文件额度 |
| `tests/test_m10_ratchet_engine.py` | 231 | 新建，临时源码、临时账本和固定时钟 |

## 证据

按派工设置 `PYTHONPATH` 为工作区 `src`、`PYTHONIOENCODING=utf-8`，另设 `PYTHONDONTWRITEBYTECODE=1`。系统 `py.exe` 未发现解释器，以下 `py` 在验证进程中指向本机 Python 3.12.9，未改系统配置。

```text
py -X utf8 -m unittest tests.test_m10_ratchet_engine  # 退出 0，10 项通过
py -X utf8 -m unittest tests.test_m10_grant  # 退出 0，20 项通过
py -X utf8 -c "from pathlib import Path; files = ('arch_headroom', 'ledger_core', 'ledger_shapes', 'arch_ratchet'); caps = (400, 994, 552, 400); measured = [len(Path(f'src/codist/{name}.py').read_text(encoding='utf-8').splitlines()) for name in files]; print(dict(zip(files, measured))); assert all(lines <= cap for lines, cap in zip(measured, caps))"
{'arch_headroom': 86, 'ledger_core': 984, 'ledger_shapes': 551, 'arch_ratchet': 384}  # 退出 0；PowerShell Get-Content 复量相同
py -X utf8 -m unittest tests.test_m10_ratchet_engine.Engine  # C-01 退出 0，7 项通过
py -X utf8 -m unittest tests.test_m10_ratchet_engine.Policy  # C-02 退出 0，3 项通过
py -X utf8 -m unittest tests.test_arch_review tests.test_arch_v4_gates tests.test_arch_ratchet_anchor  # 退出 0，34 项通过
py -X utf8 -m unittest tests.test_event_payload_shapes tests.test_arch_review tests.test_arch_v4_gates tests.test_arch_ratchet_anchor  # 退出 1，4 个 error、1 个 failure 均因既有 GOOD 缺新事件正例
py -X utf8 -m codist.arch check arch/ARCH-0001.md --json  # 退出 2，仅 ledger_core.py、ledger_shapes.py 为 E_ARCH_RATCHET_GROWTH
```

## 合同对照

| 图纸项 | 实现及证据 |
| --- | --- |
| D-01 / `arch_headroom#headroom` | `resolve_limit` / `validate_arch_section` 默认 400，显式错值及低于注入下界给 `fix`；`ceiling` / `headroom` 以生效行限算。C-01 覆盖 +50% 与单次 +100% 边界，C-02 覆盖实测行数、固定历史 400 口径、存量豁免和临时层归属。模块不读盘、不读账本、不写事件。 |
| D-05 / `ledger_core#validate_payload` | 事件闭集、仅 `supervisor` 能力、payload 校验入口齐备；C-01 验证越权留痕及回读拒绝伪造角色。 |
| D-06 / `ledger_shapes#ratchet.allocated` | 四个必填字段、一个可选字段；拒绝额外键、非法 POSIX 路径、布尔伪整数、倒序额度、非正引用及坏里程碑。不改 `GRANT_SCOPE_FIELDS`。 |
| D-07 / `arch_ratchet#check_repository` | 实测用源码 `splitlines()`；同文件最新可见额度交 `allocation_valid` 核验。引用须指向时间和序号均在前的已核验授权；覆盖起点且未超 `to` 才放行。C-01 覆盖锚内外、超额、未来记录、到期、撤销及错误引用；基线字节未改。 |
| D-08 / `created` / C-01、C-02 | 三个声明的 `Engine.test_allocation_*` 方法逐字保留；`Engine` 用真实写入、核验和读取，`Policy` 注入配置、历史基线与层清单；不依赖 T02/T03。 |
| `declarations.writes` / `modified` / `must_not` | 仅五个实现或测试文件及本回执变更；未写生产账本、基线、配置或 Git，未启动评审。 |

## 已知项

- `Ledger.append` 现有历史钩子仅覆盖派发和特定任务生命周期（`src/codist/ledger_store.py:327`，不在写集）。结构合法但引用缺失、前指或 scope 不符的分配可以作为原始事件落盘，但回放一律不授予额度。若要求在追加发生前拒绝，需授权扩展该历史钩子并补反例。
- 当前事件闭集中尚无 `arch.module.provisional`，本单只允许新增 `ratchet.allocated`。已验证「新模块只能挂既有层」，未造事件或测试标签代替真实临时映射；c5 的事件证据、ARCH 中 `planned → existing`、拆分债和冻结均留督导处理。配置入口及打印归 T02，七条 PRD 端到端用例归 T03。
- `tests/test_event_payload_shapes.py:43` 的 `GOOD` 仍缺一条新事件正例。该文件不在写集；需督导授权补正例并重跑该组。
- 仅 `ledger_core.py`、`ledger_shapes.py` 需要处理本轮实测增长，`arch_ratchet.py` 未跨固定 400。`ledger_core.py` 的 984 行高于默认行限 400 对应的绝对单次授权上限 800；正式记分配前需确认生效行限与历史超限文件的适用口径，不能以通用追加绕过额度算术。
