# 评审任务：DRW-0017 / M5B R2（第 7 轮，只验 RV-17）

独立评审（codex `gpt-6-astra`, reasoning high）。只读，只写
`reviews/DRW-0017.rev1.review.r7.json` 与 `reviews/DRW-0017.rev1.review.r7.md`。
不要改代码/测试/图纸/账本/文档/receipt。

前情：r6 fail（0 p0 / 1 p1 / 0 p2）。RV-16 已 fixed；RV-17：`tests` 根目录自身链接到
`src/` 时，归属边界被改写。r1–r6 的 RV-03…RV-16 均 fixed，不重开。修复说明见
`dispatch/M5B/R2/T01/receipt.md` §2.9（`tests_root` 改为锚定已解析项目根，新增
`_is_under`；目标无条件 `resolve()`）。

## 只验这一条

RV-17：`tests` 是真实 Windows junction（或 POSIX 符号链接）指向 `src/codist`，
ref=`tests/test_future.py`：

1. 目标不存在、created 覆盖该 ref：真实 `drawing.check_file(stage='full')` 与直接
   `check_deliverable_index(version=7)` 都必须返回 `E_DELIVERABLE_INDEX`，path 为
   `/tasks/0/deliverables/0/produces/0/ref`。
2. 目标已存在（`src/codist/test_future.py`）：两入口同样必须拒。
3. 普通正例不误伤：`tests/` 是真实目录时，created 覆盖尚不存在文件、真实文件+真实方法、
   dotted `tests.test_demo` 三者 full 与 direct 均为 `[]`。
4. RV-16 的子目录链接拒例仍成立（`tests/alias` → `src/codist`）。

给 fixed / not_fixed / partially_fixed + 最小复现。若发现新的 p0/p1 才另开 finding；
没有就写“未发现新 p0/p1”。

## 回归确认

- `py -m unittest` 全量 **2471** 条 OK、exit 0；`py -m unittest tests.test_m5b_checks`
  **51** 条 OK。
- `py -m codist.drawing check --stage full drawings/DRW-0017.md` 0 block；
  `py -m codist.arch check arch/ARCH-0001.md` 0 block。
- 本轮只新增 `_is_under`、`os` import 与一条 RV-17 测试；无删例、无放宽、无新豁免。

## 输出

`r7.json` 形状同 r6（`previous` = r6，`dispositions` 含 RV-17），`artifact.hash` 仍
`fb9ca2444421746df4b1ebfe6677b6779ffac50aee652dd12acbcd83dcf6af9c`。
`conclusion`：p0/p1 为 0 才 pass；p2 给 owner/到期。`r7.md` 结论先行；通过则在末尾写
“可进入 M5B 收口”。

## 注意

- 不要在评审 JSON/MD 里写反斜杠转义串（会被 portability 扫描器误判成 UNC），路径用普通斜杠。
- 不要 commit。复跑请控制规模：只跑上述命令与最小探针，不要跑多轮全量。
- **不要运行裸 `py -m unittest`**：本机在 codex 命令通道里它会挂起（已复现两次，PID 被强杀）。
  全量请用 `py -m unittest discover -s tests -p "test_*.py" -t .`，或直接引用督导刚跑完的
  `dispatch/M5B/R2/T01/full-suite-final.log`（含 `Ran … / OK`）。
