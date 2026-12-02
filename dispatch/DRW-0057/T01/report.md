# DRW-0057 / T01 施工回执（2026-12-01）

**结论：未收口，不申请受理。** AC-219 五条离线用例分别通过；真实图纸 list 校验通过；所有既有文件净变化 ≤0。必需的 ARCH check 仍 exit 2，独立评审没有产出，完整 supervisor 回归也未全绿。前置激活和 provisional 均已存在，本轮未重申。

## 五条 case

| Case | 实现与隔离证据 |
| --- | --- |
| C-01 | src/codist/drawing.py、src/codist/drawing_rituals.py：授权、活动图/任务、新旧版本及路径预查并锁内复查；走现有差集门/注册写入口再替换正本，使用实时写两类激活。断点注入 task 激活后、drawing 激活前；恢复和重放均未重复激活。缺授权与锁内授权失效均零写。自动 apply 只接受现有 repair-amend 授权；scope/align 不借用 repair grant，保留原调用路径，不冒充已支持自动 apply。 |
| C-02 | src/codist/ledger_store.py：新 append 接受带时区且不超过当前时钟 +5 秒的 at（含边界）；超出以 E_FIELD_OUT_OF_RANGE 拒绝，不追加。通过注入时钟验证容差两侧，回拨后仍能校验既有流水。 |
| C-03 | src/codist/rebind.py：三类为 mechanical、waiver_todo、operator。仅对未签/未注册候选重算纯 PRD pin、重新派生进度、对已有合法证据的 dry-run 改结论开关；无有效 hash 的证据不能改开关。计划零写，申请重评审/重确认/重注册只列待办，apply 无事件、无历史改写。 |
| C-04 | src/codist/drawing.py、src/codist/next_model.py、src/codist/supervisor.py：check CLI 的 list/full 只读，register 显式触发，next 提示同步。wait 缺 --timeout-s 明拒；真实 wait 函数在注入时钟超过显式上限时返回。full 仅在隔离测试根调用，真实图纸只测 list。 |
| C-05 | src/codist/channel_adapter.py、src/codist/ledger_store.py、src/codist/ledger.py、src/codist/supervisor.py、src/codist/drawing_rituals.py：agy 未建会话启动 EOF 标 channel_startup_transient，原通道最多重试 2 次、每次间隔 25 秒；可取消，非目标错误零重试。E_LEDGER_BUSY 只重试锁获取，独立 3 次（0.05/0.10/0.20 秒），不重放写操作。单 tick 的真实 run 入口在启动锁与发布锁内归档旧包，原字节保持，新包可发布。 |

命令与退出码（py 通过仅用于本轮验证的外置 Python 3.12 虚拟环境；未改仓库配置）：

    py -X utf8 -m unittest tests.test_m10_rituals.Rituals.test_amend_apply                         → exit 0
    py -X utf8 -m unittest tests.test_m10_rituals.Rituals.test_future_event_rejected            → exit 0
    py -X utf8 -m unittest tests.test_m10_rituals.Rituals.test_rebind_three_classes             → exit 0
    py -X utf8 -m unittest tests.test_m10_rituals.Rituals.test_check_no_side_effect             → exit 0
    py -X utf8 -m unittest tests.test_m10_rituals.Rituals.test_bounded_channel_startup_transient_retries → exit 0
    py -X utf8 -m codist.drawing check drawings/DRW-0057.md --root . --stage list               → exit 0（pass）
    py -X utf8 -m codist.arch check arch/ARCH-0001.md                                          → exit 2（见阻塞）

## 回归

    py -X utf8 -m unittest tests.test_ledger tests.test_ledger_core tests.test_ledger_read tests.test_ledger_recover tests.test_ledger_busy tests.test_next_model_preflight tests.test_next_model_preflight_readonly tests.test_next tests.test_next_stage tests.test_drawing_amend → exit 0（133）
    py -X utf8 -m unittest tests.test_review_channel.ReadonlyReviewOnce tests.test_channel_adapter → exit 0（30）
    py -X utf8 -m unittest tests.test_supervisor_budget.SupervisorCli tests.test_supervisor_budget.SoftBudget tests.test_supervisor_budget.Breaker tests.test_supervisor_budget.DaemonClosedLoop → exit 0（12）
    py -X utf8 -m unittest tests.test_supervisor_budget → exit 1（15 条，2 fail）
    py -X utf8 -m unittest tests.test_ledger_store → exit 1（模块不存在）
    py -X utf8 -m unittest tests.test_next_model → exit 1（模块不存在）
    py -X utf8 -m unittest tests.test_drawing_rituals → exit 1（模块不存在）
    py -X utf8 -m unittest tests.test_ledger tests.test_ledger_core tests.test_ledger_read tests.test_ledger_recover tests.test_ledger_busy tests.test_ledger_busy_real tests.test_next_model_preflight tests.test_next_model_preflight_readonly tests.test_drawing_amend → exit 1（114 条，3 fail）

