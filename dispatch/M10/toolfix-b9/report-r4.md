STATUS: done

# toolfix-b9 · r4

图纸注册、三种普通升版、repair apply 和计划确认均使用注册事务。生效后的新写以锁内时点复核本次候选收据。督导代签以同一时点复核原授权。生效前无历史评审前置条件的兼容注册在事件 actor 记 `document_review_policy=pre-effective`。

## 五块实现

| 项目 | 实现 |
|---|---|
| 图纸写路径 | `src/codist/drawing.py:315` 的 full 默认注册分支持事务，`:482` 的提交、`:804` 的 repair/scope/align 和 `:848` 的升版提交共用 `src/codist/drawing_rituals.py:97` 的事务追加。普通注册和升版重放沿用原事件 `at`。 |
| Apply 候选 | `src/codist/drawing_rituals.py:74`、`:205` 预检和锁内各使用当次捕获的候选路径与原始字节。 `src/codist/drawing_arch_pin.py:482` 交给当前候选的核验回调，`src/codist/review_checks.py:1162` 同时核报告路径和实际复读字节。`drawing_rituals.py:233` 归档并替换正本。注册事件保留 apply 原文摘要供中断重试复核。 |
| 计划与代签 | `src/codist/milestones.py:787` 锁内读取候选，ARCH 影响面门、收据门和 `:838` 事件追加共用事务时点。`src/codist/registration_transaction.py:127` 复核候选投影摘要与下一 PLAN rev。`src/codist/supervisor.py:155` 传预期 rev 和原 grant。`src/codist/supervisor_queue.py:181`、`:210` 复核目标、有效期、撤销和原授权，成功事件以 `cause_seq` 回指 grant。图纸代签沿用锁内选择，在 `supervisor_queue.py:157` 按字节拼签稿。 |
| B20 | `src/codist/drawing.py:375` 把收据结果的副本交给通用 findings，`:421` 折叠裁决后保留原始收据阻断。`src/codist/registration_transaction.py:105` 独立签发许可，`:162` 检查并消费许可。 |
| Windows 归档 | `src/codist/drawing.py:435`、`:842` 与 `src/codist/drawing_rituals.py:233` 把最终字节送入 `src/codist/drawing_archive.py:31` 的二进制原子落盘。代签仅替换围栏内机器块，注册事件绑定受评原稿、签后归档的两份 SHA-256。后续历史评审在 `src/codist/doc_materials.py:342` 和 `src/codist/review_checks.py:1385` 复核这份派生关系。 |

测试使用临时项目和临时账本。历史注册事件使用 `fixture_append` 构造，候选注册走真实入口。撤掉 r3b 的临时写入桥接，注册与归档用例直接覆盖生产接缝。C-8 的仓库检查在临时副本只读执行。

## G1–G11

夹具与断言见 `tests/test_registration_r4.py`。负例比较注册事件和已写派生物。G10 单列账本许可拒绝的审计事件。

| 编号 | 夹具与断言 |
|---|---|
| G1 | 开启文档评审，合法图纸无收据。省略 `register` 的 Python full 路径与 CLI register 均 stale，事件和 JSON 保持原状。 |
| G2 | 同一草稿在切点前注册，检查兼容标记、原事件时间及跨切点重放的账本和投影。 |
| G3 | 已注册 rev1 的合法 repair，CLI 时点在切点前，锁内时点在切点后。断言 stale、rev2 无产物，同候选在切点前可注册。 |
| G4 | scope 使用实际 scope 差集，align 使用合法差集及无 scope 记录的 reason 映射。两者复用 G3 的拒绝与切点前对照。 |
| G5 | 先走离线评审执行链生成 rev1 与实际 rev2 候选路径的正式收据及宿主绑定，再执行 apply。验证 rev2 唯一注册与激活、归档和正本逐字节相同、重放维持原账。缺 rev2 收据时仍停留在 rev1。另测督导代签 rev1 的收据可用于 rev2 的历史重放。 |
| G6 | 先给 A 出有效收据，再提交另一目录的同名 B。机器块相同、正文不同，报告命中路径和 SHA-256 阻断，原正本及账本保持原状。 |
| G7 | 合法 @2 草案带 legacy 占位，`--now` 早于切点，锁内晚于切点。断言 stale、旧计划字节一致。切点前的递增时钟对照确认只读钟一次，门与事件同刻。 |
| G8 | 代签分别缺 rev、缺原 grant、两者都缺，均拒绝。正确 grant 可确认，计划已升版时旧 grant 返回 `E_HEAD_MISMATCH /revision`。另测授权到期、按 grant seq 撤销，以及有正式收据的代签正例。 |
| G9 | 同版、同哈希、同拒绝码的合法授权与 `gate_wrong` 裁决。结果同时包含有效裁决记录和独立 `E_REVIEW_RECORD_STALE /input/doc_receipt` 阻断。 |
| G10 | 对两类事件分别在有锁和无锁下直接调用 writer，均返回 `E_CAPABILITY /registration`，只允许许可拒绝审计。 |
| G11 | 注册 CRLF、中文正文及末行无换行的原稿，比较正本与归档原始字节。G5 验同样的 apply 替换，额外套件验代签围栏外行尾。 |

