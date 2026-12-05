# DRW-0021/T03 施工收据

REQ-150 / AC-175 已接线。账本锁覆盖同键查找与追加。代码派工在 `requested` 落盘后校验图纸版本，通过才进入探针和启动。M8 tick 可直接调用 `activation.activate`，干跑分支归 T04。

## 命令与结果

从仓库根设置 `PYTHONPATH=src`。当前会话的 `py -3` 返回 `No installed Python found!`，PRD 机器块解码和测试改用本机 Python 3.12.9。下表的 `<python>` 对应各日志首行的同一个解释器。

| 判据 | 命令 | 退出码 | 日志 |
|---|---|---:|---|
| C-01 red | `<python> -m unittest tests.test_worker_contract.Activation` | 1 | `run/C-01-red.out` |
| C-02 green | 同上 | 0 | `run/C-02-green.out`（7 项） |
| AC-175/c1 | `<python> -m unittest tests.test_worker_contract.Activation.test_c1` | 0 | `run/AC-175-c1.out` |
| AC-175/c2 | `<python> -m unittest tests.test_worker_contract.Activation.test_c2` | 0 | `run/AC-175-c2.out` |
| AC-175/c3 | `<python> -m unittest tests.test_worker_contract.Activation.test_c3` | 0 | `run/AC-175-c3.out` |
| AC-175/c4 | `<python> -m unittest tests.test_worker_contract.Activation.test_c4` | 0 | `run/AC-175-c4.out` |
| AC-175/c5 | `<python> -m unittest tests.test_worker_contract.Activation.test_c5` | 0 | `run/AC-175-c5.out` |
| W-14 | `<python> -m unittest tests.activation.require_active.probe` | 0 | `run/W-14-schema.out` |
| 模块入口 | `<python> -m codist.dispatch activate --drawing-id DRW-0021 --revision 1 --at <at> --root <临时目录>` | 2 / 0 | `run/CLI-smoke.out` |
| 指定回归 | `<python> -m unittest` 加任务指定的 15 个类或模块，完整命令见日志首行 | 0 | `run/regression.out`（298 项） |

C-01 中，缺图纸绑定的代码派工实际调用了假 runner，触发 `RuntimeError not raised` 的断言。C-02 中，缺绑定或未激活的代码派工均得到 `E_DRAWING_NOT_ACTIVE`，账本只追加各自的 `requested`。W-14 中，缺 `drawing.rev` 的损坏链在派工读取时返回 `E_LEDGER_SCHEMA`，runner 调用次数为 0。

## 账本对照

| 操作 | 返回 / 判定 | 账本副作用 |
|---|---|---|
| 首次激活 `DRW-0021@1` | `seq=1`，`at=2026-11-20T00:00:00+08:00`，`payload={"drawing":{"id":"DRW-0021","rev":1}}` | 1 条激活 |
| 同键重放，传入晚 1 秒的 `at` | 返回首条事件，保留原始 `seq` 与 `at` | 段逐字节相同。归档后重放也返回首条 |
| 只有 rev1 激活 | rev1 放行。rev2 得到 `E_DRAWING_NOT_ACTIVE` | rev2 派工只有 `requested` |
| 单独激活 rev2 后重派 | 使用新派工 ID，runner 调用 1 次，退出 0 | 两条激活分别绑定 rev1、rev2 |
| worker 尝试激活 | `E_CAPABILITY` | 只有 `capability.denied` |

手工入口和模拟 tick 使用相同账本前态、actor 与固定的测试 UUID。原始事件 diff 只有 `at`（`+08:00` 的 `00:00:00` → `00:00:01`）及其派生的 `hash`。统一 `at` 并重算封套哈希后，规范 JSON 字节相同。具体 diff 见 `run/AC-175-c5.out`。

`drawing.activated` 原先不在事件闭集、能力表或形状表。现已加入闭集，`allowed_roles` 从空集变为 `{"supervisor"}`，顶层必填 `drawing: dict`，深层仅接受图号与正整数版本。`dispatch.requested/started/deferred/ended` 的允许角色仍为 `supervisor`。

## 额外核验

- 只读独立评审命令退出 1。Windows 拒绝初始化评审进程，见 `run/review-attempt.out`。
- 额外的 `tests.test_event_payload_shapes` 检查退出 1。已有正例表缺 `dispatch.started` 和 `dispatch.deferred`，两条缺项在 T03 前已存在，见 `run/extended-shapes.out`。T03 补了新增激活事件的正例，W-14 单独运行通过。

