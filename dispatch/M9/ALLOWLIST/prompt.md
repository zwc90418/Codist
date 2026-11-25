<!-- preflight: task=M9-ALLOWLIST drawing=- stage=build write=tests/test_plan_segments.py -->

# 小修：把 `tests/test_supervisor_loop.py` 登记进 current.jsonl 直读白名单

## 失败现场

```
FAIL: test_current_segment_references_have_explicit_repository_allowlist
  (tests.test_plan_segments.PlanSegmentsTest...)
AssertionError: Lists differ:
  ['tests/test_supervisor_loop.py:244: (ledger_dir / "current.jsonl").write_bytes(b"")'] != []
  : 未登记的 current.jsonl 代码引用
```

`tests/test_supervisor_loop.py`（T02 新建的用例）为了证明「空转 tick 零账本写入」，在**临时根**里
把一个空段写到 `<临时根>/ledger/current.jsonl`，再断言 `Ledger` 的 append 次数为 0。它**不碰仓库账本**，
与 `tests/test_watermark.py`、`tests/test_ledger*.py` 的既有做法同类。

## 要做的（只改 `tests/test_plan_segments.py`）

1. 在 `DIRECT_ACCESS_ALLOWLIST`（第 25 行起那个 frozenset）里加 `"tests/test_supervisor_loop.py"`，
   位置按字母序附近即可。
2. 在集合上方或该条目旁加一行注释，写明理由：T02 用临时根的空 `current.jsonl` 证明「空转 tick 零账本写入」，
   不触碰仓库账本。
3. **不许**动第二条判据（`DISPLAY_REFERENCES` 的整行白名单口径），也不许把扫描范围缩小或让断言变宽。

## 验收（落盘 `dispatch/M9/ALLOWLIST/run/01-plan-segments.out`）

```
py -X utf8 -m unittest tests.test_plan_segments
py -X utf8 -m unittest tests.test_supervisor_loop
```

两条 `exit=0`。不碰 `src/**`、不跑全量套件、不写 Git/账本。落 `report.md`（`STATUS: done`）。
