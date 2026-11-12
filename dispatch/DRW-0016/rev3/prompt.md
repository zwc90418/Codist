# 任务 R3：DRW-0016 rev3 —— 修掉 r3 的唯一 P1（T12 三个消费者接线）与 P3

仓库 `F:\codist`。`DRW-0016` rev2 已注册（`@7`，`drawing_hash 7eae9716…`，ledger seq230），
主图纸 `drawings/DRW-0016.md` 已换成 rev2 的内容。rev2 的 codex 复审（`dispatch/DRW-0016/rev2/codex-r3.md`）
只剩一条 P1 与一条 P3 在图纸侧；另有一条 P2 在上游 PRD（不在本轮写权内，见下）。

## P1（必须修）：T12 的三个消费者接线缺边

r3 原文要点：`D-07` 把共享判定归到 service 层 `review_checks#gates`，`ReviewGatesConsumers` 也声明了，
但 `W-31` 仍是 `EP-08 → review_checks#gates`，**没有三个消费者各自的调用边**；T12 的交付物没有消费者
改动归属，`registration` 只停在名字上；`C-06` 的 `expect` 还要求消费 CLI 层 `review#gates`。
另外 `dispatch` 的真实入口是 `src/codist/dispatch.py:once`（没有 CLI），图纸没伪造 CLI，但也没说清
这个 API 入口怎么接门。

要做的（最小修法，改动只在图纸）：

1. 在 `architecture.modules` 里补 `dispatch`（如果 rev2 没声明）与 T12 需要的其它真实模块；
   在 `wiring` 里补**各消费者的独立边**，例如 `entrypoint:EP-xx → review#gates`、
   `dispatch#once → review_checks#gates`、`registration → review_checks#gates`、
   `closure → review_checks#gates`（目标必须能在某任务的 `declarations.authority_of` 里解析，
   否则 `E_WIRING_DANGLING`），并给每条边写 e2e + `negative`（带 `error_code`）。
2. T12 的 `deliverables` 要写清消费者侧的改动归属（哪个模块的哪个符号、谁改），
   并把 `registration` 落到一个具体函数名上（不是只有名字）。
3. `C-06` 的 `expect` 与 `run` 改成消费真实入口（`review#gates` 若是 CLI 层就写清楚是哪条命令；
   若实际是 `dispatch#once`，就写测试直接调 `once` 断言 runner/注册副作用/收口事件）。
4. 正文里的范围说明、wiring 表、T12 任务表同步改，别留 rev2 的旧说法。

## P3（顺手修）

`drawings/DRW-0016.md` 第 79 行仍把已有的 `AC-140/c8` 方法写成待补；第 1089 行仍写 `c1…c7`。
按实际（rev2 已注册、c8 已在 T01 里）改正文，不要改机器块里已注册的语义。

## 流程

1. 复制 `drawings/DRW-0016.md` → `drawings/DRW-0016.rev3.md`，把机器块 `revision` 改成 3，
   `confirmation.drawing_hash` 用 `codist.drawing_schema.drawing_hash(block)` 重算回填
   （`by=supervisor`，`confirmers` 只收 operator/supervisor）。
2. 反复跑：
   ```bat
   py -m codist.drawing check drawings/DRW-0016.rev3.md --stage list
   py -m codist.drawing check drawings/DRW-0016.rev3.md
   py -m codist.drawing amend drawings/DRW-0016.rev3.md --reason repair --of 2
   ```
   `--reason repair` 只允许加 fix 任务/修表达，**不得改 scope 与 milestone**（REQ-124/125 已注册的
   范围、AC 认领不动）；若 amend 拒绝，按错误码改表达，不要改账本。
3. 注册成功后把 rev3 内容提升到 `drawings/DRW-0016.md`（覆盖，保持机器块一致），
   再跑 `py -m codist.plan --write`；`py -m codist.drawing check drawings/DRW-0016.md` 必须 pass。
4. 评审占位：`reviews/DRW-0016.rev3.placeholder.json`（用仓库函数生成，参考
   `dispatch/M6/drw18_placeholder.py`）；`dispatch/DRW-0016/dry-run.md` 改成绑定 rev3
   （revision + `drawing_hash` 前 8 位，`E_DRY_RUN_OPEN` 会查）。

## 不在本轮：P2（上游 PRD）

`prd/PRD-0001.md` 的 AC-132/c5：`criterion` 要求拒绝缺三轴的 @1，命令却是
`test_c5_pass_with_notes_registrable`。这是 **PRD 的**缺陷，本轮不改 PRD（图纸已如实披露）。
在报告里保留这条记录，等 PRD rev31 一起处置。

## 边界

- 只写：`drawings/DRW-0016.rev3.md`、`drawings/DRW-0016.md`（提升 rev3）、
  `reviews/DRW-0016.rev3.placeholder.json`、`dispatch/DRW-0016/dry-run.md`、
  `dispatch/DRW-0016/rev3/` 下的报告与证据。
- 不改 `src/`、`tests/`、`prd/`、`arch/`、`ledger/`、`plan`；不改其它图纸。
- 不派工、不收口、不 `git commit`。

## 证据与交付

```bat
py -m codist.drawing check drawings/DRW-0016.md              # pass
py -m codist.drawing check drawings/DRW-0016.rev3.md --stage list
py -m codist.impact status                                    # 授权仍有效
py -m unittest discover -s tests -t .                         # 基线 2530，结束 0 失败
```

- 收据 `dispatch/DRW-0016/rev3/receipt.md`：逐条命令 + 退出码、P1 改了哪几条边/哪个符号、
  `drawing_hash`、rev3 注册事件 seq、dry-run/placeholder 绑定值、未能证明的事项；
- 报告 `dispatch/DRW-0016/rev3/report.md`：`STATUS: done` 开头，≤1 屏。

## 自评审

codex 只读评审一轮（评审者**不许跑测试套件**）：

```bat
Get-Content <review-prompt> -Raw -Encoding UTF8 | codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/DRW-0016/rev3/codex-r1.md -
```

题目：① r3 的 P1 是否真的关闭（三条消费者边是否各自可解析、C-06 是否消费真实入口、T12 交付物是否
落到符号）；② repair 有没有偷偷动 scope/milestone 或删断言；③ rev3 与 rev2 的差异是否只在修表达。
P0/P1/P2 修完复审（`codex-r2.md`），P3 记下。
