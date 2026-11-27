
## 10.17 2026-11-28 06:29 DRW-0039/T01 第 2 轮：评审过了，红证行第二张表又写歪；随后验收重跑绿色门挂住

- `D-b91049fbdb7d`（960 s）：评审终于落盘 `reviews/D-b91049fbdb7d….json`，**结论 `pass-with-notes`、0 条 finding**，
  终态 `ready_to_accept`。原 P1（无租约放行开关）已修掉：`supervisor.py` 384 行，删除 `allow_unleased` 参数与放行分支，
  两处既有夹具只改 `setUp` 补建租约、断言零改动。
- 红证行又写歪一次（第二次遇到）：第一张六列表写对了 `run/01-C-01.out`，**第二张汇总表**写成
  `` `01-C-01.out` / `run/01-C-01.out` ``，按 `|` 切格后既不以 `run/` 开头又夹斜杠 → 判 malformed。
  已按 DRW-0038 同法修：只改这一格为 `run/01-C-01.out`，再用验收自己的 `_parse_red_records`/`_verify_red_evidence` 预演通过。
  证据文件 mtime 21:38:29 早于实现 21:39:03，哈希与收据一致。
- 新缺陷（记债）：验收重跑绿色门用 `process_tree.run_registered_gate(root, gate, payload["timeout_s"])`，
  **单门超时沿用派工的 7200 s**。这次 `C-08`（预算模块）在督导进程内先 `.....F` 再挂住：
  我守着不动它会一直占到 2 小时；最后手动掐掉子进程才让验收推进。
- 关键事实：同一个模块**在我的 shell 里 15 条用例 22 s 全绿**（`run/investigations/budget_rerun.*`），
  在督导进程内却失败并挂起 → 说明夹具新建的租约很可能落在**真实运行目录**、与在跑的督导抢租约锁。
  下一轮要求夹具一律用临时 `CODIST_HOME` 并把这条不隔离当缺陷修掉。