## r2

- **P1-1 图号绑定**。代码派工写入 `requested` 后先核对目标图号与 `drawing_id`。即使 `DRW-0021@1` 已激活，目标 `DRW-0022/T03` 或 `DRW-0022` 也返回 `E_DRAWING_NOT_ACTIVE`。两次拒绝均只留下各自的 `requested`，runner 调用 0 次。
- **P1-2 注册前置**。锁内从已校验账本查找精确匹配的 `drawing.validated`，再追加新激活。同键已有激活继续返回原事件。夹具以 validator 预置注册记录，c3 验证归档中的注册也可放行。仅有同图其他版本和其他图同版本时，激活拒绝且账本字节保持一致。
- **W-06 CLI 缺参**。在解析前检查 `--drawing-id`、`--revision`、`--at`。缺任一项时向 stderr 报 `E_FIELD_MISSING` 并退出 2。

| 核验 | 结果 | 日志 |
|---|---|---|
| 三项新增测试 re-red | 退出 1。错误图号实跑两次 runner，未注册版本被激活，缺参返回 `E_USAGE` | `run/r2-re-red.out` |
| `Activation` 与 AC-175/c1–c5 | 10 项通过，c1–c5 各自运行也通过 | `run/r2-Activation.out`、`run/r2-AC-175-c1.out` 至 `run/r2-AC-175-c5.out` |
| `Stage`、`test_dispatch_events` 与 W-14 | 46 项通过，W-14 单独运行通过 | `run/r2-Stage-dispatch_events.out`、`run/r2-W-14-schema.out` |
| r1 指定回归 | 298 项通过。首次运行定位到 Events、Budget、Channels 共用的 r1 激活夹具缺预置注册 | `run/r2-regression-green.out`、`run/r2-regression.out` |
| CLI smoke | 根账本已校验的 `DRW-0021@2` 注册为 seq 251。临时账本副本上，缺 `--revision` 退出 2，副本字节保持一致。带 rev2 退出 0，追加 seq 293。根账本哈希核对一致 | `run/r2-CLI-smoke.out` |

只读自查覆盖三处修复、锁内同键重放和 legacy 兼容。手工 CLI 按本轮约定处于督导工具上下文，worker API 仍由能力表拒绝。如部署允许 worker 在可写账本的进程中调用该 CLI，最小改法是由受信任的启动器先验证调用者的 supervisor 身份，再进入激活逻辑。Astra 独立复审因 Windows 拒绝初始化 app-server 未出结论，见 `run/r2-review-attempt.out`。

## r3

- **既有激活也须注册**。`require_active`、`is_active` 和 `activate` 同键重放共用图号与版本精确匹配的 `drawing.validated` 判据。仅有 r1 遗留激活时，读取、激活重放及代码派工均被拒绝。派工只留下 `requested`，runner 调用 0 次。补齐注册后，激活重放返回原事件，账本字节不变，新 ID 的派工成功。
- **无三轴派工仅可重放**。空账本或账本中只有其他 ID 的历史时，`once` 返回 `E_DISPATCH_NO_STAGE`，runner 调用 0 次，账本无新增事件。同 ID 的 legacy `requested → ended` 返回 `duplicate`，账本逐字节不变，探针、runner 和时钟均未调用。
- **W-14**。validator 先注册、supervisor 再激活，直接调用 `require_active` 确认合法事件可读。随后删除激活的 `drawing.rev` 并重算封套哈希，直接读取返回 `E_LEDGER_SCHEMA`，损坏后的账本字节保持不变。r2 的派工断言只覆盖 `once` 的前置账本读取。

| 核验 | 结果 | 日志 |
|---|---|---|
| `Activation` 与 AC-175/c1–c5 | 11 项通过，c1–c5 单跑通过 | `run/r3-Activation.out`、`run/r3-AC-175-c1.out` 至 `run/r3-AC-175-c5.out` |
| legacy、W-14、`Stage` 单跑 | 分别通过 3、1、10 项 | `run/r3-legacy-dispatch.out`、`run/r3-W-14-schema.out`、`run/r3-Stage.out` |
| `Stage` + `test_dispatch_events` | 46 项中 25 项通过，21 项受旧夹具影响 | `run/r3-Stage-dispatch_events.out` |
| r1 指定回归 | 299 项中 275 项通过，24 项受旧夹具影响 | `run/r3-regression.out` |

