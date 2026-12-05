# DRW-0048/T05 · run2（单点收尾）：不可读的 `modified` 源文件也要在 detail 里点名

`dispatch/DRW-0048/T05/astra-r1.md`：**P0=0 / P1=0 / P2=1**。五问里四问通过，只剩一条：

> **[P2] `src/codist/doctor.py:255`** — 不可读时没有保证 `detail` 点名路径。`ratchet_inputs.read_text` 直接按 UTF-8 解码；遇到非法字节，`UnicodeDecodeError` 只报告编码、字节和位置；`doctor.py:289` 转成失败项时未补入路径。不影响拒绝，但不满足 rev8 的「不可读即失败并点名」。
> 建议：在读取治理内 `modified` 文件的边界补入声明路径，并用非法 UTF-8 文件断言错误码和路径。

## 只做这一件

1. `src/codist/doctor.py`：读治理内 `modified` 文件时，把「文件路径」带进失败项的 `detail`（无论是缺失、还是存在但读不出/解码失败）。码不变（`E_FIELD_OUT_OF_RANGE`），文案别动其它项。
2. `tests/test_m10_preflight_margin.py`：新增一个方法 `test_write_set_margin_names_unreadable_modified_source`——
   - 在写集里声明一个 `modified` 的 `src/codist/<x>.py`，文件真实存在但内容写**非法 UTF-8 字节**（如 `b"\xff\xfe\x00"`）；
   - 断言：`ok is False`、该项 `code == "E_FIELD_OUT_OF_RANGE"`、`detail` **包含该相对路径**。

## 硬规矩

- 只写这两个路径（+ 自己 `draft.md`/`run/`）。不碰其它文件、不 Git。
- 既有断言一条不许改弱；`tests.test_m10_preflight` 28 例、`tests.test_worker_entry` 27 例、`tests.test_channel_adapter` 11 例必须仍全绿。
- 写 `dispatch/DRW-0048/T05/draft.md`（`STATUS: draft`），不写 `report.md`；写完即 idle。

## 证据

```bat
<py> -X utf8 -m unittest tests.test_m10_preflight_margin -v
<py> -X utf8 -m unittest tests.test_m10_preflight -v
<py> -X utf8 -m unittest tests.test_worker_entry -v
<py> -X utf8 -m unittest tests.test_channel_adapter -v
<py> -X utf8 -m codist drawing check --stage list drawings/DRW-0048.md
git status --porcelain -- src/codist/doctor.py tests/test_m10_preflight_margin.py
```
