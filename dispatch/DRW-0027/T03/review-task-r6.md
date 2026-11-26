# DRW-0027/T03 R3 repair 预审任务（R6，只读，不跑测试套件）

请对 `DRW-0027/T03`（REQ-171 / AC-197 c2）R3 repair 轮的实现与证据做**只读静态审查**（严禁修改文件，严禁运行测试套件）。

## 本轮要解决的同源三项 finding
- `T03-BREAK-01`（分钟精度 `HH:MM` 被拒）
- `T03-BREAK-02`（ISO-8601 基本格式被拒）
- `T03-BIZ-03`（生产端接受 >6 位小数秒，消费端仅按微秒 `datetime` 比较会把严格晚到当相等放行）

## 本轮改动摘要
1. `src/codist/drawing_relations.py`（**399/400 行**）：
   - 全文件收敛为**唯一**时间比较入口 `_moment(value) -> tuple[int, str] | None`（辅以 `_sub_usec`、`_clock_us`）。
   - 解析继续直接委托 `worker_runtime.parse_event_at(value, "at")`（与生产端 `dry_run._require_timestamp` 同源的 `datetime.fromisoformat` + `tzinfo is not None`，无格式白名单正则、无 `if "T" in ...` / `if value.endswith("Z")` 分支）。
   - 借助标准库 `date.fromisoformat` 与 `time.fromisoformat` 切分日期与时间段（对 `.` 日期时间分隔符如 `20261117.160000Z` 免疫）。
   - 保留任意长度小数秒第 7 位及之后尾部（`frac[6:].rstrip("0")`），并对非 ASCII 数字尾部 fail-closed 返回 `None`；当偏移量也带小数秒时做精确整数进/借位；以 `(utc_us, sub_usec_tail)` 做无溢出的严格全序比较（`0001-01-01+01:00` 与 `9999-12-31-01:00` 均不溢出）。
   - 语义保持：`at` 晚于注册时刻报 `E_DRY_RUN_OPEN`（含「晚于注册时刻」），非法 `confirmation.at` 报含 `confirmation.at` 的 `E_DRY_RUN_OPEN`，非法显式 `now` 抛 `ValueError`，已注册版本按 DEC-08 不回扫，`CHECK_MODULES` 三参签名兼容。
2. `tests/test_dry_run_timestamp_gate.py`（237 行，按 R3 指示用辅助函数 `_matrix_cases()` 生成矩阵不硬塞行数）：
   - `test_producer_consumer_timestamp_matrix` 由真实 `dry_run.run()` 落盘 `dry-run.md` 再经 `check_relations()` 消费，扫描 **268 格**矩阵：扩展带秒 / 不带秒（`HH:MM`）/ 基本格式（`YYYYMMDDTHHMMSS` 与 `YYYYMMDDTHHMM`）/ `Z` / `±HH:MM` / `±HH` / 逗号小数 × 小数位 `0/1/3/6/7/9` × 相等（放行）/ 早 1 秒（或 1 分，放行）/ 晚 1 微秒（阻断）/ 晚 100 纳秒（7 位，阻断）/ 晚 1 纳秒（9 位，阻断）。
   - 保留既有全部测试方法名，新增 13 位小数、带亚微秒偏移抵消/负偏移、`.` 日期时间分隔符与非 ASCII 小数尾 fail-closed 用例。
3. `tests/change_support.py`（仅夹具）：`_dry_run_at` 改为引用 `_moment`。
4. 禁改源码 `src/codist/dry_run.py`、`src/codist/worker_runtime.py`、`src/codist/drawing.py` 零改动。

## 请阅读并核对
- `src/codist/drawing_relations.py`
- `tests/test_dry_run_timestamp_gate.py`
- `tests/change_support.py`
- `dispatch/DRW-0027/T03/task.diff`
- `dispatch/DRW-0027/T03/code-bundle.json`
- `run/workers/29df0a6ef58647d6a1a4cb73a9083611/gate-results.json` 及同目录下全部门禁输出（`gate-C-01.out`、`matrix-red.out`、`gate-C-02.out`、`gate-C-03.out`、`gate-C-04.out`、`gate-new-all.out`、`gate-regression.out`、`arch-check.out`）

## 输出格式要求
1. 首行逐字写严重度计数：`P0: <n> | P1: <n> | P2: <n> | P3: <n>`
2. 明确说明是否放行，以及 `T03-BREAK-01`、`T03-BREAK-02`、`T03-BIZ-03` 三条是否均已闭环。
3. 如有发现按 P0/P1/P2/P3 列出具体文件、行号与复现输入；核对行数、守界与收据哈希一致性。