后两组以日志末次运行计。`tests/test_dispatch_events.py` 有 21 项、`tests/test_m6_review.py` 有 3 项仍以无三轴 spec 发起新派工，触发 `E_DISPATCH_NO_STAGE`。这两个文件超出本轮改动范围，回归全绿需要把旧夹具迁移到显式三轴和 `expected_stage`。`py` 未找到解释器，日志使用本机 Python 3.12.9。

## r4

- **收窄新派工门禁**。`once` 遇到无三轴 spec 时先查同 ID 历史。新请求带 `drawing_id`，或 `target` 以 `DRW-` 开头时，拒绝并返回 `E_DISPATCH_NO_STAGE`。带图号和版本的代码夹具、仅有 `DRW-0021/T03` 或 `DRW-0021` 目标的夹具均验证 runner 调用 0 次、账本无新增事件。
- **通用派工恢复**。普通目标的无三轴新派工正常记录 `requested → started → ended`。历史 `requested → ended` 回放仍返回 `duplicate`，账本字节保持一致，也没有新增 `started`。
- **评审门回归夹具**。首次 r1 指定回归中，三个通用评审门用例的 `DRW-9901/T01` 目标触发了代码派工门禁。将这三处用例的派工目标改为 `T01` 后，原有豁免、P1/P2 和共享判据断言全通过。

| 核验 | 结果 | 日志 |
|---|---|---|
| `tests.test_dispatch_events` | 36 项通过 | `run/r4-dispatch_events.out` |
| `Stage` + `Activation` | 21 项通过 | `run/r4-Stage-Activation.out` |
| 代码拒绝、历史回放、评审门 | 5 项通过 | `run/r4-code-legacy-review-gates.out` |
| r1 指定回归 | 299 项通过 | `run/r4-regression.out`（末次运行） |

`py` 未找到解释器，验证使用本机 Python 3.12.9。

## r5

- **target 规范化**。`_looks_like_code_task` 在检查 `DRW-` 前缀前调用 `strip()`，与激活前的图号比较及影响面、收口检查的目标解析采用相同的去空白规则。`parse_spec` 继续保留原始 `target`，以维持账本字段和既有重放指纹。
- **空白旁路**。新增 `target=" DRW-0022/T03"` 且无 `drawing_id`、无三轴的测试。修复前未抛出 `DispatchError`。修复后返回 `E_DISPATCH_NO_STAGE`，runner 调用 0 次，账本无新增事件。
- **跨图绑定**。`target="DRW-0022/T03"`（含前导空白变体）与 `drawing_id="DRW-0021"` 组合仍返回 `E_DRAWING_NOT_ACTIVE`。每次仅追加 `requested`，runner 调用 0 次。

| 核验 | 结果 | 日志 |
|---|---|---|
| 空白旁路 red | 1 项失败，复现未拦截 | `run/r5-red.out` |
| `tests.test_dispatch_events` | 37 项通过 | `run/r5-dispatch_events.out` |
| `Stage` + `Activation` | 21 项通过 | `run/r5-Stage-Activation.out` |
| r1 指定的 15 个类或模块 | 300 项通过 | `run/r5-regression.out` |

`py` 未找到解释器，本轮使用 Python 3.12.9。

## r6

- 派工分流、图号解析和激活绑定比较统一将目标图号转为大写。账本与重放指纹仍使用原始 `target`。
- `drw-0022/T03` 和 `DrW-0022/T03` 在无图号绑定、无三轴时返回 `E_DISPATCH_NO_STAGE`。runner 调用 0 次，账本无新增事件。
- `drw-0022/T03` 绑定已激活的 `DRW-0021` 时返回 `E_DRAWING_NOT_ACTIVE`，仅追加 `dispatch.requested`，runner 调用 0 次。普通 `T01` 与 `offline` 仍可无三轴派工。

| 核验 | 结果 | 日志 |
|---|---|---|
| 大小写旁路 red | 2 个测试复现旁路，退出 1 | `run/r6-red.out` |
| `tests.test_dispatch_events` | 38 项通过 | `run/r6-dispatch_events.out` |
| `Stage` + `Activation` | 21 项通过 | `run/r6-Stage-Activation.out` |
| r1 指定的 15 个类或模块 | 301 项通过 | `run/r6-regression.out` |

`py` 未找到解释器，本轮使用 Python 3.12.9。

## r7

