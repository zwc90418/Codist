verdict: fail

**DRW-0057 rev7 / T11 不应受理。** 锁内已经比较已验证账本头，历史摘要也不再触发当前幂等；但账本头没变，不代表宿主跑绿的输入就是提交时的输入。以下均为八个合同文件内可静态复核的反例，未执行测试。

| 级别 / 交付项 | 反例与定位 |
|---|---|
| **P1 · D-61/D-63：清单漏项，锁内仍可认旧绿** | 让门在根目录的 `hold.json` 出现时变红。取证时文件不存在，`_gate_paths` 只从**已存在**的根文件选候选，不记录该路径的“缺失”状态；跑绿后、拿锁前创建它，图纸消费和写边界只重读旧清单，均看不见新增输入。反向也有误拒：PRD 显式声明文件断言 `assets/proof.txt`，豁免收据会纳入它，里程碑 `_closure_paths` 却不纳入 `assets/`，实盘存在的文件在收口副本中消失。`src/codist/closure.py:986`、`src/codist/closure.py:1063`、`src/codist/drawing.py:1199`、`src/codist/ledger_store.py:71` |
| **P1 · D-61/D-63：首尾字节相同不证明执行时相同** | 一个 setup 暂改已声明的 JSON 配置，case 按临时配置跑绿，末条 case 恢复原字节。执行包装允许在副本内写，完整性只在全部命令结束后重算；收据可以同时写出“完整”和原配置的摘要，实际门却没在原配置上跑绿。应区分不可写输入和允许 setup 写入的工作文件。`src/codist/closure.py:627`、`src/codist/closure.py:1038`、`src/codist/closure.py:1053` |
| **P1 · D-61/D-62：断言完整性没有评审时的基线** | 在性质评审落账后、首张宿主收据生成前，把唯一断言换成 `pass`，保留测试方法及退出码。原件匹配不核断言源码；`assertions_intact` 只看跳过、输出告警及任务是否有 `expected`。于是第二授权可以绑定**删改后的第一张绿收据**。现有反例是在第二授权已经绑定原摘要后才改源码，只证明后续漂移会被拒。`src/codist/waiver_receipt_model.py:140`、`src/codist/waiver_receipt_model.py:147`、`src/codist/waiver_receipt_model.py:158`、`tests/test_m10_waiver.py:253`、`tests/test_m10_waiver.py:965` |
| **P1 · D-61：跨图身份对了，义务仍可漏** | 保持已受理的 `B/T02`、相同的 REQ/AC 编号、步骤、`expected` 和交付物，只删除原任务的一项 `prerequisite`。`covers` 不读该字段，仍判承接完整；它也不比 `traces.prd`，不同 PRD pin 下的同名 REQ/AC 可被认作同一义务。测试只删除 `expected`，不能排除此例。`src/codist/waiver_receipt_model.py:105`、`src/codist/waiver_receipt_model.py:113`、`tests/test_m10_waiver.py:51`、`tests/test_m10_waiver.py:673` |
| **P1 · D-64：原 finding 可由调用方自证** | 用不存在的运行债行，给两笔授权、评审和 `expected_finding_hash` 填同一个哈希。指定债表只进入路径清单，缺失可记为 `None`；消费端只要求调用方给出非空哈希并与 payload 相等，不从当前原 finding 重算。现有 case 正控就用 `"c" * 64` 构链并签发，没有建立该运行债行。`src/codist/waiver_receipt_model.py:69`、`src/codist/drawing.py:1196`、`src/codist/evidence_waiver.py:174`、`tests/test_m10_waiver.py:703`、`tests/test_m10_waiver.py:715` |
| **P1 · D-64：读到了候选，门却未必读到候选** | 候选放在 `candidate.md`，作用域内有文件断言读取 `drawings/<id>.md` 的标记。即使候选含该标记，取证仍把正本路径从清单删除，只在候选路径落副本；文件断言按正本路径读到缺失。执行结束后才把摘要键改回正本路径，不能修正已经跑错的门。`src/codist/closure.py:1017`、`src/codist/closure.py:1027`、`src/codist/closure.py:1046`、`src/codist/closure.py:1054` |
| **P1 · D-65：写边界验证了内容，未验证宿主来源** | `HostRun` 是可直接构造的数据类，携带旧收据和空输入清单时，`matches` 比较两个空映射仍为真。写边界信任同进程可设置的上下文，没有独立核对清单或见证产地。因此，真实授权和评审原件仍有效、门文件已漂移时，旧收据仍可能被当成本轮见证。现有裸追加反例只覆盖**没有上下文**，不覆盖**有上下文但非本轮宿主产出**。`src/codist/waiver_receipt_model.py:21`、`src/codist/ledger_store.py:27`、`src/codist/ledger_store.py:69`、`tests/test_m10_waiver.py:1257` |
| **P1 · D-65：授权在最终复核前已可能到期** | 无须传入历史时间：11:59:59 拿锁取 `at_val`，随后验证前序账本并重读输入，12:00:01 才到最终授权检查。若授权 12:00:00 到期，写边界仍以事件的 11:59:59 同时充当 `at` 和 `check_at`，到期分支不会命中。`src/codist/drawing.py:1181`、`src/codist/ledger_store.py:253`、`src/codist/ledger_store.py:71`、`src/codist/ledger_store.py:74` |
| **P2 · D-66：销债复跑混入另一个时钟** | 销债本身已按带时区的 `check_at` 过滤事件，缺图纸正本也会拒；但若作用域含限期人工 AC，复跑却按机器当天判人工证据。次日重放同一份“12 月 1 日 11:59”的证据，会用次日状态决定上午的债，而不是按该核验瞬间重现。`src/codist/closure_debt.py:250`、`src/codist/closure_debt.py:270`、`src/codist/closure.py:1049` |

**其余逐项结论：** D-62 的迁移和瘦身满足合同：397→285 行，八项硬检查仍由 `src/codist/evidence_waiver.py:224` 执行。D-67 未见阻断：三栏与当前摘要同源，旧两键摘要只标 `legacy`；锁内幂等只比当前摘要，见 `src/codist/closure_model.py:919`、`src/codist/closure_model.py:923`、`src/codist/closure.py:1414`。D-68 的六个指定方法和五组夹具均可定位，但现有反例不能排除上述错误，尤其不能把“已有目录新增文件被拒”当成“此前不存在的输入也受保护”。

八个文件的行数均在合同上限内。本次只读，未改文件；未运行 C-40～C-42、图纸门禁或 ARCH 命令，不将施工自证记为独立通过。