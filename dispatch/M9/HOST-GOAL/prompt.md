# 任务 R1：停轮锚点与规则注入（宿主 Goal 与 codist 争权，治本）

你是 codist 仓库（`F:\codist`）的施工 worker。本单只做**交付面**的六个文件，约 30 行改动，不改任何门禁强度、不改错误码、不碰账本/图纸/PRD/ARCH。

## 背景（为什么要做）

DSH 宿主自带的 Goal（以及其它宿主的 `/goal`、Stop-Hook 自循环）与 codist 的常驻督导进程 `codist.supervisor` 抢方向盘：

- 宿主 Goal 只要没标完成就会**强行唤醒** agent。agent 派完工想等结果，被拽起来后只能 `Start-Sleep` 硬扛，于是终态通知在队列里积压（已实测）；
- 命中过夜熔断或四条禁区、本该停下来等人类时，宿主 Goal 认为「目标未完成」继续唤醒，诱发越权改文件；
- worker 会话误开 Goal 会写完 `report.md` 还不收尾。

根因之一是「怕停下来算违约」。本单就是让**工具自己宣告：此刻结束 Turn 是合规的**。

## 写集（只许改这些文件）

| 文件 | 改什么 |
|---|---|
| `src/codist/supervisor_queue.py` | 新增小函数 `delegate_anchor()` → 返回 `{"delegated_to": "codist.supervisor", "next_agent_action": "end_turn_and_wait_for_wake_without_host_goal"}`（常量式，不读环境、不读时钟） |
| `src/codist/supervisor.py` | `_queue()` 里那一行 stdout（**现第 327 行**，`print(json.dumps({**state.document(), ...}))`）把 `**supervisor_queue.delegate_anchor()` 并进去。该文件现 **396 行**、上限 400，**净增 0 行**（就地合并，别换行） |
| `scripts/dispatch_session.py` | `new` 子命令的 stdout JSON（现第 75 行）并进同两个字段 |
| `dispatch/M9/dispatch_worker.py` | 最终记录与 `<out>.channel.json` 里并进同两个字段 |
| `src/codist/worker.py` | 生成的 worker 提示词**首行**加一句：`禁止启用宿主 Goal / 自循环；本会话写完 report.md 就收尾。`（该文件 399 行，最多净增 1 行） |
| `src/codist/supervisor_wake.py` | `_push_wake()` 里推给当班 agent 的那句话（**现第 80 行**，`"Codist paused. Read " + WAKE_PATH.as_posix() + ...`）补三样东西：**绝对 root**、`at`、`sha256(packet)`；并加一句「收不到/校验不过就别动」。同一行内改，该文件现 **351 行**、上限 400，**净增 0 行** |
| `src/codist/doctor.py` | `RULES_BODY` 增一条硬规则（见下），`RULES_VERSION` 由 `1` 升到 `2` |
| `docs/DISPATCH-TEMPLATE.md` | ①自评审命令一律写 `cmd /c codex exec …` 或 `py -X utf8 scripts/review.py …`（**不写裸 `codex`**，见 D-CH13）；②模板「硬规矩」加两条：不建宿主 Goal、长程推进入队后结束 Turn |
| `tests/test_delegation_anchor.py` | **新建**：本单四条断言（见「验收判据」） |
| `tests/test_rules_injection.py` | 第 289 行硬写的 `RULES_VERSION_KEY: 1` 改为 `doctor.RULES_VERSION`（版本升级后它测的是 digest 不符，不该先撞版本号） |
| `tests/support.py` | 若套件统计常量因此变化，只改必要的两个常量，别顺手重排 |

`doctor.py` 的 `RULES_BODY` 新条目（照这个意思写，别写长）：

```
- 长程目标只由 codist.supervisor 持有：不启用宿主 Goal / `/goal` / 自循环；入队或派工后结束当轮 Turn，不 sleep 硬扛。
```

## 不许做

- 不改 `codist/supervisor-queue@1` 的定义本体（`state.document()` 一个键都不许动），只在 CLI 包装层加两个字段。
- 不动 `codist.next` 的输出、不动 `run/supervisor/wake.json` 的 schema（`codist/supervisor-wake@1` 已有消费者）。
- 不新增错误码、不改 `drawing_codes.py` / `codes.py`、不改门禁与 `next.py`。
- 不改 `ledger/`、`drawings/`、`prd/`、`arch/`、`dispatch/M9/SUPERVISOR-STATE.md`、`dispatch/M8/OPS-LOG.md`（这些由督导写）。
- 不跑全量套件（22 分钟，督导跑）；只跑下面的靶向用例与门禁。

