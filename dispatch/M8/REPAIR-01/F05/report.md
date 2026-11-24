# F05 回执：派工前置预检

**结论：实现已交付，独立复审通过；验收提请督导裁定。** `codist.next preflight` 默认拦截不合规派工，`run_worker.py` 在拦截时退出 `2`，不启动通道。指定的 `tests.test_next_stage` 有一项既有失败，用未修改的 `HEAD` 代码在同一真仓复现，未改断言或账本。

**红证据**

1. 修改前，`py -X utf8 -m codist.next preflight --help` 被旧顶层 `--help` 接管，打印的是 `[-h] [--preflight] [--json]`，实际退出 `0`，与任务书预期不同。去掉 `--help` 后，`py -X utf8 -m codist.next preflight` 退出 `2`，报 `unrecognized arguments: preflight`。修改后，`preflight --help` 正常显示子命令及其参数。
2. 修改后，在真仓用临时 prompt 写入 `task=DRW-0024/T99 drawing=DRW-0024 stage=build write=src/codist/nope.py`，运行 `py -X utf8 -m codist.next preflight --prompt-file <临时 prompt> --json`，退出 `2`，恰好两条 block。回执如下，临时路径已替换：

```json
{
  "ok": false,
  "task": "DRW-0024/T99",
  "route": {"artifact_kind": null, "stage": "dispatch", "target": null, "task_kind": null, "worker_type": null},
  "blocks": [
    {"code": "BLOCK_ROUTE_MISMATCH", "path": "<临时 prompt>", "message": "expected next route {'worker_type': None, 'artifact_kind': None, 'stage': 'dispatch', 'target': None, 'task_kind': None}; prompt task=DRW-0024/T99, stage=build"},
    {"code": "E_PREFLIGHT_WRITE_UNAUTHORIZED", "path": "<临时 prompt>", "message": "越权路径：['src/codist/nope.py']；DRW-0024 已核验授权：[]；不能核验写集权威 DRW-0024：cannot verify registered drawing DRW-0024 rev2"}
  ],
  "warns": []
}
```

**变更与用例**

- `src/codist/codes.py:65` 注册 `E_PREFLIGHT_HEADER_MISSING`、`E_PREFLIGHT_TEST_MISSING`、`E_PREFLIGHT_WRITE_UNAUTHORIZED`，每条都有修复动作。
- `tests/test_next_preflight.py:39`：没有 `task.activated`，候选不冒充当前任务，报 `BLOCK_ROUTE_MISMATCH`。
- `tests/test_next_preflight.py:45`：任务正确但阶段错误，报 `BLOCK_ROUTE_MISMATCH`。
- `tests/test_next_preflight.py:51`：即使中文紧邻 `tests.test_review_checks`，也报 `E_PREFLIGHT_TEST_MISSING`；已存在的模块不误报。
- `tests/test_next_preflight.py:59`：未逐字声明的路径报 `E_PREFLIGHT_WRITE_UNAUTHORIZED`，并列出已核验授权。
- `tests/test_next_preflight.py:66`：受影响测试不在写集，报 `W_AFFECTED_TEST_OUTSIDE_WRITES`，`ok` 仍为 `true`。
- `tests/test_next_preflight.py:77`：以子进程运行 CLI，前后比较整个临时仓的文件集合和字节，账本、registry、`dispatch/` 均不变。
- `tests/test_next_preflight.py:100`：修补单在没有当前任务的 `dispatch` 阶段可通过；未授权路径、任务不匹配、终态路由、精确或通配禁写冲突均被拦截。

**启动拦截证据**

对上述 T99 prompt 实跑 `run_worker.py`：退出 `2`，输出 `preflight blocked; channel not started`。临时输出目录只有 `report.md.log` 和 `report.md.done.json`；日志只有一条 `[preflight]`，没有通道输出，也没有 `report.md`。离线用例另断言 `Popen` 调用次数为零。`--skip-preflight <理由>` 的非空理由随回执记录；缺失或无法解码的 prompt 即使请求跳过也不能启动。

**绿证据与既有红项**

| 命令 | 结果 |
|---|---|
| `py -X utf8 -m unittest tests.test_next_preflight.NextPreflight` | 13/13，退出 `0` |
| `py -X utf8 -m unittest tests.test_next_preflight` | 13/13，退出 `0` |
| `py -X utf8 -m unittest tests.test_worker_entry` | 25/25，退出 `0` |
| `py -X utf8 -m unittest tests.test_next_stage` | 12/13，退出 `1`；`tests/test_next_stage.py:244` 在 `HEAD` 上同样失败 |
| `py -X utf8 -m codist.arch check arch/ARCH-0001.md` | 0 error，退出 `0` |

`git diff --check` 通过。行数实测并以 diff 增减复算：`src/codist/next.py:499` **514 → 641 / 658**；`src/codist/codes.py:65` 245 → 248；`tests/test_next_preflight.py:14` 新增 195；`dispatch/M8/tools/run_worker.py:104` 147 → 174。未改禁写文件，未写 Git 或账本。

**真仓旧 Prompt**

`py -X utf8 -m codist.next preflight --prompt-file dispatch/DRW-0024/T04/prompt.md --json` 退出 `2`。回执摘要：

```text
ok=false  task=DRW-0024/T04  route.stage=dispatch  route.target=null
BLOCK_ROUTE_MISMATCH: expected next route … target=None; prompt task=DRW-0024/T04, stage=build
E_PREFLIGHT_TEST_MISSING: tests.test_review_checks, tests.test_review_schema
E_PREFLIGHT_WRITE_UNAUTHORIZED: 5 个声明路径无已核验授权；不能核验注册的 DRW-0024 rev2
W_AFFECTED_TEST_OUTSIDE_WRITES: tests/test_m5b_checks.py, tests/test_skills_inventory.py, tests/test_teaching_cards.py
```

旧 prompt 确实被拦。实跑时图纸正文为 rev1、注册事件为 rev2，`next` 不发布可执行目标，因此本次证据是 `target=null`，不是任务书预期的 `T05`。

**自评审与待裁定**

- `dispatch/M8/REPAIR-01/F05/review-r1.json:1`：首尝试超时、重试落盘，报 2 条 P1、3 条 P2，均已修复。
- `dispatch/M8/REPAIR-01/F05/review-r2.json:1`：复审 `pass`，P0/P1/P2 均为 `0`。
- `build` 只在机器头输入边界映射为 `dispatch`，不改变既有阶段闭集。预检与 worker 共用 `recommendation(facts)`；`worker._run` 的内联拒绝谓词未抽取，因为真正共用该谓词需要修改本单禁写的 `worker.py`。
- 建议督导核验并恢复与注册事件匹配的图纸正文，再实测当前目标；另行授权将阶段回归固定为其声明的 seq 310 历史场景，或明确接受基线红项。不把本轮验收记为全绿。

STATUS: propose