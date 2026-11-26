STATUS: done

# DRW-0027 T03 施工报告（R3 repair 轮）：收敛单一全序时间比较入口 `_moment` 并以 284 格实写实消费矩阵闭环（REQ-171 / AC-197 c2）

## 1. 结论摘要

- **任务标识**：`DRW-0027/T03`（`task_kind: build`，`attempt: 3`，R3 repair 轮），Dispatch ID `D-559392735302496c87bbbc0a02862ebf`，Run ID `29df0a6ef58647d6a1a4cb73a9083611`。
- **`T03-BREAK-01`、`T03-BREAK-02`、`T03-BIZ-03` 三条均已闭环**：
  - **唯一全序比较入口**：`src/codist/drawing_relations.py`（**395/400 行**）收敛为全文件唯一时间比较入口 `_moment(value) -> tuple[int, str] | None`（辅以 `_frac_digits` 与逐位十进制加减 `_combine_sub`）。
    - 解析直接委托生产端同源权威 `worker_runtime.parse_event_at(value, "at")`（`datetime.fromisoformat` + `tzinfo is not None` fail-closed），零手写格式白名单正则，零 `if "T" in ...` / `if value.endswith("Z")` 分支。
    - 用标准库 `date.fromisoformat` 与 `time.fromisoformat` 切分日期与时间段，对 `.` 日期时间分隔符（如 `20261117.160000Z`）免疫；直接消费 `parsed.utcoffset()` 兼容 `+00:60` 等归一偏移（仅在 `offset_us == 0` 且偏移含小数秒时补足 CPython 3.12 对 `+00:00:00.ffffff` 的归零行为）。
    - 保留任意长度小数秒第 7 位及之后尾部（`frac[6:].rstrip("0")`），非 ASCII 数字尾部 fail-closed 返回 `None`；当偏移量也含亚微秒小数时用逐位 `_combine_sub` 做精确进/借位（免疫 CPython 4300 位 `int()` 字符串上限）；以 `(utc_us, sub_usec_tail)` 元组做无溢出全序比较（`0001-01-01+01:00` 与 `9999-12-31-01:00` 均不溢出）。
    - 单行 `at:` 头保持严格 fail-closed（拒绝 `CR+LF`、`TAB+LF`、`SPACE+LF` 等双分隔符）。
  - **语义与签名兼容**：`at` 严格晚于注册时刻报 `E_DRY_RUN_OPEN`（`severity: "block"`，消息含「晚于注册时刻」）；非法 `confirmation.at` 报含 `confirmation.at` 的 `E_DRY_RUN_OPEN`；非法显式 `now` 抛 `ValueError`；已注册同版保持 DEC-08 不回扫；`CHECK_MODULES` 三参调用签名不变（`now` 仍为可选关键字参数）。
  - **矩阵测试名与断言**：`tests/test_dry_run_timestamp_gate.py`（**199/200 行**）新增 `DryRunTimestampGate.test_producer_consumer_timestamp_matrix`（由辅助生成器 `_matrix_cases()` 驱动 **284 格**，全部经真实 `dry_run.run()` 写盘 → 断言原始 `at: <dry_at>\n` 字节落盘 → `check_relations()` 消费）：
    - 形态覆盖：扩展带秒、扩展不带秒（`HH:MM`，含整分及带小数秒）、基本格式（`YYYYMMDDTHHMMSS` 与 `YYYYMMDDTHHMM`，含整分及带小数秒）、`Z`、`±HH:MM`（`+08:00`/`-05:00`）、`±HH`（`+08`/`-05`）、`+0800`、点小数 `.` 与逗号小数 `,`；
    - 小数位数覆盖：`0`、`1`、`3`、`6`、`7`、`9`；
    - 关系断言：相等（含 `0/1/3/6/7/9` 位全零小数）与早 1 秒/早 1 分全部断言 `_dry_run_findings(findings) == []`；晚 1 微秒、晚 100 纳秒（7 位）、晚 1 纳秒（9 位）及晚 1 分全部断言命中 `code == "E_DRY_RUN_OPEN"`、`severity == "block"` 且消息含 `"晚于注册时刻"`。
    - 同步覆盖 `+00:60` 偏移（等时放行 / 晚 1ns 阻断）、4307 位超长小数偏移（等时抵消放行 / 严格晚到阻断）、13 位小数尾、`.` 日期时间分隔符、`U+2028` 分隔符及 `write_bytes()` 构造的 `CR+LF` / `TAB+LF` / `SPACE+LF` 阻断负例。
