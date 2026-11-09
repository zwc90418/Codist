# 评审任务：DRW-0017 / M5B R2（第 7 轮，直接出结论，不要跑套件）

独立评审（codex `gpt-6-astra`, reasoning high）。只读文件、只写
`reviews/DRW-0017.rev1.review.r7.json` 与 `.md`。

## 硬性：不要执行任何会跑测试的命��

上一轮你在临时副本里跑 `python -m unittest` 会挂死（已复现两次、被强杀）。本轮**禁止**运行：
`py -m unittest*`、`python -m unittest*`、任何 `codist ... check` 的全量套件。
只允许 `Get-Content` / `Select-String` 这类只读查看。

## 证据（都已由督导跑完并落盘）

1. `dispatch/M5B/R2/T01/full-suite-final.log`：`Ran 2471 tests … OK`（exit 0）。
2. `dispatch/M5B/R2/T01/probe_rv17.out.txt`：RV-17 四个反例（目标存在/不存在 × 直接/真实入口）
   全部 `E_DELIVERABLE_INDEX /tasks/0/deliverables/0/produces/0/ref`。
3. `dispatch/M5B/R2/T01/probe_rv17.py`：junction 构造与两入口调用。
4. `reviews/DRW-0017.rev1.review.r6.json`：上一轮唯一 p1 = RV-17。
5. `src/codist/drawing_checks.py` 的 `_test_target_ok` / `_is_under`：`tests_root` 锚定
   `Path(root).resolve()/"tests"`，目标无条件 `resolve()` 后比较。
6. `dispatch/M5B/R2/T01/full-suite.log`（r6 时 2467 OK）与 `full-suite-final.log` 对比，
   新增 4 条测试（RV-16/17 各 2 条）。

## 你的判断

- RV-17 是否 fixed（三态）；若 fixed 且没有新的 p0/p1 → `conclusion = "pass"`，counts 全 0。
- 是否发现新 p0/p1（只允许从上述证据与源码里看；不确定写“判不了”，不要猜）。
- 可在 `.md` 末尾写“可进入 M5B 收口”。

## 输出形状

同 r6：`schema`、`artifact`（hash 仍 `fb9ca2444421746df4b1ebfe6677b6779ffac50aee652dd12acbcd83dcf6af9c`）、
`reviewer`、`at`、`conclusion`、`counts`、`findings`（空数组即可）、`dispositions`
（RV-03…RV-17 全部列出，已 fixed 的写 fixed）、`previous` = r6、`verdict_reason`。
不要把反斜杠转义串写进 JSON/MD。
