# DRW-0015 T03 收据 — init 空目录骨架与幂等

- 图纸：`DRW-0015` rev2（seq188）；任务 T03（build），AC-127 / REQ-103。
- 执行时间：2026-11-07；`py -3`；`$env:PYTHONPATH=F:\codist\src`。
- C-01 在 `%TEMP%` 的新建空目录里执行，不在真实仓库跑 `init`。

## 1 逐条运行

| step | 命令 | 实际退出码 | 关键 stdout |
|---|---|---|---|
| C-01 | `py -3 -m codist init demo`（空临时目录） | **0** | `已创建 demo 骨架：prd, arch, drawings, docs, reviews, dispatch, ledger, reqdiscuss/demo` / `OWNERS.json: 已创建` |
| C-02 | `py -3 -m unittest tests.test_bootstrap` | **0** | `Ran 4 tests … OK` |
| C-03 | `py -3 -m unittest tests.test_init_idempotent` | **0** | `Ran 4 tests … OK` |

## 2 骨架与幂等证据

- 生成 `prd/`、`arch/`、`drawings/`、`docs/`、`reviews/`、`dispatch/`、`ledger/`、
  `reqdiscuss/demo/` 与 `OWNERS.json`；`OWNERS.json` 为 `{"schema":"codist/owners@1","entries":[]}`
  非空骨架，UTF-8 + LF。
- 第二次运行输出 `已存在（未改动）`；`tests/test_init_idempotent.py` 对全部文件做 sha256，
  并断言 `ledger/` 为空目录（没有写任何账本事件）。
- 已存在的 `prd/keep.md` 与自定义 `OWNERS.json` 在 init 前后字节不变。
- 项目名不是硬编码 `demo`；非法项目名（空、`..`、带路径分隔符）在写盘前拒绝。

## 3 改动文件

- 新增 `src/codist/bootstrap.py`、`tests/test_bootstrap.py`、`tests/test_init_idempotent.py`。
- `src/codist/__main__.py` 的 `init` 子命令调用 `bootstrap.init_skeleton`，自己不做骨架写盘。
