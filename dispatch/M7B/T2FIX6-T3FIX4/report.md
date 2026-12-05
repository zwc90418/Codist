# M7B T2-FIX6 + T3-FIX4 回执

STATUS: partial

本地修复与验收已通过；独立评审未返回结论，未暂存、未提交。

## 关项验证

- T2 r5 P1：`_drawing_dependencies` 仅采用原始字节与同一 `(id, rev)` 的 `drawing.validated.payload.json_hash` 匹配的投影；否则只从与登记 `drawing_hash` 匹配的正文恢复，无法恢复则在 `/input/pins` 报 `E_FIELD_MISSING`。真实 `DRW-0002.rev23` 保留原 `drawing_hash`、移除 `EP-09`/`EP-10` 整行并重算报告材料摘要后，rev30 绑定返回 `False`。删字段、坏 `depends_on` 仍拒绝，可信投影与匹配正文恢复均有正对照。另核对真实仓内该投影的原始字节哈希与账本事件一致。
- T3 r7 P2：正常写基线经 `impact_cone.write_record`；缺省 `ledger_seq` 与真实 `r2@306 → r3@304` 分别断言 `E_IMPACT_SHAPE`、`E_IMPACT_CONE_MISMATCH`，两次均断言原子写未调用。原校验器断言保留；影响锥生产代码未改。
- T3 r7 P3：本轮实测 `impact_cone.py` 292/300 行、`impact_cone_inputs.py` 198/200 行、`impact_points.py` 345/350 行；`arch_impact.py` 对 `HEAD` 为 1768 → 1567，净增 **-201**（Git `+115/-316`）。行数用 PowerShell `Get-Content` 与 Python `splitlines()` 复算一致。`review_checks.py` 为 1830 行，低于既有 1831 行上限。真实 pair check 退出 `0`，输出 `impact@2 校验通过（PRD-0001.rev36__ARCH-0001.rev27）`。

## 实跑验收

在仓库根设置 `$env:PYTHONPATH='src'`。下表五条原命令均实跑；原生 `py -3.12` 找不到注册的解释器而退出 `112`。改用已验证的 Python 3.12.9（`$py312 = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python312\python.exe'`），参数不变重跑：

| 原命令 | `py -3.12` 退出码 | `& $py312` 退出码与结果 |
| --- | ---: | --- |
| `py -3.12 -m unittest tests.test_slice_digest tests.test_slice_digest_backfill tests.test_impact_cone -v` | 112 | `0`，24/24 |
| `py -3.12 -m codist.impact_cone check --pair PRD-0001.rev36__ARCH-0001.rev27` | 112 | `0`，pair 通过 |
| `py -3.12 -m codist.drawing check --id DRW-0022 --stage full` | 112 | `3`，CLI 不支持 `--id` |
| `py -3.12 -m codist.arch check` | 112 | `2`，CLI 要求文件参数 |
| `py -3.12 -m unittest tests.test_code_capability_trace` | 112 | `0`，18/18 |

- `& $py312 -m codist.drawing check drawings/DRW-0022.md --stage full --root <隔离副本>` → `0`，`pass`。实际运行 full 注册门，为保护禁区只在临时副本落盘；`& $py312 -m codist.drawing audit DRW-0022` 在真实根退出 `0`，0 findings。
- `& $py312 -m codist.arch check arch/ARCH-0001.md` → `0`，仅有既存告警。首次补跑发现 `review_checks.py` 超上限两行，收紧正文回退分支后重跑，通过。
- `git diff --check -- src/codist/review_checks.py` → `0`。未跑全量测试。

## T0 替换证据

- 同一 pair 的旧 `arch/impacts/PRD-0001.rev36__ARCH-0001.rev27.json` 在开工与收工均已不在工作树；`HEAD` 中为 `r1@304`，SHA-256 `c263000652a33dff04f89d853a2eeb6802b9fdbbb13fe9b6e1e3ab69634da721`。
- 开工已有 `arch/impacts/PRD-0001.rev36__ARCH-0001.rev27.r2.json`，`r2@306`，Git blob `00120a95393cc8c5ef132cccc89b780dd67bdd99` 与 `start-state.json` 一致；结束 SHA-256 `73bf4cf4af911ab5b9ca21af927f3a67fce04f5319f4b6278f900a9143b3fbe8`。按操作员指令确认替换是预期；本轮不重生成、不暂存旧记录删除。

## 独立评审与提交

- 最终评审结论行：未生成；`gpt-6.2-astra` 启动或连接失败，详见 `review/launch-failure.md`。没有 `P0/P1/P2=0` 的独立结论。
- 提交哈希：无；`HEAD` 仍为 `62c84c881c3b8bfa0aef74af9310a25c9991be78`，暂存区未变。
- 未决项：在允许启动复审并访问评审端点的环境中，用 `review-task-r1.md` 原提示重跑独立评审；满足关项门禁后，再在允许写 `.git` 的环境按指定路径暂存并提交（包括旧影响面记录删除）。

| 评审分歧 | `rejected-overengineering` | 理由及代价 |
| --- | --- | --- |
| 无可判定项 | 无 | 未收到本轮独立评审意见，未将环境阻塞计作分歧。 |
