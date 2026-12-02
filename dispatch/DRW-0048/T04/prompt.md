# DRW-0048/T04：开图前预检 `doctor --preflight`、派工器注入仓外 TEMP、运行时行限

你是本仓施工 worker（codex，`gpt-6.2-sol`，effort high，`-s workspace-write`）。本班职责：只做 **T04**，范围 **REQ-192 / AC-218**；不碰其它任务、不改图纸/账本/PRD/ARCH/评审、不 Git、不自评审。

## 事实（开工先复核）

- `drawings/DRW-0048.md` 机器块：`drawing_id=DRW-0048`、`revision=4`（`drawing.validated` seq 1321）、`milestone=M10A`、T04 `depends_on=["T01"]`；T01 已受理（`task.completed` seq 1329、`task.accepted` seq 1330）。
- `PRD-0001 rev51`（seq 1304）、`ARCH-0001 rev52`（seq 1306）。
- `REQ-192` 正文：`prd/PRD-0001.md:2365`；`AC-218` 三条 case：`prd/PRD-0001.md:6567-6585`；T04 的 C-01…C-05 见 `drawings/DRW-0048.md` 的 T04 `steps`。
- 现行规模实测（`ratchet_inputs.read_text().splitlines()`）：`doctor.py` 1061、`worker.py` 403、`tests/test_m10_preflight.py` 49。
- **`tests/test_m10_preflight.py` 已存在**：T01 落的 `class ProtectedScan`（2 条用例，锁 `run/` 运行时 ACL 错误容忍）。**不许删、不许改这两条断言**；本班在其后追加 `class Preflight`。
- 已知存量债：`arch check` 现在红（`drawing.py` 1519→1650、`closure.py` 1438→1476、`ledger_shapes.py` 443→517、`worker.py` 403 未入基线）。**与本班无关**：不许改 `arch/ratchet.json`，不许为让检查变绿而删代码或拆模块；督导会在收口前统一登记新基线并在 `status.md` 记账。

## 要做的事（三件，严格按图）

### 1. `src/codist/doctor.py`：`--preflight worker|supervisor` 八项检查

- CLI 形式按图：`py -X utf8 -m codist.doctor --preflight worker`（flag，加入既有 `--skills/--rules/--worker-cards` 那组互斥；`--json` 输出结构化结果；`--root` 生效）。
- 判据函数独立于 CLI，供 `worker.py` 直接 import：
  `doctor.preflight(root, mode, *, now=None, line_limit=None) -> dict`
  返回 `{"mode": "worker|supervisor", "ok": bool, "line_limit": {"value": int, "source": "config|default"}, "checks": [{"id","code","ok","detail","fix"}, ...]}`。
- 八项（顺序固定、id 稳定）：
  1. `interpreter`：解释器 ≥ 3.12 且 `zoneinfo.ZoneInfo("Asia/Shanghai")` 可用（tzdata）。
  2. `temp`：仓外可写 TEMP —— `tempfile.gettempdir()` 存在、可写，且**不在仓库根内**。
  3. `git-worktree`：codex 的 Git 工作树可用 —— `git -C <root> rev-parse --is-inside-work-tree` 成功且无 merge/rebase 进行中。**只读命令，禁止任何 Git 写**。
  4. `review-model`：评审模型 —— 生效配置里 `review` 至少一组，其 `channel` 可执行文件在 PATH 中（用 `channel_probe` 既有能力，不要另写探针）。
  5. `wake-packet`：遗留唤醒包 —— `run/supervisor/wake_packet.json` 存在即失败，fix 给「归档/删除该文件」的具体命令。
  6. `drawing-pin`：图纸漂移与活动 pin —— `drawing.activated` 的活动图与版本，和 `drawings/<id>.md` 正文 `revision` 一致。
  7. `future-event`：未来时间事件 —— 任何账本事件 `at` 超过 `now + 容差` 即失败；容差写常量并在 detail 里写出实际值、超限事件 seq。
  8. `write-set-margin`：写集余量 —— 下一个任务的写集文件逐个与 `arch.line_limit` **生效值**比；已超限即失败，未超限则余量进 detail。
