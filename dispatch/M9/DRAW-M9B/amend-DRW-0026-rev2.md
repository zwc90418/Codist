<!-- preflight: task=DRW-0026/rev2 drawing=DRW-0026 stage=amend write=dispatch/M9/DRAW-M9B/DRW-0026.draft.md -->

# DRW-0026 rev2 amend：声明 `ledger_close`，把 T02 的 L4 交付挪过去

## 为什么

`DRW-0026/T02` 按合同做到红转绿后撞 400 行硬上限：完整 L4 原型让 `src/codist/ledger_query.py` 从 392 增到 **542** 行
（L3 310 + L4 228），`ledger_view.py` 只剩 7 行余量、`ledger.py` 属 `cli` 层不能承接投影。
worker 按「两处都放不下就停手报 ARCH 修订」的口径交了 `STATUS: blocked` 与 `PROPOSE: repair`，证据在
`dispatch/DRW-0026/T02/report.md` 与 `dispatch/DRW-0026/T02/run/arch-check-over400.out`。

督导已出 **ARCH rev44**（`arch.registered seq=454`）新增 `ledger_close`（`component=ledger`、`layer=service`、`planned`）。
这一版把图纸对齐到新的模块边界。

## 要改的四处（`dispatch/M9/DRAW-M9B/DRW-0026.draft.md`）

1. `"revision": 1` → `"revision": 2`；正文加一节 `## rev2 变更说明`（说明「只改模块边界，任务数/命令/禁写集不变」）。
2. 机器块 `architecture.arch`：按 `arch/REGISTRY.json` 最新一条重钉（应为 rev44，hash 以注册表为准；
   读法见 `dispatch/M9/DRAW-M9B/README.md` §1）。正文 §1 范围表里 ARCH 那一行同步。
3. `architecture.modules[]` 追加 `ledger_close`（`layer: "service"`、`path_prefix: "src/codist/ledger_close.py"`、
   `responsibility` 写「L4：`stage=close` 阶段推导、七类受管债务与未恢复 deferred 的聚合、结构化清债清单的确定性渲染；
   不加载归档正文、不写第二套状态」、`change_reason` 写「L4 实测约 228 行，`ledger_query` 392 行、`ledger_view` 384 行
   均放不下，`ledger.py` 属 cli 层不能承接投影计算」）。
4. `tasks[?task_id="T02"]`：把「L4 聚合与渲染」相关交付从 `src/codist/ledger_query.py` 改到
   `src/codist/ledger_close.py`；`order_reason` 与 `deliverables[].shape` 同步；
   `touches`/`declarations.created` 补 `src/codist/ledger_close.py`。
   **`steps[]` 的 `run.cmd` 与 `expect_exit` 一个字都不许动**（三条命令与 PRD `AC-195` 逐字对齐），
   `scope`、禁写集、`task_id`、任务数（3 个）也不许动。

## 验收

```powershell
cd F:\codist; $env:PYTHONPATH="F:\codist\src"; $env:PYTHONIOENCODING="utf-8"
py -X utf8 -m codist.drawing check --stage list dispatch/M9/DRAW-M9B/DRW-0026.draft.md --json
py -X utf8 dispatch/M9/drawing_info.py dispatch/M9/DRAW-M9B/DRW-0026.draft.md
```

期望：只剩 `E_PLACEHOLDER_MISSING` 与 `W_ARTIFACT_UNUSED_EXEMPT` 两条（与 rev1 相同）、`revision 2`、
模块表里出现 `ledger_close`、三条 `run.cmd` 与 rev1 逐字相同。

## 不许

不写 `drawings/`、不注册、不跑套件、不写 Git、不动 `prd/ arch/ ledger/ reviews/ reqdiscuss/ src/ tests/`。

## 交付

`dispatch/M9/DRAW-M9B/report-DRW-0026-rev2.md`：首行 `STATUS: done`，含新 hash、四处改动、`--stage list` 计数，
以及「三条 `run.cmd` 与 rev1 逐字一致」的自证。
