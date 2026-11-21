# RUN10-FIX r4：过 arch 棘轮与 portability 两道门（不改语义）

astra r2 已 `pass 0/0/0/0`。但本轮改动目前**不能提交**：`arch check` 与 `portability check` 是红的。
本轮只修这两处，不改教学门语义、不改夹具、不改文档、不写 Git。

## 事实

```text
py -m codist.arch check arch/ARCH-0001.md
E_ARCH_RATCHET_NEW /ratchet/src/codist/teaching.py: src/codist/teaching.py 超过 400 行且不在基线
exit=2

py -m codist.portability check --all
E_PORT_PATH tests/test_worker_contract.py:3842 UNC path
exit=2
```

- `src/codist/teaching.py` 当前 `len(text.splitlines()) == 432`，上限 400。
- `tests/test_worker_contract.py:3842` 的测试字符串 `"dispatch\\RUN10\\run.json"` 在源码里形成
  `\\RUN10\`，被 `portability` 的 UNC 正则命中。

## 要做的事

### 1. `teaching.py` 压到 400 行以内（目标 395–400）

- **只做等价压缩**：删多余空行、把跨行签名/元组/`field(...)` 调用压成更紧凑的单行、
  合并只被调用一次的微小 helper。**不许删任何校验分支、错误码、错误路径、提示文本或测试。**
- 用 `len(open("src/codist/teaching.py", encoding="utf-8").read().splitlines())` 计数
  （不要用 PowerShell `Measure-Object -Line`，口径不同）。
- 压完必须保持：
  - `record` 必填、path/sha 绑定；
  - 恰好一份 `gates.log`、按 `<run_id> | ... | exit=N [| codes=...]` 复算；
  - `gate_calls`/`gate_nonzero`/`wall_hits` 三者一致；
  - 所有 r1–r3 的反例仍拒绝。

### 2. 去掉测试里的 UNC 字面量

把 `"dispatch\\RUN10\\run.json"` 改成不产生连续两个反斜杠的写法，例如：

```python
chr(92).join(["dispatch", "RUN10", "run.json"])
```

测试值必须仍然是 `dispatch\RUN10\run.json`（Windows 反斜杠路径），断言不变。

## 验证（全部写进 `dispatch/RUN10-FIX/run/09-*` / `10-*` / `11-*`）

1. `py -m codist.arch check arch/ARCH-0001.md` -> **exit 0**（只允许既有的
   `W_ARCH_RATCHET_APPROVED` / `W_ARCH_BUDGET_UNCALIBRATED` 警告）
2. `py -m codist.portability check --all` -> **exit 0**
3. `py -m unittest tests.test_worker_contract.Teaching -v` -> OK（1 skip 可）
4. `py -m unittest tests.test_worker_contract -v` -> OK
5. 打印 `teaching.py` 的 `splitlines()` 行数，证明 ≤400

## 边界

- 只改 `src/codist/teaching.py`、`tests/test_worker_contract.py`、`dispatch/RUN10-FIX/**`。
- 不改夹具、文档、正式材料、`prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`；不写 Git；
  不跑全量；不嵌套 codex。
- 写 `dispatch/RUN10-FIX/report-r4.md`（首行 `STATUS: done`，≤半屏）与 `receipt-r4.md`
  （命令+退出码+行数+sha256）。写完就停。
