# DRW-0021/T06 回归接线与收口

C-01…C-10 均退出 0。doctor 核对五个模块的导入规格与 ARCH 声明，回归覆盖缺模块、激活形状和角色边界、旧账本兼容性。两份文档按 DRW-0021 §5 和 §6 对齐。

## 命令与退出码

从仓库根执行，设置 `PYTHONPATH=src`、`PYTHONUTF8=1`、`PYTHONDONTWRITEBYTECODE=1`。本机 `py` 启动器未登记解释器，采集命令将 `py` 解析到现有 Python 3.12.9。每份日志首行是完整命令，末行是进程退出码。

| 步骤 | 命令 | 退出 | 日志 |
|---|---|---:|---|
| C-01 | `py -m unittest tests.test_worker_contract.Channels` | 0 | [C-01.out](run/C-01.out) |
| C-02 | `py -m unittest tests.test_worker_contract.Lifecycle` | 0 | [C-02.out](run/C-02.out) |
| C-03 | `py -m unittest tests.test_worker_contract.Submit` | 0 | [C-03.out](run/C-03.out) |
| C-04 | `py -m unittest tests.test_worker_contract.Activation` | 0 | [C-04.out](run/C-04.out) |
| C-05 | `py -m unittest tests.test_worker_contract.DryRun` | 0 | [C-05.out](run/C-05.out) |
| C-06 | `py -m unittest tests.test_worker_contract.Teaching` | 0 | [C-06.out](run/C-06.out) |
| C-07 | `py -m codist.closure check --milestone M6 --root tests/fixtures/review/p2-debt/closed` | 0 | [C-07.out](run/C-07.out) |
| C-08 | `py -m codist.doctor --skills` | 0 | [C-08.out](run/C-08.out) |
| C-09 | `py -m codist.ledger verify --schema --root tests/fixtures/audit/waived` | 0 | [C-09.out](run/C-09.out) |
| C-10 | `py -m unittest tests.test_worker_contract.Regression` | 0 | [C-10.out](run/C-10.out) |

事件形状、文档命令、worker 类型和 skill 清单另做定向复跑，共 91 项通过。[targeted.out](run/targeted.out)

C-08 的模块清单如下。

```text
worker 模块：channel_probe submit activation dry_run teaching
```

临时 ARCH 副本移除 `channel_probe` 后，doctor 退出 2，报告 `E_DOCTOR_MISSING` 和 `src/codist/channel_probe.py`。缺导入规格时同样退出 2 并点名 `teaching`。缺 ARCH 的夹具仍通过。

## 事件闭集对账

| 对象 | T06 前 | T06 后 |
|---|---|---|
| `EVENT_TYPES` / `SHAPES` | 42 / 42 | 42 / 42，新增与移除均为空 |
| `drawing.activated` | T03 已登记，角色仅 `supervisor` | 消费同一事件。正例落账，缺 `drawing`、`id` 或 `rev` 报 `E_LEDGER_SCHEMA` 且段字节一致，worker 追加报 `E_CAPABILITY` 并仅留拒绝事件 |
| `dispatch.started` / `dispatch.deferred` | 闭集及形状已登记，角色仅 `supervisor` | 补测试正例，`dispatch.deferred` 角色仍仅 `supervisor` |
| `GOOD` | 40 条，包含 `drawing.activated` | 42 条，与闭集等齐 |

排序后事件闭集的 JSON SHA-256 前后一致，为 `41bf1f58ba769c9ba10bf5471c8ed9713dd631a9fbf5f7b74fa27b10da24ae38`。C-09 复核 `grant.recorded` 与 `review.waived`，C-10 在临时副本核对账本字节。C-07 的 M6 夹具缺口为 0。

## 图纸与文档对账

