# DRW-0049 rev2 / T01 第二轮回执

**结论：两处修补完成，四组测试共 84 项全绿。`arch check` 仅对 `ledger_core.py` 和 `ledger_shapes.py` 报增长阻断，额度留督导入账；另有两条非阻断告警。**

## 改动与复量

- `ceiling` / `headroom` 以 `max(current, limit)` 为基数，默认最多加 `limit // 2`，单次授权最多加 `limit`。`granted` 仍是批准的目标行数。未改变配置解析、历史基线豁免或临时层校验。
- 回归测试覆盖 `current=979, limit=400`：默认上限 `1179`，单次授权上限 `1379`，默认放行 `to=984`（剩 `195` 行），拒绝无授权的 `to=1180`。PowerShell 独立复算：`standing=1179 grant=1379 accepted_delta=5 rejected_delta=201`。
- `GOOD` 只新增一条 `ratchet.allocated` 正例，使用指定的文件、`400→405`、`grant_seq=1397` 和 `M10A`。

| 文件 | `splitlines()` 实测 / 上限 |
| --- | ---: |
| `src/codist/arch_headroom.py` | 88 / 400 |
| `src/codist/ledger_core.py` | 984 / 994 |
| `src/codist/ledger_shapes.py` | 551 / 552 |
| `src/codist/arch_ratchet.py` | 384 / 400 |

PowerShell `Get-Content` 独立复量，四项一致。本轮未改三个账本/棘轮生产文件、账本、`arch/` 或图纸；未运行 `scripts/review.py`，未启用宿主 Goal。

## 原始证据

系统 `py.exe` 未识别已安装解释器；在验证会话内用 `py` 函数转发至本机 Python 3.12.9，`PYTHONPATH` 指向工作区 `src`，不修改环境配置文件。`exit=` 为进程退出码。

```text
py -X utf8 -m unittest tests.test_m10_ratchet_engine
............
----------------------------------------------------------------------
Ran 12 tests in 0.544s

OK
exit=0
```

```text
py -X utf8 -m unittest tests.test_event_payload_shapes
..................
----------------------------------------------------------------------
Ran 18 tests in 0.426s

OK
exit=0
```

```text
py -X utf8 -m unittest tests.test_m10_grant
....................
----------------------------------------------------------------------
Ran 20 tests in 1.866s

OK
exit=0
```

```text
py -X utf8 -m unittest tests.test_arch_review tests.test_arch_v4_gates tests.test_arch_ratchet_anchor
..................................
----------------------------------------------------------------------
Ran 34 tests in 8.866s

OK
exit=0
```

```text
py -X utf8 -m codist.arch check arch/ARCH-0001.md --json
{
  "findings": [
    {
      "code": "E_ARCH_RATCHET_GROWTH",
      "severity": "block",
      "path": "/ratchet/src/codist/ledger_core.py",
      "message": "src/codist/ledger_core.py 从 979 增到 984，无足额增长审批"
    },
    {
      "code": "E_ARCH_RATCHET_GROWTH",
      "severity": "block",
      "path": "/ratchet/src/codist/ledger_shapes.py",
      "message": "src/codist/ledger_shapes.py 从 540 增到 551，无足额增长审批"
    }
  ],
  "warnings": [
    {
      "code": "W_ARCH_PLANNED_MATERIALIZED",
      "severity": "warn",
      "path": "/modules",
      "message": "src/codist/arch_headroom.py 已落盘但 ARCH 仍标 planned（施工期告警；转正前禁止 arch register 与收口）",
      "fix": "已登记 planned 且在 target_state 的源码文件已在施工期落盘；仅 arch check CLI 告警放行，转正为 existing 前禁止 arch register 与收口"
    },
    {
      "code": "W_ARCH_BUDGET_UNCALIBRATED",
      "severity": "warn",
      "path": "/drivers/7/calibrated",
      "message": "预算尚未校准"
    }
  ]
}
exit=2
```

## 交督导

- `drawings/REGISTRY.json` 已有 rev2，本轮按 rev2 写集施工；当前 `drawings/DRW-0049.md` 正文仍是 rev1，rev2 正文在 `dispatch/DRW-0049/rev2/DRAW-0049.md`。正本同步不在 T01 写集内，启动督导前请同步。
