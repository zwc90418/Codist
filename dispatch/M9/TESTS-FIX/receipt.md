# M9-TESTS-FIX 收据（receipt）

- 任务：`M9-TESTS-FIX`（stage=`build`，write=`tests/`）
- 状态：`done`

## 修改文件与行号

1. `tests/test_review_debt.py`（`L55-L78`）
   - `L60-L61`：补记 `rev35 ARCH 一条（M9a：supervisor / supervisor_config 两个模块由 planned 转 existing）`。
   - `L63`：`self.assertEqual(len(rows), 34)` → `self.assertEqual(len(rows), 35)`。
   - `L76`：`outstanding(ROOT)` 期望列表末尾追加 `("ARCH-0001", 35, "placeholder"),`。
2. `tests/test_review_debt_retro.py`（`L1101-L1110`）
   - `L1103-L1104`：注释补记 `ARCH-0001 rev35（M9a：两个 supervisor 模块转正）`。
   - `L1108`：期望列表末尾追加 `"ARCH-0001"`（共 9 项）。
3. `tests/test_review_lenses.py`（`L21-L26`）
   - `ReviewLenses.setUp`：注入临时 `CODIST_HOME` 并以 `AssertionError("real home accessed")` 封锁 `Path.home`。

## 验收日志与 SHA-256（来自 `dispatch/M9/TESTS-FIX/gates.log`）

```text
M9-TESTS-FIX | 2026-11-25T12:03:05+08:00 | py -X utf8 -m unittest tests.test_review_debt tests.test_review_debt_retro tests.test_review_lenses | exit=0 | out=run/01-unittest-f1-f2-f3.out | sha256=21cd2e4342db08a21b25b15f77734dadff209c79f9629fca3cde504b228acc7b
M9-TESTS-FIX | 2026-11-25T12:03:06+08:00 | py -X utf8 -m unittest tests.test_agents_config | exit=0 | out=run/02-unittest-agents-config.out | sha256=2849ebbe65e3cb44b3a1254f6ddd5ca048896b1388837527486a21ca5c556fbb
M9-TESTS-FIX | 2026-11-25T12:03:12+08:00 | py -X utf8 -m unittest tests.test_review_record tests.test_review_record_gate tests.test_review_policy | exit=0 | out=run/03-unittest-review-record-policy.out | sha256=d98532e45704937c9765318fd6080d88d0c9b5c85fb4573c344f710c4ad612de
M9-TESTS-FIX | 2026-11-25T12:03:12+08:00 | py -X utf8 -m codist.review_debt check | exit=0 | out=run/04-review-debt-check.out | sha256=de4b5abc820b0d638a3193a56cab7305b3e55c7fac1c1ac7ca50bdff1d47fb23
```

## 未触碰范围

- `src/**`、`docs/**`、`prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`、`reqdiscuss/**`、宿主 `~/.codist/agents.json`、Git 写操作、账本事件：均未触碰。