## 隔离变异

八项变异各用一份隔离源码运行定向断言，逐项还原后再跑下一项。结果见 [c7.out](../../../run/toolfix-b9-r4/c7.out)，每项退出 1、产生指定测试的断言失败，`expected_red=True`。

| 变异 | 判据 |
|---|---|
| M1 | 图纸生效后仍走 legacy，G1 变红。 |
| M2 | 普通 amend 使用调用时点覆盖事务时点，G3 变红。 |
| M3 | Apply 收据复核改用 rev1 正本路径，G5 正例变红。 |
| M4 | 计划收据门用切点前时点，G7 变红。 |
| M5 | 代签忽略已撤销的 grant，G8 撤销用例变红。 |
| M6 | 折叠裁决后直接发许可，G9 变红。 |
| M7 | 归档人为二次转换行尾，G11 变红。 |
| M8 | 去掉签后归档的绑定匹配，代签基版的历史重放正例变红。 |

## C-1 至 C-10

复跑命令为 `python -X utf8 run/toolfix-b9-r4/verify.py c1 c2 c3 c4 c5 c6 extra c8-arch c8-drawing`，各日志首行记录具体命令。C-7 使用同目录 `mutations.py`，余下证据用 `audit.py`。机器可核文件摘要见 [sha256.txt](../../../run/toolfix-b9-r4/sha256.txt)。

| 门 | 结果 | 原始输出 |
|---|---|---|
| C-1 | 65 OK，退出 0 | [c1.out](../../../run/toolfix-b9-r4/c1.out) |
| C-2 | 206 OK，退出 0 | [c2.out](../../../run/toolfix-b9-r4/c2.out) |
| C-3 | 110 OK，退出 0 | [c3.out](../../../run/toolfix-b9-r4/c3.out) |
| C-4 | 50 OK，退出 0 | [c4.out](../../../run/toolfix-b9-r4/c4.out) |
| C-5 | 131 项，退出 1，HEAD 同名 26F+2E，无新增、无减少 | [c5.out](../../../run/toolfix-b9-r4/c5.out)、[比对](../../../run/toolfix-b9-r4/c5-baseline.out) |
| C-6 | 17 OK，含 G1–G11、G5 正反例及代签补充用例 | [c6.out](../../../run/toolfix-b9-r4/c6.out) |
| C-7 | 八项变异 `expected_red=True`，验证脚本退出 0 | [c7.out](../../../run/toolfix-b9-r4/c7.out) |
| C-8 | ARCH 退出 0，保留 planned 已落盘和预算未校准告警。图纸退出 0，输出 `pass`。diff 退出 0。 | [ARCH](../../../run/toolfix-b9-r4/c8-arch.out)、[图纸](../../../run/toolfix-b9-r4/c8-drawing.out)、[diff](../../../run/toolfix-b9-r4/c8-diff.out) |
| C-9 | 指定七文件及两项相关预算均通过 | [c9.out](../../../run/toolfix-b9-r4/c9.out) |
| C-10 | 禁写集 status 退出 0，输出 0 字节，无 Git 提交、暂存、切换 | [c10.out](../../../run/toolfix-b9-r4/c10.out) |
| 补充 | 事务许可、已有普通裁决及 apply 主链共 29 OK | [extra.out](../../../run/toolfix-b9-r4/extra.out) |

## 行数

| 文件 | 实测 | 上限 |
|---|---:|---:|
| drawing.py | 1655 | 1676 |
| drawing_rituals.py | 280 | 400 |
| drawing_arch_pin.py | 712 | 713 |
| milestones.py | 875 | 900 |
| supervisor.py | 400 | 400 |
| supervisor_queue.py | 399 | 400 |
| registration_transaction.py | 189 | 400 |
| doc_materials.py | 400 | 400 |
| review_checks.py | 1813 | 1817 |

## 生产路径已无裸 append

```text
rg -n -U '(?:ledger|store)\.append\(\s*["\x27](?:drawing\.validated|milestones\.confirmed)["\x27]' src/
exit=1 matches=0
AST source scan of literal append calls
src\codist\drawing_rituals.py:104 tx.append drawing.validated
src\codist\milestones.py:838 tx.append milestones.confirmed
bare production appends=0
```

完整命令由 `audit.py` 按参数数组执行，见 [bare-append.out](../../../run/toolfix-b9-r4/bare-append.out)。G10 另覆盖动态或直接调用账本 writer 的最终防线。