- supervisor 全套两红均为 Config 的全局 agents.json 写入：E_INTERNAL /agents.json: cannot write configuration；符合 docs/WORKER.md 已记的沙箱失败形态，本轮未能在宿主确认。
- 真实争锁旧套件复制账本但不复制 ARCH；读到 seq 1522 后，夹具缺 ARCH-0001.rev57.md，三红报 E_SEGMENT_TAMPERED。且其旧断言将 drawing check 当写命令，后续须改用 drawing register 验写锁。该夹具不在写集，未改。C-05 用自建账本验证实际争锁。

## 行数

用 len(path.read_text().splitlines()) 实测，并以 PowerShell ReadAllLines 独立复算末态，结果一致。新文件无起始行数，均 ≤400；既有文件未增长。

| 文件 | 前 → 后（净变化） |
| --- | ---: |
| src/codist/drawing.py | 1650 → 1648（−2） |
| src/codist/ledger_store.py | 413 → 408（−5） |
| src/codist/ledger.py | 143 → 143（0） |
| src/codist/next_model.py | 407 → 407（0） |
| src/codist/supervisor.py | 400 → 400（0） |
| src/codist/channel_adapter.py | 475 → 475（0） |
| tests/test_supervisor_budget.py | 1657 → 1657（0） |
| src/codist/rebind.py | 0 → 174（+174） |
| src/codist/drawing_rituals.py | 0 → 209（+209） |
| tests/test_m10_rituals.py | 0 → 215（+215） |

## 独立评审

    py -X utf8 scripts/review.py --prompt-file dispatch/DRW-0057/T01/review-task.md --out dispatch/DRW-0057/T01/astra.md --model gpt-6.2-astra --effort high --timeout 1800 → exit 2

题目和两次 app-server 启动失败日志留在本目录：astra.attempt1.log、astra.attempt2.log，均 os error 5。改用独立外置运行目录重试，TLS UnknownIssuer 且卡在等待网络，已中止；保留 astra-retry.attempt1.log。astra.md 与 astra-retry.md 均空。**P0／P1／P2：未知、未知、未知，不是 0。** 无实际评审结论，未冒称已修或复审通过。

## 阻塞与下一步

1. **ARCH 门禁消费缺口，不是前置缺失。** 施工前 arch check exit 0；现命中 drawing_rituals 的 E_ARCH_MODULE_UNMAPPED 与 E_ARCH_LAYER_IMPORT_INPUT。已验证真实账本投影含 seq 1522 的 drawing_rituals → service（以及其余三个 provisional）；arch_register.check_block 却把未加投影的正文 block 交给 check_completeness 和 check_imports。只读内存诊断补投影后，新模块相关禁止依赖边为 0；诊断不替代门禁。建议督导裁决 repair：授权检查入口投影已验证的 provisional 给这两项检查，保持 register/收口的正式映射要求；不用补写授权事件。
2. **回归与评审。** 请授权修复旧争锁夹具及断言，在可写外置 TEMP 的宿主复验 supervisor 全套；由可运行 gpt-6.2-astra 的宿主重发独立评审，处理 P0/P1/P2 后复审。若要求 scope/align 自动 apply，先明确并授权对应的能力证明，不能拿 repair grant 代替。
3. **未越权。** 未动 T02–T04、drawings/DRW-0057.md、drawings/REGISTRY.json、ledger/current.jsonl、ledger/HEAD.json、prd/**、arch/**、docs/**、reviews/**；除本目录回执与指定评审材料外，未改 dispatch。真实账本 HEAD 仍 seq 1525；未运行真实图纸 full、未注册/激活/写账本、未提交 Git。
