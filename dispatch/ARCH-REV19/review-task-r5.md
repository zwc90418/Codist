# 只读复核 r5：r4 两项 P2 的修复与最终收口

你是独立评审者，只读。**不要跑测试套件**（会挂死），不要修改任何文件，不要相信被评者的自述；
所有事实以仓库里的文件、账本与已落盘命令输出为准。允许运行不写盘、不落账的只读命令；若 `py`
启动器不可用，就用直接读文件、解析 JSON 与复算哈希完成核对，并在结论里写明哪些命令没跑。

## 背景

r4 对“改后的补审判定 + 12 条消费结果”给出 2 条 P2：
1. `reviews/ARCH-0001.rev19.review.json` 的 `review_debt check` 仍写 exit 2，且
   `run/02`、`run/03`、`run/07` 的 materials 哈希未更新；
2. 指定边界缺少测试（顶层 `/schema`、非 null 非对象 artifact、非空 items 的 COVERAGE；
   rev 字符串/空清单只检查 `retro_debt_problems` 未调 gates），且 P2-DEBT summary 写 35 tests
   而实际不是。

本轮只核对这两项是否修好，以及最终状态是否自洽。

## 必须核对

1. `reviews/ARCH-0001.rev19.review.json`：
   - `exits` 里 `py -m codist.review_debt check --root .` 是否为 **exit 0**，note 是否写“25 条、未清 0”；
   - `input.materials` 的 21+ 项是否全部与盘上字节一致（尤其 `run/02`、`run/03`、`run/07`、
     `codex-r4.md`、`review-task-r4.md`）；
   - `brief` 是否不再宣称 P2 open，且 <=600 字；`at` 带时区；conclusion=pass。
2. `tests/test_review_debt_retro.py`：
   - 是否有顶层 `/schema`、artifact 字符串/null/缺失、非空 items 的 COVERAGE、rev 字符串、
     空 items 经 `review_checks.gates(...)[\"closure\"][\"verdict\"] == \"fail\"` 的断言；
   - `tests.test_review_debt_retro` 是否 28 tests OK；定向 `tests.test_review_debt +
     tests.test_review_debt_retro` 是否 39 tests OK。
3. `reviews/P2-DEBT.json`：
   - `ARCH-REV19-P2-01` 是否 `closed`，summary 是否写清修法/证据且测试计数与实际一致；
   - `HIST-P2-01` 仍 `open`（督导核销，worker 未动）；原有其它条目未被删/改。
4. 12 条历史记录（索引 2,3,4,5,11,12,13,14,16,20,23,24）：
   - 工作稿 `.md` 字节、机器块 `drawing_hash`、每个 pin 的注册事件/hash、coverage、三值结论
     全部成立；`review_debt.check(ROOT) == []`、`outstanding(ROOT) == []`；
   - `review_debt check` 输出“25 条，未清 0 条”且 exit 0；`REVIEW-DEBT` 25 条一条未删。

## 输出格式

先给一句话结论（`pass` / `fail`），再给 findings 表：

| 级别 | 位置 | 问题 | 为什么（可核事实） | 建议改法 |
|---|---|---|---|---|

本轮目标 **0/0/0**。最后一行逐字写：

```
计数：P0=<n> P1=<n> P2=<n> P3=<n>
```