| DRW-0021 §5 契约 | 操作指南 | 派工模板 | 与 §6 对应的回归 |
|---|---|---|---|
| 通道组四元组、按类型及默认配置、串行探针、首个通过、组和哈希、`deferred` 及权限 | `docs/WORKER.md:80` | `docs/DISPATCH-TEMPLATE.md:26` | C-01，AC-170/c1–c4 |
| 工具给三轴、固定四类阶段、提交四件套、`@2` 内容哈希、findings、review type、代码 `reviewing` | `docs/WORKER.md:92` | `docs/DISPATCH-TEMPLATE.md:25`、`docs/DISPATCH-TEMPLATE.md:28` | C-02/C-03，AC-167/AC-168 |
| 督导注册后激活、`(id,rev)` 幂等、旧版不能放行新版、未激活拒派、干跑豁免 | `docs/WORKER.md:114` | `docs/DISPATCH-TEMPLATE.md:27` | C-04/C-10，AC-175/c1–c5 |
| 干跑三轴、只读、激活与 current 豁免、回报绑定哈希与 `at`、`review=not_applicable` | `docs/WORKER.md:124` | `docs/DISPATCH-TEMPLATE.md:27` | C-05，AC-169 |
| M7 起教学增量、行号、冷启动基线及后续对比、教学债 owner 与到期 | `docs/WORKER.md:134` | `docs/DISPATCH-TEMPLATE.md:29` | C-06/C-07，AC-177 与 M6 夹具 |

实现入口为 `src/codist/doctor.py:725`，接缝回归为 `tests/test_worker_contract.py:3841`。图纸、ARCH、`drawings/REGISTRY.json`、根账本及 `reviews/P2-DEBT.json` 的校验摘要一致。未运行全量套件或 `arch check`，未写 Git。

STATUS: done

## r2

逐项处理 [T06 初评](../../C10-M7/DRW-0021/T06/codex-review.md) 的三条 P1 和一条 P2。

- W-10 恢复点名入口 `Regression.test_c1`。临时 ARCH 移除 `submit` 后，`doctor.check_skills` 报 `E_DOCTOR_MISSING`，路径为 `src/codist/submit.py`。见 `tests/test_worker_contract.py:3875`。
- W-11 按图纸使用 `drawing.activated` 缺 `drawing.rev` 的夹具。封套哈希、链序和时间戳均经测试核对，CLI 输出 `E_LEDGER_SCHEMA` 并退出 2。见 `tests/fixtures/m7/events-bad/ledger/current.jsonl:1` 和 `tests/test_worker_contract.py:3968`。
- doctor 在含 `src/codist` 的根缺 ARCH 时报告 `arch/ARCH-0001.md`，指出无法核对五个 worker 模块。轻量夹具仍通过。见 `src/codist/doctor.py:725` 和 `tests/test_worker_contract.py:3903`。
- 派工模板将评审和施工回执限定在施工轮。干跑由督导或工具仅写 `dispatch/<图>/dry-run.md`，记 `review=not_applicable`。见 `docs/DISPATCH-TEMPLATE.md:63`。

验证沿用 r1 的三个环境变量。本机 `py` 启动器未登记解释器，采集器用 Python 3.12.9 直接执行各日志首行的模块及参数。

| 步骤 | 结果 | 日志 |
|---|---|---|
| C-10 · Regression | 8 项通过，退出 0 | [r2-C-10.out](run/r2-C-10.out) |
| W-10 · Regression.test_c1 | 1 项通过，退出 0 | [r2-W-10.out](run/r2-W-10.out) |
| W-11 · ledger verify --schema | 如期拒绝，退出 2 | [r2-W-11.out](run/r2-W-11.out) |
| C-08 · doctor --skills | 列出五个模块，退出 0 | [r2-C-08.out](run/r2-C-08.out) |
| C-01…C-06 · 六个合同类 | 88 项通过，退出 0 | [r2-C-01-to-C-06.out](run/r2-C-01-to-C-06.out) |

STATUS: done

## r3

`doctor --skills --root` 在目标根含 `src/codist` 时逐个核对五个模块的 `.py` 文件。目标根没有该目录时回退到 `find_spec()`，无 `src/` 的轻量夹具仍通过。回归测试保留完整 ARCH，只删除目标根的 `submit.py`，断言退出 2 且 stderr 首行报告 `E_DOCTOR_MISSING: src/codist/submit.py`，消息点名 `submit`。

验证沿用 r1 的环境变量，使用本机 Python 3.12.9 执行日志首行所列参数。

| 命令 | 结果 | 日志 |
|---|---|---|
| `py -m unittest tests.test_worker_contract.Regression` | 9 项通过，退出 0 | [r3-regression.out](run/r3-regression.out) |
| `py -m codist.doctor --skills` | 列出五个模块，退出 0 | [r3-doctor-skills.out](run/r3-doctor-skills.out) |
| `py -m codist.doctor --skills --root <临时根>` | 首行报告 `E_DOCTOR_MISSING` 并点名 `submit`，退出 2 | [r3-doctor-missing-submit.out](run/r3-doctor-missing-submit.out) |

STATUS: done
