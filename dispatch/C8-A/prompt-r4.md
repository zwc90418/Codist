# C8-A r4：把「写时间戳」收敛到一个模块（关掉 r3 的 P1-1）＋两条小修

先读 `dispatch/C8-A/codex-r3.md`。r3 的 P1-1 是真正的结构问题：只要「已核准的读钟语句」还能被拿去做判定（`if millis % 2: raise`），按调用形态匹配就永远堵不住——那是数据流分析，超出这道门的合同。正确做法不是继续加匹配规则，而是**把读钟收敛到一个不可能藏判定的地方**。

## 一、新建 `src/codist/clock.py`（io 层，<100 行）

只放 3 个**单语句**函数：

```python
def utc_now() -> datetime: ...      # return datetime.now(timezone.utc)
def now_ms() -> int: ...            # return int(time.time() * 1000)
def now_epoch() -> float: ...       # return time.time()
```

- 不许有分支、循环、try、默认参数逻辑；每个函数体就一条 `return`。
- 模块 docstring 写清合同：**这里是全仓唯一读墙钟的地方**；需要时间的地方只能调它，判定需要时间只能从调用方传进来（R22）。

## 二、替换 4 个写时间戳调用点

| 现位置 | 现状 | 改成 |
|---|---|---|
| `ledger_store.py:26` `utc_now_ms` | 直接读钟 | 调 `clock.now_ms()`（保留函数本身，行为不变） |
| `ledger_store.py:32` `uuid7` | `time.time()` | 调 `clock.now_ms()` |
| `prd.py:641` `confirm` | `datetime.now(...)` | 调 `clock.utc_now()`（或 `clock.now_iso()`，你若需要再加一个单语句函数） |
| `dsh_bridge.py:81` `sign_cookie` | `time.time()` | 调 `clock.now_epoch()` |

替换后这 4 处**不再有** `date.today()`/`datetime.now(`/`time.time()` 调用。

## 三、永久例外改为「封函数体」

`arch_clock.PERMANENT_TIMESTAMPS` 改成按 **函数体源码 sha256** 封：元素形如
`(path, 顶层函数名, sha256_hex(函数体源码))`，只列 `clock.py` 里那 3–4 个单语句函数。
命中判定：调用所在顶层函数名 + 函数体哈希都要对得上，才允许用一条无 `due` 的清单条目。
函数体任何改动（加一行、写 `tz=`、加分支）都变成「该位置未核准」→ `E_ARCH_CLOCK_READ`。这是**收紧**，不是放宽：改已核准的时钟点必须重新走评审。

允许用 `canonical.sha256_hex`（本仓已有），别再自造哈希。

`arch/clock-allowlist.json`：删掉这 4 条旧条目，换成 `clock.py` 里 3–4 条新条目（path/line/owner/reason，无 `due`）。**其余 8 条限期条目原样保留**（下一轮 C8-C 才还）。

## 四、两条小修

- **P2-1**：`tz=timezone.utc` 与位置实参等价的问题，在封函数体后不再是问题（改就拒，且会要求重新核准）；把这点写进 `arch_clock` 的 docstring 与报告，不用再做文本归一化。
- **P3-1**：`src/codist/drawing_codes.py` 里 `W_ARCH_RATCHET_APPROVED` 的 `fix` 文案改成「复核审批依据与行数上限」；`docs/DRAWING-CODES.md` 同步。若 `terminal_rows()` 能顺手给历史收据补 `E_ARCH_RATCHET_OVERDUE` 的展示说明（不进新图纸闭集），就做；做不了只 propose。

## 五、测试

- `clock.py` 三个函数的返回值类型/单调性（用 `freezegun` 之类没有就手工 patch）——至少一条「函数体只有一条 return 语句」的 AST 断言（这正是本轮的合同）。
- 永久例外：`clock.py` 三个函数跨 rev20/21/100 放行；在 `clock.py` 某函数里插入 `if ...: raise` 后 → 必须报 `E_ARCH_CLOCK_READ`（r3 的反例，这次必须被拒）；`prd.confirm` 里再出现 `datetime.now(` → 必须报错。
- 现有 8 条限期条目：rev20 放行、rev21 报 8 条到期（行为不变）。

## 六、ARCH 归层（先别改 ARCH）

新模块 `clock` 还没进 `arch/ARCH-0001.md` 的 `modules`，所以 `arch check` 会新增 `E_ARCH_LAYER_IMPORT_INPUT`（"模块未在 ARCH 归层"）。**这是已知的临时红**，由督导在 rev21 里补 `{"id":"clock","component":"ledger","layer":"io"}`。你**不许**改 ARCH；在报告里如实列出这几条临时 finding。

## 硬规矩（同前）

- 只改：`src/codist/clock.py`（新）、`src/codist/ledger_store.py`、`src/codist/prd.py`、`src/codist/dsh_bridge.py`、`src/codist/arch_clock.py`、`src/codist/arch_register.py`（仅 warning 文案如需）、`src/codist/drawing_codes.py`（仅 fix 文案）、`docs/DRAWING-CODES.md`、`arch/clock-allowlist.json` 及对应测试。
- 不碰 ARCH/ratchet/ledger/prd/reviews/milestones/drawings/PROGRESS；不写 Git；不跑全量套件；不 nest codex。
- 行数：`ledger_store.py`、`prd.py`、`dsh_bridge.py`、`arch_clock.py` 不得增长；`clock.py` < 100 行。
- 报告 `dispatch/C8-A/report-r4.md`：首行 `STATUS: done|blocked`，含「替换前后 grep 对照」「`arch check` 前后 finding 差异（含临时红）」「测试命令与结果」。
