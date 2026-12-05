# DRW-0021 rev2 记录与干跑自评审（r2b，只读）

上一轮 `dispatch/DRW-0021/codex-r2.round1.md` 判 `P0=0 P1=1 P2=2`，三条都已按建议修在
`dispatch/DRW-0021/dry-run.md` 的 `## rev2 干跑` 一节。本轮逐条复核修好了没有，并确认没有引入新问题。

## 三条修正

1. **P1 账本末条**：原文写「干跑开始时账本最新仍是 seq248（milestones.confirmed）」。已改为
   「末条是 `seq=249`（`operator.override`，2026-11-16T17:01:27Z）；最后一次 `milestones.confirmed`
   是 `seq=248`；没有 `DRW-0021` rev2 的 `drawing.validated`」。
2. **P2 red 计数与失败形态**：原文写「五条 red」「ModuleNotFoundError」。已改为
   「六条 red 探针都退 1，失败形态是 `AttributeError`（文件存在、类不存在），不是 `AssertionError`」；
   并把「指向该文件的 19 条步骤（6 条 red + 13 条 green）全部退 1」写清。
3. **P2 与 rev1 缺口 2 的冲突**：原文写「rev1 的 12 条缺口与处置仍成立」。已改为
   「rev1 的 1–12 条缺口与处置**保留**；其中缺口 2 的『`tests/test_worker_contract.py` 不存在』已被
   下面的缺口 13 更新（文件已存在但缺类），其余事实与处置仍成立」。

## 请核对

1. 这三处现在是否都已改对？`dry-run.md` 里是否还有「五条 red」「ModuleNotFoundError」「seq248 是最新」
   或「12 条仍成立」的残留？
2. `py -m codist.review check --type drawing --root .` 是否退 0（若 `py` 启动器不可用，用已安装的
   Python 3.12 执行同一模块，只读）？`review_model.axes` 是否仍是 `delta / 已出图未开工 / revision=2`？
3. `reviews/DRW-0021.rev2.review.json` 的 artifact sha/bytes（`3261620b…` / 96345）、
   `confirmation.drawing_hash`（`d253d48a…`）、`coverage`、`pins` 是否都与当前图纸一致？
4. 干跑 `at` 是否仍晚于评审 `at`，账本无 rev2 注册事件，缺口 13 唯一且有处置行，处置行无
   「待定/未决/未处置/TODO/open」？

只读，不写文件，不跑完整测试套件，不跑 `drawing check --stage full`。输出 P0/P1/P2/P3 与
`VERDICT: pass|changes-requested`。
