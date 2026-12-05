# RUN10B-FIX r2：修 astra r1 的两条 P2（都在 drawing 片）

只改 `skills/codist-drawing/SKILL.md` 与 `tests/test_skills_inventory.py` 的 C11；
不改 review 片、不改其它文件、不写 Git、不跑实验。改完写
`dispatch/RUN10B-FIX/report-r2.md` 与 `receipt-r2.md`，停下等复审。

## astra r1 的两条 P2（原文）

- **P2-1｜红灯拒绝码归因错**：`skills/codist-drawing/SKILL.md:105` 把“退出非 0”也归到
  `E_STEP_RED_NOT_TEST`。实际：命令不是真测试或 `expect` 未点名断言 → `E_STEP_RED_NOT_TEST`；
  `intent=red` 且 `expect_exit=0` → `E_STEP_INTENT`，另报 `E_RED_EXPECT_ZERO`
  （`src/codist/drawing_checks.py:500`、`:1781`、`:1840`）。
- **P2-2｜同任务交付物级消费缺规则**：`:108` 只写了步骤消费的严格先后；同任务
  **显式交付物级 `consumes`** 没有消费步号，仍须有任一有效 `produces[].step`，否则
  `E_STEP_CONSUMES_BEFORE_PRODUCE`；`step` 填生产步的 `run.id`，不是数字 `n`
  （`src/codist/drawing_artifact.py:157`、`:201`、`:375`）。

## 要改的两行（保持每行一句话，仍 ≤200 行）

把 `:105` 改成（语义等价即可，但必须写清两个码的分工）：

```text
- 红灯用真测试（`unittest` 或 `tests/` 探针），`expect` 点名断言：命令不是真测试或未点名断言报
  `E_STEP_RED_NOT_TEST`；`expect_exit=0` 报 `E_STEP_INTENT`（另报 `E_RED_EXPECT_ZERO`）。实现后再用同一条命令转绿。
```

把 `:108` 改成：

```text
- 每项消费找一个合规生产者：跨任务的生产者须在 `depends_on` 传递闭包内（`E_CONSUME_OUTSIDE_DEPENDENCY`）。
  同任务步骤消费时，`produces[].step` 填生产步的 `run.id`，且该步 `n` 严格早于消费步；同任务交付物级
  `consumes` 没有步号，仍须有任一有效 `produces[].step`（`E_STEP_CONSUMES_BEFORE_PRODUCE`）。
```

不要改 S-02/review 片，不要改 C12，不要改现有断言。

## 锁紧 C11

在 `test_c11_drawing_skill_carries_at7_criteria` 的 term 元组里补：
`E_STEP_INTENT`、`E_RED_EXPECT_ZERO`、`run.id`、`交付物级`。
（这仍只是“教学词仍在”的锁定，不冒充语义测试；但至少防止这次的两个归因被改回去。）

## 验证（证据落 `dispatch/RUN10B-FIX/run/`）

1. `py -m unittest tests.test_skills_inventory -v` → `07-skills-inventory-r2.out`
2. `py -m codist.doctor --skills` → `08-doctor-skills-r2.out`
3. 只读探针 `doctor._contract_offenders` 与行数 → `09-slice-contract-r2.out`

`py` 不可用时用已安装的 Python 3.12，`PYTHONPATH=src`，并如实写进收据。

## 边界

只改 `skills/codist-drawing/SKILL.md`、`tests/test_skills_inventory.py`、`dispatch/RUN10B-FIX/**`；
不写 Git、不跑 RUN10B、不发起评审。