- 派工分流、跨图绑定与收口检查共用目标规范化。去掉首尾空白、把反斜杠转为斜杠，再按第一段解析大写图号。账本与重放指纹记录原始 `target`。
- 影响面门仍按完整的 `DRW-xxxx` 或 `DRW-xxxx/Txx` 识别任务范围。
- 无图号绑定、无三轴时，`DRW-0022\T03` 与 `DRW-0022/T03/extra` 返回 `E_DISPATCH_NO_STAGE`，`DRW-0022 /T03` 返回 `E_FIELD_OUT_OF_RANGE`。三例 runner 均调用 0 次，账本无新增事件。
- 绑定已激活的 `DRW-0021@1` 时，指向 `DRW-0022` 的反斜杠和多段目标返回 `E_DRAWING_NOT_ACTIVE`，仅追加 `dispatch.requested`。首段含空格的目标返回 `E_FIELD_OUT_OF_RANGE`，账本无新增事件。两类拒绝均无 `started`，runner 调用 0 次。
- `DRW-0021/T03` 绑定已注册并激活的 `DRW-0021@1` 后放行，runner 调用 1 次，写入完整派工事件。

| 核验 | 结果 | 日志 |
|---|---|---|
| 反斜杠与首段空格 red | 复现旁路，退出 1 | `run/r7-red.out` |
| `tests.test_dispatch_events` | 39 项通过，退出 0 | `run/r7-dispatch_events.out` |
| `Stage` + `Activation` | 23 项通过，退出 0 | `run/r7-Stage-Activation.out` |
| r1 指定的 15 个类或模块 | 302 项通过，退出 0 | `run/r7-regression.out` |

`py` 未找到解释器，本轮使用 Python 3.12.9，设置 `PYTHONPATH=src`。


## r8

- 派工分流、影响面和收口共用目标规范化。先去掉首尾空白并统一斜杠，再剥去可重复的前导点路径。合法目标按首段解析图号，账本仍保存原始目标。
- 无三轴、无图号绑定时，`./DRW-0022/T03` 与 `.\DRW-0022/T03` 返回 `E_DISPATCH_NO_STAGE`。绝对路径、内部点段和首段不合法的图纸路径返回 `E_FIELD_OUT_OF_RANGE`。这些拒绝用例均未调用 runner，账本无新增事件。
- 图号不匹配返回 `E_DRAWING_NOT_ACTIVE`。`./DRW-0021/T03` 匹配已注册且激活的 `DRW-0021@1` 时通过激活门，调用 runner 一次并写入完整派工事件。已完成历史派工的精确匹配仍支持只读重放。

| 核验 | 结果 | 日志 |
|---|---|---|
| `tests.test_dispatch_events` | 39 项通过 | `run/r8-dispatch_events.out` |
| `Stage` 与 `Activation` | 24 项通过 | `run/r8-Stage-Activation.out` |
| r1 指定的 15 个类或模块 | 302 项通过 | `run/r8-regression.out` |

`py` 未找到解释器，验证使用本机 Python 3.12.9，并设置 `PYTHONPATH=src` 和 `PYTHONUTF8=1`。r1 回归首次运行发现历史只读重放受影响，恢复兼容后复跑通过。

## r9

- 统一入口对 `target` 去除首尾空白，再拒绝冒号、反斜杠、以 `.` 或 `/` 开头的目标，以及包含空段、`.` 或 `..` 段的目标。上述规则在 `DRW-` 与 legacy 分流前返回 `E_FIELD_OUT_OF_RANGE`。
- 盘符相对路径、盘符绝对路径、`file:` 前缀及点路径的用例均断言 runner 调用 0 次、账本无新增事件。有效且已激活的 `DRW-0021/T03` 及 legacy 目标 `T01`、`offline` 继续通过。

| 核验 | 结果 | 日志 |
|---|---|---|
| 非法目标 red | 修复前 11 个子用例失败，退出 1 | `run/r9-red.out` |
| `tests.test_dispatch_events` | 39 项通过，退出 0 | `run/r9-dispatch_events.out` |
| `Stage` 与 `Activation` | 24 项通过，退出 0 | `run/r9-Stage-Activation.out` |
| r1 指定的 15 个类或模块 | 302 项通过，退出 0 | `run/r9-regression.out` |

`py` 未找到解释器，验证使用本机 Python 3.12.9，设置 `PYTHONPATH=src` 和 `PYTHONUTF8=1`。

STATUS: done
