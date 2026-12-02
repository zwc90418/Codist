STATUS: draft

## run2 改动

- 治理内 `modified` 源文件读取或 UTF-8 解码失败时，`write-set-margin` 的 `detail` 点名声明的相对路径，仍返回 `E_FIELD_OUT_OF_RANGE`。缺失分支的路径、文案及 `fix` 不变；其它项文案不变。
- 回归测试将 `src/codist/thing.py` 声明为 `modified` 并写入 `b"\xff\xfe\x00"`，断言预检失败、失败项和错误码正确且详情含相对路径。修复前仅路径断言失败（退出 1，见 `run/02-preflight-margin-red.out`，已去除工作区绝对路径前缀）；修复后通过。原缺失用例的断言未改。

## run2 证据

`<py>` 为 `%LOCALAPPDATA%\Programs\Python\Python312\python.exe`（Python 3.12.9）；图纸检查在 `PYTHONPATH=src` 下执行。

| 命令 | 退出码 / 结果 | 输出文件 |
| --- | --- | --- |
| `<py> -X utf8 -m unittest tests.test_m10_preflight_margin -v` | 0 / 2/2 | `run/02-preflight-margin.out` |
| `<py> -X utf8 -m unittest tests.test_m10_preflight -v` | 0 / 28/28 | `run/02-preflight.out` |
| `<py> -X utf8 -m unittest tests.test_worker_entry -v` | 0 / 27/27 | `run/02-worker-entry.out` |
| `<py> -X utf8 -m unittest tests.test_channel_adapter -v` | 0 / 11/11 | `run/02-channel-adapter.out` |
| `<py> -X utf8 -m codist drawing check --stage list drawings/DRW-0048.md` | 0 / `pass` | `run/02-drawing-check.out` |
| `git status --porcelain -- src/codist/doctor.py tests/test_m10_preflight_margin.py` | 0 / 只读 | `run/02-write-set.out` |

## 写集原始输出

```text
 M src/codist/doctor.py
?? tests/test_m10_preflight_margin.py
```

未发起独立复审、未写 `report.md`，未执行 Git 写操作。