- 失败统一拒绝码 **`E_FIELD_OUT_OF_RANGE`**（AC-218/c2/c5 明确用它）。detail 必须写「哪一项、哪个对象、实测值与阈值、怎么修」；fix 必须是可执行命令或明确动作，不许写「请检查」。
- `arch.line_limit` 生效值：先读项目层 `.codist/agents.json` 的 `arch.line_limit`（JSON 正整数，形如 `{"arch":{"line_limit":N}}`），缺省回退 `arch_ratchet.LINE_LIMIT`（400）；`source` 记 `config`/`default`。**不要改 `.codist/agents.json`，不要动 `agents_config.py` 的 section 闭集**（`arch` 段的正式注册归 REQ-184；本班只读 + 回退）。
- `supervisor` 模式共用同一套八项判据，只改「缺省写集/通道对象」的取值来源与 detail 文案；**不许写两份实现**。

### 2. `src/codist/worker.py`：预检前置 + 运行时行限 + 子进程 TEMP + 显式目标

- 在 `_prepare()` 里，route 已算出、`_config(root)`/选组/`probe` **之前**调用 `doctor.preflight(root, "worker", ...)`；`ok=False` → 抛 `WorkerError("E_FIELD_OUT_OF_RANGE", …)`，并保证：**不选组、不探通道、不 spawn 子进程、不写任何 `dispatch.*` 事件**（这就是「不扣次数」的可观测含义）。
- 写集余量只用 `preflight` 返回的 `line_limit` 生效值，不许在 `worker.py` 再写一处 400。
- 子进程 TEMP：spawn 前后对 `os.environ` 的 `TEMP`/`TMP`/`TMPDIR` 做「保存 → 指到仓外每轮目录 → `finally` 恢复」；目录建在系统 temp 下、不在仓内；父进程结束后必须恢复原值。**只许改 `worker.py`**：`channel_adapter.py`、`process_tree.py` 不在写集（`ExecRequest` 没有 env 字段，不许扩它）。
- `--dispatch-target <DRW>/<T>`：新增 flag，从 `dispatch/M9/redispatch-list.json`（T03 的交付，本班**还没有真文件**）挑出该项作为派工目标；与 `--target` 同时给 → `E_FIELD_OUT_OF_RANGE`（二选一，文案要说清）。清单形状以本图 T03 段（D-04 + `steps`）为准：**开工先读图纸 T03 段**，按图里已声明的字段实现，**不要自创字段名**；若图纸只定到「逐项列 drawing_id/task_id/revision、写集摘要、阻塞码与码表版本及拒绝理由或建议动作」这类散文，则只实现「按 drawing_id/task_id 精确匹配 + 只读其余字段」，并在 `draft.md` 里逐字列出你采用的最小字段集与理由，供 T03 对接与评审核对。
- 本文件是密集单行风格，跟随既有风格；但新增逻辑可读性优先，别为省行把两条判据塞进一行。

### 3. `tests/test_m10_preflight.py`：离线套件（在 `ProtectedScan` 之后追加 `class Preflight`）

方法名**逐字**照 AC-218 / 图纸 T04 `steps`，一个都不能改名：

- `test_preflight_reports_each_item`（c1）：八项各构造一个坏环境，逐项断言 `code == "E_FIELD_OUT_OF_RANGE"`、detail 指到该项、fix 非空；并断言 `--json` 结构化输出可被派工器消费（字段集固定）。
- `test_preflight_blocks_channel`（c2）：进真实 `worker.run` 入口（`worker.main(["run", ...])` 或 `_prepare`），把 `channel_adapter.probe`、`channel_adapter.execute` / `_execute`、`subprocess` 换成「一调用就失败」的哨兵，强制某项预检失败；断言 `E_FIELD_OUT_OF_RANGE`、哨兵零调用、`Ledger` 事件条数不变（不扣次数）。
- `test_dispatch_injects_external_temp_and_effective_line_limit`（c3）：用 fake 通道（`control.runner` 或等价夹具）捕获子进程看到的 `TEMP`/`TMP`，断言二者在仓外、且父进程 `os.environ` 已恢复；再把 `.codist/agents.json` 的 `arch.line_limit` 从 400 改成 500，断言写集余量判据随之改变（400 下拒、500 下过），证明不是写死 400。
- `test_doctor_preflight_rejects_invalid_temp`（c5）：只调 `doctor --preflight`，坏 TEMP → `E_FIELD_OUT_OF_RANGE` + 修复建议；不得启动 worker。
- 整包 `tests.test_m10_preflight` 退出 0（c4），且既有 `ProtectedScan` 两条仍在且绿。