- **自评审与官方 `@2` 评审全部过关**：
  - 预审终轮 `dispatch/DRW-0027/T03/codex-r9.md`（`scripts/review.py --model gpt-6.2-astra`）：**`P0: 0 | P1: 0 | P2: 0 | P3: 0`**（放行）。
  - 官方 `@2` 评审 `reviews/D-559392735302496c87bbbc0a02862ebf.json`（`codist.review run --dispatch-id D-559392735302496c87bbbc0a02862ebf --self-review-round 1`）：**`conclusion: "pass-with-notes"`**（`P0: 0 | P1: 0 | P2: 0 | P3: 1`，仅既有非阻断 P3 `T03-BREAK-03`），三透镜均为 `accepted`，`coverage` 4/4，`independence_declared: true`，`codist.review check --root . --blast reviews/D-559392735302496c87bbbc0a02862ebf.json` 返回 `records=ok`（退出 0），可作为放行依据。

## 2. 逐条注册门禁与补充证据（AC-197 c2）

| 编号 | 意图 | 退出码 | run 目录文件（`run/workers/29df0a6ef58647d6a1a4cb73a9083611/`） | `dispatch/DRW-0027/T03/` 副本 | SHA-256 |
|---|---|---|---|---|---|
| C-01 | red | `1` | `gate-C-01.out` | `run/17-r3-C-01-red.out` | `8cd323e78ca67e45820be2372b380d0d4f8a53c8b4d42e0b41f95916f0b8e761` |
| R3-matrix-red | red | `1` | `matrix-red.out` | `run/18-r3-matrix-red.out` | `6223fa78127ba13b08e317c9e9bddde88e2853606d294ac69b10da6b58963a67` |
| C-02 | green | `0` | `gate-C-02.out` | `run/19-r3-C-02.out` | `f1e0ee63e9b7471133b2cd92f89169a47e7982c67c0f7c26302357cc2b0df39c` |
| C-03 | green | `0` | `gate-C-03.out` | `run/20-r3-C-03.out` | `d7c74358b66caf4b658818b94fd062c3cadfcd1cc11feefdeadfe090438035c0` |
| C-04 | green | `0` | `gate-C-04.out` | `run/21-r3-C-04.out` | `87798a0141a0d3759e81b9305173f21d5dae4815b41c5298b89f586784d2a3eb` |
| new-all | green | `0` | `gate-new-all.out` | `run/22-r3-new-all.out` | `d0859d75748632145f6695ebf216b025afd43f08c7ccf98a95fd70515e1f42cc` |
| regression | green | `0` | `gate-regression.out` | `run/23-r3-regression.out` | `e848cac4d6067304a6aba52f9f6402e2543099d4209c27a0f2ce719a70a12caf` |
| arch-check | green | `0` | `arch-check.out` | `run/24-r3-arch-check.out` | `4100474c170deac022558f6e204885cbed92b0461715a2e948ea4eae128a95eb` |

