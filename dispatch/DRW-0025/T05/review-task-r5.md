# 独立复审（第五轮）：DRW-0025 / T05 —— 只核 red 证据的四要素（请读当前树）

只读：不改文件、不跑测试、不写账本。中文。**请以当前工作树为准**，不要只读 `report.md` 或早先的 brief。

## 请核这三处代码（当前 `src/codist/supervisor_wake.py`）

1. `_out_actual_exit(raw)`（约 L54-58）：头部只要出现**多于一处** `actual_exit:` 就返回 `None`
   （含解析失败的第二行）；
2. `_parse_red_records(...)`（约 L59-87）：`report.md` 行与 `run/gates.log` 调用行**两者都必须存在**；
3. 验收处（约 L88-97）：`err or not report_recs or not log_recs` → 拒；`actual is None or actual == 0 or actual != expect` → 拒。

并核 `tests/test_supervisor_wake.py` 里这些反例是否真的存在且断言 `red_evidence_missing`：
`dup_actual_exit_invalid`、`no_gates_log_line`、`no_receipt_gate`、`out_exit_zero`、`all_exit_zero`、`no_actual_exit`、`bad_hash`、`too_new`。

## 上轮（`review-r4.md`）的两条 P1

- P1-1：".out 的 actual_exit、报告行、gates.log 行、收据四方齐全且一致；重名一律拒"；
- P1-2（上轮已判关闭，本轮不需再核）。

若你认为 P1-1 仍未关闭，**必须给出能在当前代码上构造出来的具体反例**（哪个函数、哪一行、输入是什么），
不要只指出"合并后非空"之类的概括。

## 输出

正文（含你实际读到的代码行号）+ 末尾：

```json
{"verdict": "pass|pass-with-notes|fail", "p0": 0, "p1": 0, "p2": 0, "p3": 0}
```
