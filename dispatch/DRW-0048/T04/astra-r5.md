P0: 0  
P1: 1  
P2: 0

## 三问裁定
1. 治理资格只由校验后的声明路径决定，与目录枚举无关（`src/codist/doctor.py:247`）。但读不到不一定拒绝：`PermissionError` 会使门禁失败，`FileNotFoundError` 却被当作 0 行，仍可判绿。
2. 是。`tests/test_m10_preflight.py:341` 将枚举结果固定为空，同时在声明路径实际写入 401 行，并断言 `remaining=-1`。调用的 `failed_check` 要求 CLI 退出码为 `2`，且唯一失败项是 `write-set-margin`（`tests/test_m10_preflight.py:88`）。
3. 没有削弱。`tests/test_m10_preflight.py:324` 保留了两组断言：同一个 500 行 tests 文件始终报告实测行数且不参与判定；src 为 401 行时整体失败，降至 400 行才整体通过。

## Findings
- [P1] `src/codist/doctor.py:253` — `created` 与 `modified` 已合并为同一组路径，因此即使声明为 `modified` 的 `src/codist/thing.py` 在读取前消失，也会按 0 行计算。默认上限下得到 `remaining=400`，其余检查通过时整体判绿。应至少让缺失的 `modified` 源文件触发拒绝，而不是按待创建文件处理。

## 结论
fail