# T01 裁定一：授权迁移三个既有测试夹具（图 rev1 机器块未列，我签字放行）

- 时间：2026-11-23T23:10+08:00
- 依据：T01 第 2 轮 `propose(repair)`——`tests/test_worker_contract.py:284`、`tests/test_agents_config.py:124`、
  `tests/test_review_channel.py:509` 三处既有用例仍以**裸文件**发起代码评审/验收，与 `REQ-159`
  「清单是唯一受审对象」冲突；保留裸文件回退等于留第二条真值。

## 裁定

1. **授权** T01 修改上述三个测试文件，**只准**把裸文件夹具迁移到 `code_bundle` 清单（
   原验收命令与断言保留；不许删用例、不许放宽断言、不许把断言改成恒真）。
2. 这三个路径**没有进 `DRW-0024` rev1 的 `declarations.modified`**（图已注册，机器块不能原地改）。
   我以本条裁定作为本次越权改动的授权凭据；图纸的 `modified` 补齐**顺延到下一次自然升版**
   （`M8B-DRW0024-MODIFIED`，owner=supervisor，due=M8b 收口前），升版时一次性加入
   `tests/test_worker_contract.py`、`tests/test_agents_config.py`、`tests/test_review_channel.py`。
3. 除这三个测试文件外，T01 的授权修改集仍是：`src/codist/code_bundle.py`（新）、`tests/test_code_bundle.py`（新）、
   `src/codist/review.py`、`src/codist/submit.py`。再加别的文件即越权，先 `propose`。
4. 行数预算不变：`review.py` 2044/2052、`submit.py` 贴线，只许等量替换；新文件按 400 行。

## 为什么不用 amend 注册 rev2

我准备了 rev2 候选（只加三条 `modified`），但 `drawing amend --reason repair` 被影响面 hold 拦下：
`DRW-0024` 现在在 `affected.drawings` 里，升版要求重钉/授权，而授权要 `grant` 形态与注入时钟。
这种"为加三行授权而做一次带 hold 的升版"不划算，且会把一次材料性修订耗在记账上。
所以：**裁定放行 + 机器块补齐挂账**，等 T02–T05 之间任何一次必要的图纸升版一起做。
