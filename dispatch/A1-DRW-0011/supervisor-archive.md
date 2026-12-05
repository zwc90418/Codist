# 督导：DRW-0011 rev2 已注册（seq268），还有一处历史世界的修补

注册已通过（`--stage full` = pass，账本 **seq268**，`drawing_hash=1d8be3fe…`），
`test_contract_e2e.test_first_line_matches_entrypoint` 的基线我已按注册事实改成「1 张」。
全量套件 3038 条里只剩一条**真**失败（另两条是 `E_LEDGER_BUSY` 抢锁噪声，我已排除）：

```
ERROR: tests.test_review_record.ReviewRecordShapeTest.test_real_root_with_real_record_has_zero_findings
codist.evaluate.InputError: 评审记录不合法（E_DELIVERABLE_NO_REQ /capabilities/0:
  REQ-80：中间能力 codist.dispatch 无人生产…（同 flow_model、note））
```

原因：这个用例复刻的是 **PRD rev17 当时的世界**（只拷 pin ≤ rev17 的图），
而 `DRW-0011` 现在钉 rev33，被过滤掉 → rev17 的 PRD 评审记录里的三条中间能力没人生产。
`@7` 之前 rev1 就是 rev17 世界里的生产者。这不是放宽断言，是**把历史世界补回来**。

## 做三件事

1. **新增 `drawings/archive/DRW-0011.rev1.md`**：内容 = `git show HEAD:drawings/DRW-0011.md`
   的**逐字节**快照（即 rev1 / `@6` / 钉 rev17 那一版）。用只读命令取（`git show` 允许，
   其它 git 写命令一律禁止），然后 `py -c` 解析确认 `revision == 1`、`schema == codist/drawing@6`、
   `prd.rev == 17`。这是沿用 `drawings/archive/DRW-0001.rev25.md`、`DRW-0004.rev5.md` 的惯例。

2. **改 `tests/test_review_record.py` 的 rev17 世界搭建**（`test_real_root_with_real_record_has_zero_findings`）：
   在 `shutil.copytree(ROOT / "drawings", ...)` 之后，若
   `ROOT / "drawings" / "archive" / "DRW-0011.rev1.md"` 存在，就把它写回
   `root / "drawings" / "DRW-0011.md"`（覆盖 rev2），并加一行注释说明：
   「A① 把 DRW-0011 升到 rev2 钉 rev33 后，rev17 的世界要用 rev1 快照复原，
   否则 REQ-80 的中间能力 codist.dispatch/flow_model/note 在那个世界里没有生产者」。
   **不改**后面的断言（0 failed / 8 passed / capabilities 三条 / pending 空 / warnings 空）。

3. **复跑并记录**：

   ```
   set PYTHONPATH=src
   set PYTHONIOENCODING=utf-8
   py -m unittest discover -s tests -p "test_review_record.py" -t . > dispatch\A1-DRW-0011\run\08-review-record.out 2>&1
   ```

   把 `Ran N` 与退出码写进 `report.md` 末尾「注册后基线」一节（连同我改的那条
   `test_contract_e2e` 基线一起记：改了什么、为什么是事实更新）。

## 禁止

不要动 `drawings/DRW-0011.md`（已注册）、`reviews/DRW-0011.rev2.review.json`、`ledger/`、
`prd/`、`arch/`、其它图纸、`docs/PROGRESS.md`；不要跑全量套件（我跑）。

做完回一句 `历史世界已补`。
