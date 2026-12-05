# DRW-0048/T04 · run7 回执草稿

STATUS: draft

## 修复与回归

- `_write_set_check` 先用 `ratchet_inputs.checked_path` 校验声明，再以路径的父目录是否为仓内 `src/codist`、文件名是否匹配 `*.py` 判定治理资格。与 `ratchet_inputs` 的非递归 `src/codist/*.py` 口径一致，不调用目录枚举。读取独立于范围判定：保留尚不存在的声明路径按 0 行预检的行为；权限和解码等读取错误仍使门禁失败，不会被报告为“不受治理”。
- 回归夹具实际写入 `src/codist/thing.py`（401 行）与 `tests/thing.py`（500 行），只把旧枚举入口 `ratchet_inputs.source_paths` 替换为返回空列表，路径读取不打桩。修复前 CLI 误返回 0（`run/r7-00-regression-before.out`）；修复后返回 2，`write-set-margin` 显示 `remaining=-1`。测试文件仍报告实测 500 行、不参与判定；只将源码降至 400 行，整体即通过。
- 另有一例在同样漏枚举的情况下，对已存在的源码模拟 `PermissionError`，断言门禁失败并报告读取拒绝。原用例和断言未改。

## 实测

使用 Python 3.12.9、`-X utf8`，在仓根以 `PYTHONPATH=src`、`PYTHONDONTWRITEBYTECODE=1` 运行：

- `unittest tests.test_m10_preflight -v`：28/28，退出 0；`run/r7-01-preflight.out`。
- `unittest tests.test_worker_entry -v`：27/27，退出 0；`run/r7-02-worker-entry.out`。
- `unittest tests.test_channel_adapter -v`：11/11，退出 0；`run/r7-03-channel-adapter.out`。
- `codist drawing check --stage list drawings/DRW-0048.md`：`pass`，退出 0；`run/r7-05-drawing.out`。

## 写集原始输出

指定六路径的 `git status --porcelain` 退出 0，输出与 run6 一致；见 `run/r7-06-status.out`，权限警告另存 `run/r7-06-status.err`。本轮只修改 `doctor.py`、`test_m10_preflight.py` 与草稿、证据；未暂存、提交或写 `report.md`。

```text
 M src/codist/channel_adapter.py
 M src/codist/doctor.py
 M src/codist/process_tree.py
 M src/codist/worker.py
 M tests/test_channel_adapter.py
?? tests/test_m10_preflight.py
```

## 实仓预检

`codist.doctor --preflight worker --json` 退出 2（`run/r7-04-doctor.out`）。唯一红项仍是 rev52 基线落后的 `write-set-margin`（`E_FIELD_OUT_OF_RANGE`）：`channel_adapter.py` 450/400（余量 −50）、`doctor.py` 1370/1065（余量 −305）、`worker.py` 441/400（余量 −41）。测试文件仍不参与 ARCH 行限判定；基线留待督导 rev53 处理。
