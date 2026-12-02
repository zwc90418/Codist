# DRW-0048/T01 run6 收据

**待补全量结果。** `astra-r4` 已通过，run6 三个专项套件共 56 项通过；全量测试尚未返回最终结果，不把专项结果记为全量结果，不据此创建 `report.md`。

对象：M10A / T01（REQ-201、AC-227；REQ-184 最窄只读接缝），`drawings/DRW-0048.md` rev3。`drawing_hash=fbfb0ce202033c1193163cce6b7e0d1c4bf90cfc31b2a53275637c8bdd3e0b44`；`ledger/current.jsonl:1316` 为 `drawing.validated`，`:1317` 为 `task.activated`，`:1318` 为 `drawing.activated`。

## 交付行

| 实现或测试位置 | T01 前序交付的改动 |
|---|---|
| `src/codist/grant.py:31`、`src/codist/grant.py:140`、`src/codist/grant.py:150`、`src/codist/grant.py:187`、`src/codist/grant.py:220` | 授权 `record/list/revoke` 与 CLI；仅 supervisor 持合法凭据可经账本写入，`list` 只读并支持过滤、冲突定位和可执行修复提示，新撤销精确指向授权的十进制 seq。 |
| `src/codist/grant.py:50`、`src/codist/grant.py:61`、`src/codist/grant.py:89` | 列表和分配共享时点投影；十进制不回退，旧精确引用优先于 `cause_seq`，最后合并两字段的旧授权串，唯一命中才撤。旧候选按撤销自身的 `seq` 与 `at` 固定，查询 `now` 只控可见性。 |
| `src/codist/ledger_shapes.py:365`、`src/codist/ledger_shapes.py:402`、`src/codist/ledger_shapes.py:420`、`src/codist/ledger_shapes.py:484` | 权威形状表深验 `grant.recorded.scope`、`drawing.closed.basis`、`task.blocked.block_code_table` 三个可选扩展，保持旧必填集与无扩展历史记录。 |
| `src/codist/arch_ratchet.py:143`、`src/codist/arch_ratchet.py:156` | `allocation_valid` 只读校验绑定授权：封套和 payload 均为 `arch/ARCH-0001`，严格整数版本一致，且为未到期、未撤销的 `ratchet_headroom@1`。 |
| `src/codist/arch_ratchet.py:181`、`src/codist/arch_ratchet.py:193` | 注册门保留逐候选旧判据，旧精确引用或 `cause_seq` 各自能否决候选；十进制只认目标 seq。注册不依赖新投影，不因无关异常撤销而清空授权。 |
| `tests/test_m10_grant.py:31`、`tests/test_m10_grant.py:86`、`tests/test_m10_grant.py:177`、`tests/test_m10_grant.py:207` | 固定时钟和临时真实账本；C-02 验生产读侧，旧授权串用两种字段验候选时点固定，W-10 分验布尔拒绝和注册错误码。 |
| `tests/test_m10_grant.py:245`、`tests/test_m10_grant.py:258`、`tests/test_m10_grant.py:286`、`tests/test_m10_grant.py:299`、`tests/test_m10_grant.py:316`、`tests/test_m10_grant.py:467` | 覆盖封套布尔版本、仅 scope 不符、矛盾旧引用、无关十进制异常、真实历史形状和账本入口拒绝。 |

`W-10` 的分配 `False` 与旧注册门 `E_ARCH_RATCHET_GROWTH` 是两项独立证据（`tests/test_m10_grant.py:217`）；冻结的 `tasks[*].expected` 未改（`E_REVISION_DROPS_ACCEPTED`），语义落在 `D-04.shape` 与 `steps`（`drawings/DRW-0048.md:583`）。

## 测试证据

在仓库根用 `PYTHONPATH=src`、`PYTHONDONTWRITEBYTECODE=1` 和 `py -X utf8` 执行；启动器默认未找到解释器（退出 112，未运行测试），用既有 `run/run4-python` 令 `py` 选中 Python 3.12.9 后启动全量，并分别运行三个专项。输出路径相对于本收据。

| 命令 | 退出码 | 结果 | 输出 |
|---|---:|---|---|
| `py -X utf8 -m unittest tests.test_m10_grant -v` | 0 | `Ran 19 tests`，`OK` | `run/run6-grant-suite.out` |
| `py -X utf8 -m unittest tests.test_event_payload_shapes -v` | 0 | `Ran 18 tests`，`OK` | `run/run6-payload-regression.out` |
| `py -X utf8 -m unittest tests.test_arch_ratchet_anchor -v` | 0 | `Ran 19 tests`，`OK` | `run/run6-ratchet-anchor.out` |
| `py -X utf8 -m unittest -v tests.test_m10_grant tests.test_event_payload_shapes tests.test_arch_ratchet_anchor`（run5） | 0 | `Ran 56 tests`，`OK` | `run/run5-14-combined-q5.out` |
| `py -X utf8 -m unittest discover -s tests -t .`（run6） | 待取 | 未取得 `Ran N tests` 和最终状态；当前输出文件里的退出前错误属于首个启动尝试，不是全量结果 | `run/run6-full-suite.out` |

run5 修前反例：`run/run5-red-counterexamples.out`，退出 1，`Ran 7 tests`、`FAILED (failures=4, errors=1)`；`output_sha256=91b49282004a036fa6e1fd6471729604d5bd5b4400c43127d33218daa2f6ab73`。

## 评审计数

| 原件 | 结论 | P0 | P1 | P2 | P3 |
|---|---|---:|---:|---:|---:|
| `astra-r1.md:1` | fail | 0 | 4 | 3 | 0 |
| `astra-r2.md:1` | fail | 0 | 4 | 1 | 1 |
| `astra-r3.md:1` | fail | 0 | 4 | 1 | 0 |
| `astra-r4.md:1` | pass | 0 | 0 | 0 | 0 |

## 边界

- 未做：REQ-184 完整写侧（`ratchet.allocated`）、额度计算与结算、历史基线重算、`grant` 独立 inbox。`src/codist/supervisor_queue.py:194` 与 `src/codist/supervisor_judge.py:97` 的十进制撤销消费另立迁移任务。
- run6 没碰生产代码 `src/`、测试 `tests/`、图纸 `drawings/`、账本 `ledger/`、`prd/`、`arch/`、`reviews/`、评审原件、计划或队列；`draft.md` 未改。只取测试证据、写回执，没执行 Git 写操作。
- `run/run5-11-write-set.out` 的路径限定 `git status` 只证明四条指定路径当时的状态：`arch_ratchet.py`、`ledger_shapes.py` 已修改，`grant.py`、`test_m10_grant.py` 未跟踪；run6 的只读复核一致。不证明全仓写集排他性。
