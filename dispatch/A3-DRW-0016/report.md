# A①-3 报告：DRW-0016 rev5（M6，修 3 P1 + 2 P2）

**结论：完成。** 5 条补审 finding 逐条真修；图纸 rev5 重钉 PRD rev33 / ARCH rev19；
评审 codex r1 的 1 条 P2 修后 r2b **pass（P0=0 P1=0 P2=0 P3=0）**；干跑 51 步全绿；
`--stage list` pass，`%TEMP%` 副本 `--stage full` pass。未注册、未写账本、未 Git。

## 交付物

- 图纸：`drawings/DRW-0016.md`（`@7`、`revision: 5`、M6、12 任务、22 REQ / 23 AC）
  - 文件 sha256 `54d6408922a4f2f11d6d1551509bee5e3435e769853db580fcde73b884545ac9`
  - 内容 `drawing_hash` `30f834ac83879eb5b1efe2ded46cfafce4ecb78536c230311e2b1a1dfa73c414`（前 8 位 `30f834ac`）
  - `confirmation`：`by=supervisor`、`capability_ref=operator@2026-11-15T23:40+08:00`、
    `at=2026-11-17T03:45:00+08:00`、`drawing_hash` 重算一致
- 干跑：`dispatch/DRW-0016/dry-run.md` 的 `## rev5 干跑`
- 评审：`reviews/DRW-0016.rev5.review.json`（`@2`、delta、`stage=已完工`、`conclusion=pass`）
- 评审证据：`dispatch/A3-DRW-0016/review-task-r1.md`、`codex-r1.md`、
  `review-task-r2b.md`、`codex-r2b.md`
- 修前 red 证据：`dispatch/A3-DRW-0016/run/red-pre-fix-T07.txt` … `T12.txt`
- 新增测试/夹具：`tests/test_drw0016_rev5_contracts.py`、
  `tests/fixtures/review/report-overlimit/reviews/DRW-9901.rev1.review.json`；
  六个探针改为行为断言（不再无条件 `self.fail`）

## 5 条 finding 的处置

| finding | 处置 | 证据 |
|---|---|---|
| F1 P1 T07 排除 code | type 闭集扩到五类（含 `code`）；C-02 对齐 `tests.test_worker_contract.ReviewEntry.test_c1..c5`；D-01/D-02/D-03/X-01 同步 | `C-02` exit 0；`ReviewEntry` 测试全部通过 |
| F2 P1 全文件字节绑定使合法签署作废 | T09 明写被评对象是含 `confirmation` 的完整文件、签署先于评审；不改注册门哈希口径；`ConfirmationBinding` 三例成对证明「先签后评有效」「只改 confirmation 也 stale」「改正文 stale」 | `C-03` exit 0；`tests.test_drw0016_rev5_contracts.ConfirmationBinding` |
| F3 P1 红灯没有转绿出口 | T07–T12 的 C-01 保留修前 `expect_exit=1`，同任务加同命令 `expect_exit=0` 绿灯配对（C-04/C-05/C-08）；六个探针改为行为断言并去掉无条件 `self.fail`；`closure_model` 按 `pair_id` 消费 | 修前 red 日志 6 份 exit 1；绿灯配对 6 条 exit 0 |
| F4 P2 wiring 负例停在参数解析 | W-16 改 `check --type custom --root` + `E_FIELD_OUT_OF_RANGE`；W-17 改 `check --type drawing --root report-overlimit`；W-18/W-19/W-20…W-29 改真实 CLI 或具名测试；W-22/W-24/W-25 按 codex r1 改绑真实缺 macro/反模式/替代验证测试 | W-16/W-17 exit 2；W-18…W-29 测试 exit 0 且内部断言目标业务判定 |
| F5 P2 machine 断言绑错命令 | T08/T10/T11/T12 的 `expected` 按 C-02/C-03/C-04/… 拆分，每条只声明该命令能证明的事实；T07/T09 增加红绿配对断言 | 图纸 `expected` 与步骤/命令逐条对应 |

## 自检与干跑

| 检查 | 命令 | 结果 |
|---|---|---|
| 图纸 list | `py -m codist.drawing check --stage list drawings/DRW-0016.md` | pass / exit 0 |
| 评审记录 | `py -m codist.review check --type drawing --root .` | records=ok / exit 0 |
| 注册门（副本） | 在 `%TEMP%\codist-rev5-final2` 副本跑 `--stage full`（真仓库只跑 list） | pass / exit 0 |
| 干跑 | `%TEMP%\codist-rev5-dryrun` 副本逐任务逐步骤 | 51 步：6 红（修前留档）/ 44 绿 / T04 C-02 评审后复跑 0 |

## 边界

- 未注册、未写 `ledger/`、未改 `prd/` `arch/` `src/`、未 Git。
- 真仓库 `--stage full` 未跑；副本 full 使用督导已落盘的 `operator.override`（seq255）。
- `review_channel#argue_event` 与 `review#argue` 的符号归属不一致是既有架构债，已在
  dry-run G-rev5-07 记录；本轮未改 `src/`，不冒充已修。
