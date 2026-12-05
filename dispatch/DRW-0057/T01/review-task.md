# DRW-0057/T01 独立只读评审

仅评审 REQ-193 / AC-219 C-01–C-05。读图纸 T01 和本次改动；不要运行测试套件，不写文件、账本或注册表。按 P0/P1/P2/P3 给出定位、可复核依据、修法及计数。无证据不能判 pass。

变更材料：
- 新文件：src/codist/drawing_rituals.py、src/codist/rebind.py、tests/test_m10_rituals.py。
- 现有文件 diff：git diff -- src/codist/drawing.py src/codist/ledger_store.py src/codist/ledger.py src/codist/next_model.py src/codist/supervisor.py src/codist/channel_adapter.py tests/test_supervisor_budget.py 。工作区已有他人改动；drawing 关图依据、ledger_store provisional/ratchet、channel_adapter custom-cli 不属于本轮（保留）。

本轮核对面：
1. amend --apply：已有的限时 repair-amend 授权、活动版本和任务、候选与安全路径均预查及锁内复查；用原 amend 差集门/提交入口，正本与两类激活从可复原的前缀推进；验拒绝零写、时钟、崩溃后重放。
2. ledger：允许墙钟 +5 秒（含边界），拒绝远期新写；历史回放不重判。检查 E_LEDGER_BUSY 仅在获取锁时独立以 0.05/0.10/0.20 秒重试，不整段重放。
3. rebind：未确认未注册独立候选的纯 pin、进度派生、已有证明的 dry-run 结论开关；其余豁免待办或操作员。核对不改历史证据、不发事件、不绕过门禁。
4. check：CLI full/list 只读，register 显式；next 提示切换；wait 缺 --timeout-s 明拒。
5. agy：有明确未建会话的启动报错、空 stdout 且无输出，监督取消信号下最多重试 2 次、每次 25 秒；其他错误零重试；督导启动锁并串行化包发布后归档原字节。

五条 tests.test_m10_rituals.Rituals 分别执行为 exit 0：test_amend_apply、test_future_event_rejected、test_rebind_three_classes、test_check_no_side_effect、test_bounded_channel_startup_transient_retries。真实图纸仅 --stage list，exit 0。ARCH 原样创建前 exit 0，创建后 exit 2：seq 1522 已有 drawing_rituals 的 service provisional，但 arch_register.check_block 的 completeness 与 import scan 仍用 ARCH 正文模块列表，不投影 provisional。请独立确认这是门禁消费缺口而非缺授权，并判断合法修复范围。

逐文件行数基线→施工：drawing.py 1650→1648，ledger_store.py 413→408，ledger.py 143→143，next_model.py 407→407，supervisor.py 400→400，channel_adapter.py 475→475，tests/test_supervisor_budget.py 1657→1657；三个新文件各 ≤400。请同时指出任何不满足合同的行为或缺失测试。