- 修前红证据：`gate-C-01.out`（6 项亚微秒晚到断言 `AssertionError` 失败）与 `matrix-red.out`（26 格 7 位/9 位晚到断言 `AssertionError` 失败）均在修改 `drawing_relations.py` 前真实捕获。
- 修后绿证据：`C-02`/`C-03`/`C-04` 全部退出 0；`gate-new-all.out`（新模块 6 项测试含 284 格矩阵全绿）；`gate-regression.out`（6 模块 154 tests OK）；`arch-check.out` 退出 0（仅存量 `W_ARCH_BUDGET_UNCALIBRATED`）。
- `run/workers/29df0a6ef58647d6a1a4cb73a9083611/gate-results.json` 已按注册门禁顺序登记 `C-01`–`C-04`，经 `worker_receipt.gate_receipts` 核验 4/4 匹配。

## 3. 评审收据（自评审收敛链 + 官方 `@2` 评审）

- 全量差异：`dispatch/DRW-0027/T03/task.diff`（相对 `f016902~1` 仅含 3 个声明文件，25,722 字节，SHA-256 `5c4171a2d9ae58dae7f8df4dcf9601cfc46f6650237b1bababc146486a7925e6`）。
- 代码评审束：`dispatch/DRW-0027/T03/code-bundle.json`（5,934 字节，SHA-256 `8d181406189265fb2c53ce45b9dc750609400a37c667f52a9fc57b3b335588e4`，`changed == declared`，`undeclared: []`）。
- 预审收敛链（均走 `scripts/review.py --model gpt-6.2-astra`）：
  - `codex-r6.md` → `P0: 0 | P1: 0 | P2: 5 | P3: 0`（检出 `+00:60` 偏移、`int()` 4300 位上限、LF 分隔符、测试超 200 行、分钟形态缺小数秒交叉格）。
  - `codex-r7.md` → `P0: 0 | P1: 0 | P2: 2 | P3: 0`（关闭前 4 项，检出跨行拼接对 `TAB+LF` 误放及 LF 晚到未走真实生产端）。
  - `codex-r8.md` → `P0: 0 | P1: 0 | P2: 1 | P3: 0`（指出 `drawing_inputs.py:40` 通用换行归一化会导致跨行拼接对 `CR+LF` fail-open）。
  - `codex-r9.md` → **`P0: 0 | P1: 0 | P2: 0 | P3: 0`**（撤除跨行拼接并以 `write_bytes()` 固化 `CR+LF` 阻断负例，全部清零放行）。
- 官方 `@2` 评审（`codist.review run --root . --type code --task DRW-0027/T03 --report reviews/D-559392735302496c87bbbc0a02862ebf.json --dispatch-id D-559392735302496c87bbbc0a02862ebf --self-review-round 1`）：
  - 报告文件：`reviews/D-559392735302496c87bbbc0a02862ebf.json`（SHA-256 `fa6646943e9a49eed331eb3a8522201d90ee8c8d33dfcc6d934f5ab1c0841c99`）。
  - 结论：`pass-with-notes`（`P0: 0 | P1: 0 | P2: 0 | P3: 1`，仅既有 `T03-BREAK-03` 非阻断备注），`codist.review check --root . --blast` 退出 0（`records=ok`），与 `code-bundle.json` 逐字节绑定校验通过。

## 4. 守界自查

- 仅修改声明写集内的 3 个文件：`src/codist/drawing_relations.py`（395/400 行）、`tests/test_dry_run_timestamp_gate.py`（199/200 行）、`tests/change_support.py`（仅夹具 `_dry_run_at` 改为调用 `_moment`）；未修改任何既有测试断言。
- 严格未触碰 `src/codist/dry_run.py`、`src/codist/worker_runtime.py`、`src/codist/drawing_inputs.py`、`src/codist/drawing.py` 及全部禁写目录（`prd/`、`arch/`、`drawings/`、`ledger/`、`reqdiscuss/`、`docs/`、`dispatch/**/dry-run.md`、`reviews/**/*.placeholder.json`）。
- 施工期间未执行任何 Git 写操作；正式评审报告落盘后未再改动受审快照，确保零 `E_REVIEW_RECORD_STALE`。
