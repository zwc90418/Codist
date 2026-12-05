# DRW-0018 rev4 施工报告

STATUS: done

## 结论

DRW-0018 已从 rev3 / `codist/drawing@6` 重出为 **rev4 / `codist/drawing@7`**：rev3 补审的 3 条 P2 已逐条真修，@7 迁移的 74 条探针缺口已全部消化；`--stage list` 与隔离副本 `--stage full` 均 pass，codex 复审 0/0/0。**本 worker 没有注册、没有写账本、没有 Git**；注册由督导在真账本上执行。

| 项 | 值 |
|---|---|
| `drawing_hash` | `98fcdcaca8e9a0e5fd2d597b8c54ed368c9ab34e1df7a5dc16ea8c7346269662` |
| md 字节 sha256 | `3a37fc9009ea0d2e2f509455ba7cdde4a9105cf0934925c9724d8892c41ba638` |
| 评审记录 | `reviews/DRW-0018.rev4.review.json`：`codist/review@2`、delta、pass、0 findings |
| 评审 | r1 changes-requested（P2=2）→ r2 pass（P0/P1/P2/P3 = 0/0/0） |
| 检查 | `01-check-list` exit 0；`02-review-check` exit 0；隔离副本 full exit 0 |
| 全量测试 | 2991 tests / 14 failures（归因见下，未改任何测试） |

## 3 条 P2 的修法

| finding | 修法 | 可复跑证据 |
|---|---|---|
| F1：machine 断言超出命令范围 | X-01/02/03 分别改绑 C-10/C-16/C-17（跑整个测试类）；X-03 与 D-06 改「五条」 | 三条命令各自 `Ran 5 / 7 / 5 tests OK` |
| F2：入口证明不了 wiring 接通 | C-05 降级为兼容性证据；新增注册门入口 EP-02；W-03 改从 EP-02；W-01 绑 `validate_machine` 真测试；W-02 绑隔离副本真实入口探针 C-20；新增 X-04 | `test_entry_w02.py` 2 tests OK；断开 `run_checks` 调用后反例转红（副本实测） |
| F3：T03 未绑 REQ-126 配套验收 | `done_when.materials` 写入夹具迁移表、skill 核对、RUN6 收据；新增 C-18/C-19 | `test_skill_tutorial_matches_tool` 26 tests OK；迁移后的 M5B 类 13 tests OK |

## 全量测试的 14 条失败

- **9 条**：工作树已有未注册的 rev4，`docs/PROGRESS.md` / plan / latest-registered 仍按 registry 的 rev3 派生（`plan --check`、progress 重生成、portability 等）。注册 rev4 并重派生后应转绿；`docs/` 不在 worker 范围。
- **3 条**：review-debt 历史补审记录绑「工作稿字节」——DRW-0020/0021 rev1 记录对 rev2 工作稿是本轮之前就有的；DRW-0018 rev3 记录对 rev4 工作稿是本次升版新增。`reviews/P2-DEBT.json` 禁改，需督导注册时处理 item 20。
- **2 条**：`test_impact_prd_readonly` / `test_m5_integration::test_ep07` 的 PRD 候选集为空，本轮未改 `prd/`，未单独归因。

## 边界

- 真仓库只跑 `--stage list`；`--stage full` 只在 `%TEMP%\codist-drw18-full` 副本里跑（`run/04-full-copy.out`）。
- 未写 `drawings/REGISTRY.json`、`ledger/`、`prd/`、`arch/`、`reviews/P2-DEBT.json`；`gates.log` 未手工写入。
- 未 Git。改动仅 `drawings/DRW-0018.md`、`dispatch/DRW-0018/dry-run.md`、`dispatch/A1-DRW-0018/**`、`reviews/DRW-0018.rev4.review.json`。

详细逐条处置见 `dispatch/A1-DRW-0018/receipt.md`。
