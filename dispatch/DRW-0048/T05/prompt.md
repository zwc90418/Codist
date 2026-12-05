# DRW-0048/T05（repair）：写集门——声明为 modified 的源文件缺失必须拒绝

你是本仓施工 worker（codex，`gpt-6.2-sol`，effort high，`-s workspace-write`）。本班只做 **T05**（`kind: repair`），来源是独立只读评审 `dispatch/DRW-0048/T04/astra-r5.md` 的唯一 P1。

## 问题（评审原文，已复核成立）

> `src/codist/doctor.py:253` — `created` 与 `modified` 已合并为同一组路径，因此即使声明为 `modified` 的 `src/codist/thing.py` 在读取前消失，也会按 0 行计算；其余检查通过时整体判绿。
> 应至少让缺失的 `modified` 源文件触发拒绝，而不是按待创建文件处理。

## 要做的事

1. **`src/codist/doctor.py`**：写集门区分两类声明——`modified` 的治理内路径（`src/codist/*.py`）**读不到/不存在 → 该项失败**并点名该路径（码仍是 `E_FIELD_OUT_OF_RANGE`，fix 说明「声明的 modified 源文件不存在，请先核对写集或把文件补回」）；`created` 的路径缺失仍按 0 行、不阻断。其余判据、文案、治理范围（测试文件只报告不判定）**一字不改**。
2. **新建 `tests/test_m10_preflight_margin.py`**（离线，固定时钟），类名与方法名逐字：
   - 类 `Margin`，方法 `test_write_set_margin_rejects_missing_modified_source`：
     - 夹具写集里声明 `modified: src/codist/<不存在>.py` + `created: src/codist/<不存在>.py`；
     - 断言：`write-set-margin` 失败、`code == "E_FIELD_OUT_OF_RANGE"`、detail 点名那个 modified 路径；`created` 那条**不**出现在失败原因里；
     - 断言整体 `preflight(...)["ok"] is False`；并断言把 modified 文件补成 100 行后同一夹具 `ok is True`（证明不是"永远红"）。
   - 复用 `tests/test_m10_preflight.py` 里已有的夹具写法（看它怎么造 root/agents.json/账本），不要新造一套。

## 硬规矩

1. **只写两个路径**：`src/codist/doctor.py`、`tests/test_m10_preflight_margin.py`（+ 自己的 `draft.md`/`run/`）。不碰 `tests/test_m10_preflight.py`、不碰 `worker.py`/`channel_adapter.py`/`process_tree.py`、不碰图纸/账本/PRD/ARCH/评审/配置；不 Git。
2. 不删、不弱化既有断言；只许新增。
3. 两段式：只写 `dispatch/DRW-0048/T05/draft.md`（`STATUS: draft`），不写 `report.md`。
4. 不建宿主 Goal；写完即 idle。
5. 若必须改第三个文件才能实现 → 停下写 `blocked.md`。

## 证据（全跑，落 `run/01-*.out`）

```bat
<py> -X utf8 -m unittest tests.test_m10_preflight_margin -v
<py> -X utf8 -m unittest tests.test_m10_preflight -v
<py> -X utf8 -m unittest tests.test_worker_entry -v
<py> -X utf8 -m unittest tests.test_channel_adapter -v
<py> -X utf8 -m codist drawing check --stage list drawings/DRW-0048.md
git status --porcelain -- src/codist/doctor.py tests/test_m10_preflight_margin.py
```

（`<py>` 用能直接跑的那个 Python 3.12；`py -X utf8` 返回 112 时换 `%LOCALAPPDATA%\Programs\Python\Python312\python.exe` 并注明。）

## draft.md

```
STATUS: draft
## 改动（写集门怎么区分 created/modified）
## 证据（表格：命令 / 退出码 / 输出文件）
## 三套既有套件数字（预检 / worker 入口 / 适配器）
## 写集原始输出
## 还没做
```