## 硬规矩（违反任何一条本轮作废）

1. **只写三个路径**：`src/codist/doctor.py`、`src/codist/worker.py`、`tests/test_m10_preflight.py`。其它 `src/` 模块、`drawings/`、`ledger/`、`prd/`、`arch/`、`reviews/`、`dispatch/`（除本任务自己的 `draft.md`/`run/`）、`.codist/agents.json`、`run/supervisor/` 一律不碰；不 Git。
2. **不伪造证据**：不编造命令输出，不手改账本/REGISTRY/图纸机器块，不把没跑的测试写成已跑。
3. **两段式回执**：run1 完成实现与测试后**只写 `dispatch/DRW-0048/T04/draft.md`**（首行 `STATUS: draft`），**不许创建 `report.md`**；督导会另起 `gpt-6.2-astra` 只读评审，run2 按 `astra-r1.md` 另派。
4. **不建宿主 Goal**：严禁 `/goal` / Stop-Hook 自循环；写完 `draft.md` 立即收尾回 idle。
5. **不跑全量套件**：只跑本任务证据命令 + `tests.test_m10_preflight` 整包 + 必要定向回归；不要 `unittest discover`。
6. **证据落盘**：每条命令原始输出（`2>&1`）进 `dispatch/DRW-0048/T04/run/NN-*.out`，`draft.md` 给命令、退出码、文件路径。
7. **越界即停**：若某条判据必须改写集外文件才能实现 → 停下写 `blocked.md`（缺哪个 seam、要改哪个文件、为什么），**不要越界改**。

## 证据命令（run1 全跑，退出码写进 draft.md）

本机 `python` 是 WindowsApps 别名（会 9009），统一用 `py -X utf8`；在仓库根、`PYTHONPATH=src` 下：

```bat
py -X utf8 -m unittest tests.test_m10_preflight.Preflight.test_preflight_reports_each_item -v
py -X utf8 -m unittest tests.test_m10_preflight.Preflight.test_preflight_blocks_channel -v
py -X utf8 -m unittest tests.test_m10_preflight.Preflight.test_dispatch_injects_external_temp_and_effective_line_limit -v
py -X utf8 -m unittest tests.test_m10_preflight.Preflight.test_doctor_preflight_rejects_invalid_temp -v
py -X utf8 -m unittest tests.test_m10_preflight -v
py -X utf8 -m codist.doctor --preflight worker --json
```

写集核对（只允许出现下面三个路径）：

```bat
git status --porcelain -- src/codist/doctor.py src/codist/worker.py tests/test_m10_preflight.py
```

开工前确认自己在图内：

```bat
py -X utf8 -m codist drawing check --stage list drawings/DRW-0048.md
```

## draft.md 格式（run1 唯一回执）

```
STATUS: draft

## 改动
- 文件:行 → 做了什么（八项各占一行，写清判据与码）

## 生效行限来源
- arch.line_limit 生效值、source（config/default）、你怎么验证它被写集余量消费

## 证据
| Case | 命令 | 退出码 | 输出文件 |
|---|---|---|---|
| C-01 | ... | 0 | dispatch/DRW-0048/T04/run/01-....out |
...

## 写集
- `git status --porcelain -- <三路径>` 原始输出
- 明确没碰的目录与「没 Git」

## 与 T03 的对接
- --dispatch-target 采用的最小字段集（逐字段列出）

## 还没做
- run2 待督导按 astra-r1 另派
```

## 禁区提醒

- 不改 `src/codist/grant.py`、`src/codist/drawing.py`、`src/codist/closure.py`、`src/codist/ledger_shapes.py`（T01/T02 写权），不改 `src/codist/supervisor*.py`、`src/codist/flow_model.py`（T03 写权）。
- 不放宽 `E_FIELD_OUT_OF_RANGE` 语义；不放宽 `worker.py` 既有 denylist 行为（T01 落的 `run/` 容忍必须保持，`ProtectedScan` 是它的证据）。
- 不改 `dispatch.*` 事件形状（写集外）；不新增事件类型。