## 步骤

0. **先红**：新建 `tests/test_delegation_anchor.py`，四条断言先跑成 `FAIL`（红），并记进 `run/gates.log`（只许用 `py -X utf8 -m unittest … 2>&1 | Tee-Object -Append` 追加，别手写这一行）。
1. 改 `supervisor_queue.py` + `supervisor.py`（`supervisor.py` 改完必须 `(Get-Content src/codist/supervisor.py).Count` 仍是 400）。
2. 改 `scripts/dispatch_session.py` + `dispatch/M9/dispatch_worker.py`。
3. 改 `src/codist/worker.py` 首句 + `src/codist/doctor.py`（`RULES_BODY` + `RULES_VERSION=2`）+ `tests/test_rules_injection.py` 那处字面量。
4. 改 `docs/DISPATCH-TEMPLATE.md` 两处。
5. 转绿：靶向用例全绿，再跑 13 道门禁（`--no-suite`）。
6. 自评审 → 按 findings 修 → 写 `report.md`。

## 验收判据（自评审 findings 必须引用其中一条，否则只能记 advisory）

1. `supervisor queue list` 的 stdout 是**单个 JSON 对象**，含 `"delegated_to": "codist.supervisor"` 与 `"next_agent_action": "end_turn_and_wait_for_wake_without_host_goal"`，且原有键（`schema`/`pending`/`active`/`ok` 等）一个不少、值不变。
2. `dispatch_session.py new` 的 stdout JSON 含同两个字段（用假 HTTP 探针，不发真实请求）。
3. `doctor.rules_body()` 含「宿主 Goal」与「结束 Turn」两个词，`doctor.RULES_VERSION == 2`；`codist.rules check` 对注入块仍能按版本报 STALE（既有用例不许改语义）。
4. `worker` 生成的提示词首行含「宿主 Goal」，且提示词其余内容不变。
5. 七个文件之外零改动（`git status --porcelain` 自己核一遍写进报告）。
6. `dsh_transport()` 拼出的推送句子里有**绝对 root 路径**、`at` 与 `sha256:`（对 `run/supervisor/wake_packet.json` 的字节哈希），
   且明确写着「校验不过就别动」。用一个假 push 夹具断言这句话的四个部分都在（不连真 DSH）。

## 证据命令

```powershell
$env:PYTHONPATH="F:\codist\src"; $env:PYTHONIOENCODING="utf-8"
py -X utf8 -m unittest tests.test_delegation_anchor tests.test_rules_injection tests.test_supervisor_queue tests.test_worker_channel 2>&1 | Tee-Object -Append run/gates.log
py -X utf8 -m codist.dispatch check-config 2>&1 | Tee-Object -Append run/gates.log
py -X utf8 dispatch/M9/gates.py --milestone M8 --no-suite 2>&1 | Tee-Object -Append run/gates.log
```

（`gates.py` 那一条会输出 13 道门禁的逐条 `exit=`，全 0 才算过。解释器若 `py` 不在 PATH，用交接书里的绝对路径 `python.exe`，并在报告里注明。）

## 两条硬约束（T06 的教训，别再犯）

1. **行数上限只能靠压缩或迁移，不许用让 AST 看不见的折叠语法**：把 `add_argument` 折叠进 `for` 循环会让 `enumerate_inventory` 数不到那些开关，
   能力棘轮会判成「删了存量能力」。要腾行数就把逻辑迁到别的模块，不要藏 API（D-CH21）。
2. **改动必须能被机器验到**：每条判据都要有一条可执行的 `run` 命令；「计划检查」不算检查。

## 自评审

评审由你自己发起，**用 `cmd /c codex` 或 `scripts/review.py`，不要写裸 `codex`**：

```powershell
py -X utf8 scripts/review.py --prompt-file dispatch/M9/HOST-GOAL/review-task.md --out dispatch/M9/HOST-GOAL/review-r1.md --model gpt-6.2-astra --timeout 1800
```

`review-task.md` 你按本单写（评审者只读；P0/P1 修完再复审，最多 3 轮；不许让评审者跑测试套件）。

## 交付

- `dispatch/M9/HOST-GOAL/report.md`：改了哪几个文件（逐行说明）、四条判据的证据、12 门禁结果、自评审轮次与结论、遗留项。**报告只能在评审落盘后写。**
- `dispatch/M9/HOST-GOAL/run/gates.log`：工具追加的原始输出。
