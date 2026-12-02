# DRW-0049 / T03 第四轮：把解析边的负例逐例锁码（rev19）

评审第二轮（`dispatch/DRW-0049/T03/astra-r2.md`）：**c2 的 P1 已关闭**、c1–c7 未稀释；剩两条是图纸的接线错误（我已用 rev19 修），**只有一条要你改代码**。

## 你要做的（一处，改 `tests/test_m10_ratchet_config.py`）

现在 `test_parser_checks_shape_and_preserves_deep_validator_error` 对三种坏输入**只断言 `ConfigError` 类型**，错码也能绿。评审要求逐例锁码：

- `{"arch": null}` → `E_TYPE_MISMATCH`
- `{"arch": []}` → `E_TYPE_MISMATCH`
- `{"other": {}}`（未知**顶层**键）→ `E_FIELD_OUT_OF_RANGE`

做法：用 `assertRaises` 拿到的异常对象断言 `.code`（与既有风格一致，别改成 try/except 裸捕获）；三种输入的期望码要**分列**，不要写成一个循环里的同一个期望值。同时保留原有的"深校验回调错误原样上抛（`assertIs`）"断言。

**不要**改动这个文件里的其它用例，也不要把断言放宽成"只要有 error 就算过"。

## 为什么只改这一处

图纸 rev19 已经把两条接线改成真实路径：

- `W-02`（解析边）：null/数组 → `E_TYPE_MISMATCH`；未知顶层键 → `E_FIELD_OUT_OF_RANGE`；`arch` **内部**未知键在 parse 阶段放行，由 `resolve_line_limit` 拒绝——这三件事现在分开写。
- `W-03`（数值校验边）：改指 `arch_review#resolve_line_limit`（带 fix、无码的 `LineLimitError`），结构化码在 CLI 边界才是 `E_CONFIG`。图纸新增了 `arch_review` 节点声明、EP-01 的 `resolution_by` 改空（链上没有外部属主了）。

所以你**不用碰** `W-*`、不用碰 `src/**`、不用改 c1–c7 的七个方法。

## 写集（rev19）

只允许：`tests/test_m10_ratchet.py`、`tests/test_m10_ratchet_config.py`、`dispatch/DRW-0049/T03/**`。
（`test_m10_ratchet.py` 这轮理论上不用改；如果发现必须改，先在回执里说明为什么。）

## 证据（每条真跑）

```
py -X utf8 -m unittest tests.test_m10_ratchet_config
py -X utf8 -m unittest tests.test_m10_ratchet
py -X utf8 -m unittest tests.test_m10_ratchet_engine tests.test_m10_ratchet_config tests.test_m10_provisional
py -X utf8 -m unittest tests.test_arch_schema_versions tests.test_ledger_core_closure
git diff --check
```

回执 `dispatch/DRW-0049/T03/report.md`（覆盖上一轮，首行 `STATUS: done`）：写清三例各自的实测 `.code`、改动行号、五条命令的退出码。

不要写账本、不要跑 `scripts/review.py`、不要开宿主 Goal。
