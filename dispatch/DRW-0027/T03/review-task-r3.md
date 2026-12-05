# DRW-0027 T03 自评审任务（R3 终审）

你是只读评审者。**严禁修改任何文件，严禁运行全量或单项测试套件**（只允许读文件、读 diff、读落盘收据与静态审查）。

## 审查范围（仅限本任务写集）

1. `src/codist/drawing_relations.py`（398/400 行）
2. `tests/test_dry_run_timestamp_gate.py`（197/200 行）
3. `tests/change_support.py`（`_dry_run_at` 复用 `drawing_relations._parse_at`，保证夹具与门禁口径一致）
4. 落盘收据：`dispatch/DRW-0027/T03/run/01-red.out`、`02-c02.out`、`03-c03.out`、`04-c04.out`、`05-new-all.out`、`06-drawing-mods.out`、`07-gates.out`、`gates.log`。

## R2 逐条处置对照

| R2 编号 | 级别 | 处置状态 | 说明 |
|---|---|---|---|
| R2-F1 | P1 | **已修** | `_ISO_AT` 加 `re.ASCII`（拒绝全角/非 ASCII 数字如 `.１Z`），时区偏移改为 `[Zz]|[+-](?:[01]\d|2[0-3]):?[0-5]\d`（拒绝 `+00:60`、`+24:00` 等非法偏移）。同时 `tests/change_support.py::_dry_run_at` 改为复用 `_parse_at`，消除夹具与门禁口径漂移。已补 `+00:60` 与 `.\uff11Z` 单测（覆盖 `now`、`confirmation.at` 与干跑 `at:`）。 |
| R2-F2 | P2 | **已修** | `_ISO_AT` 小数分隔符由 `\.` 扩展为 `[.,]`，与 ISO-8601 及原 `fromisoformat` 一致；已补 `,0Z` 放行与 `,1Z` 阻断单测。 |
| R2-F3 | P2 | **已修** | 去掉 `astimezone(timezone.utc)`，改用纯 `timedelta` 运算 `(base.replace(tzinfo=None) - _EPOCH - offset) // timedelta(seconds=1)` 计算精确 UTC 整数秒，彻底消除 `0001-01-01T00:00:00+01:00` 与 `9999-12-31T23:59:59-01:00` 的 `OverflowError`。已补上下界年份边界单测。 |

## R3 核对重点

1. 核对 R2-F1 / R2-F2 / R2-F3 是否彻底闭合、无新回归或新的边界漏洞。
2. 核对物理行数：`drawing_relations.py` ≤400、`test_dry_run_timestamp_gate.py` ≤200，无 D-CH21 折叠技巧。
3. 核对落盘收据齐全且与本次代码状态一致（写集内测试均绿；同时如实注意 `07-gates.out` 含共享工作区并发/既有改动导致的 4 个非零门禁，不能冒称全仓门禁全绿）。

## 输出格式要求

1. 开头给出清晰计数行：`P0: <n> | P1: <n> | P2: <n> | P3: <n>`（仅计 T03 写集内未闭环缺陷；写集外冻结边界项 R1-F1/R1-F3 单独在「写集外冻结边界说明」列出，不重复计入写集内 findings）。
2. 每条 finding 标注严重度、`file:line` 及 `drawings/DRW-0027.md` T03 或 `prd/PRD-0001.md` `AC-197` 依据；若写集内 P0/P1/P2 均为 0，明确给出 T03 写集内放行结论。
