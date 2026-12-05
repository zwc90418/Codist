# DRW-0048/T04 · run7（单点收尾）：治理资格按声明路径判，不按枚举结果判

终审 `dispatch/DRW-0048/T04/astra-r4.md`：**P0=0 / P1=1 / P2=0**，六问里五问判「已修」，只剩一条：

> **[P1] `src/codist/doctor.py:250`** — 治理资格由**先前的目录枚举结果**决定，而不是声明路径。若目录允许按已知文件名读取、但不允许列目录，或文件在枚举之后、读取之前出现，`src/codist/thing.py` 即使实测 401 行，也会走「不受 arch 棘轮治理」分支、跳过 400 上限；若无其它越线项，门禁就绿了。
> 建议：按**已校验的仓内相对路径**判定治理范围；「文件是否存在 / 能否读取」另算。补一例：枚举漏掉 `thing.py`、实际可读 401 行，仍须报 `remaining=-1` 并拒绝。

## 只做这一件

- `doctor.py` 的 `write-set-margin`：治理资格改成按写集里**已校验的仓内相对路径**判定（形如 `src/codist/<module>.py`，与 `ratchet_inputs` 的路径口径一致，但**不依赖枚举是否看见它**）；
- 枚举/读取失败与「不在治理范围」必须分开表达：读不到 → 按既有失败/不可读路径处理，**不得**因此判绿；
- 新增用例：构造一个「枚举看不见、但按路径可读、401 行」的 `src/codist/*.py` → 必须 `remaining=-1` 且整体失败；再构造一个 500 行的 `tests/*.py` → 仍报「不受治理」且不判失败（既有用例保持）。

## 硬规矩

- 只写 `src/codist/doctor.py` 与 `tests/test_m10_preflight.py`（+ `draft.md`/`run/`）。其它文件不碰、不 Git。
- 四条套件必须全绿：`tests.test_m10_preflight`（26+）、`tests.test_worker_entry` 27/27、`tests.test_channel_adapter` 11/11；`drawing check` pass。
- 不删断言、不放宽任何既有用例；实仓预检仍允许 `write-set-margin` 红（rev52 基线落后，督导随后 rev53 清账）。
- 写 `draft.md`（`STATUS: draft`），不写 `report.md`。

## 证据

```bat
<py> -X utf8 -m unittest tests.test_m10_preflight -v
<py> -X utf8 -m unittest tests.test_worker_entry -v
<py> -X utf8 -m unittest tests.test_channel_adapter -v
<py> -X utf8 -m codist.doctor --preflight worker --json
<py> -X utf8 -m codist drawing check --stage list drawings/DRW-0048.md
git status --porcelain -- src/codist/doctor.py src/codist/worker.py src/codist/channel_adapter.py src/codist/process_tree.py tests/test_m10_preflight.py tests/test_channel_adapter.py
```

`draft.md` 里写清：新用例怎么构造「枚举看不见但路径可读」、判定函数改成了什么口径。
