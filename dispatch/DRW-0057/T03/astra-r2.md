VERDICT: fail  
COUNTS: P0=1 P1=4 P2=1 P3=0

FINDINGS
- [P0] `src/codist/closure_debt.py:207` — `cleared` 仍可在没有执行结果、也没有经过正式验收流程的情况下成立。`tests/test_m10_debt.py:181` 手写成功原件，再由同一夹具以两个角色直接追加评审和受理事件；`tests/test_m10_debt.py:240` 要求这八笔全部 `cleared`。真实账本读者确实参与了，但 `src/codist/ledger_store.py:232` 核的是传入角色是否允许写该类事件，不证明检查执行过。应消费可信执行器的结果，或核对正式验收流程钉住的原件；保留“原件和事件均自造、哈希全对、仍不得销账”的反例。
- [P1] `src/codist/closure_debt.py:208` — 正式督导产生的受理事件反而不能用于清偿。消费者要求 `cause_seq` 指向评审，且 `payload.task_id == object.id`；`src/codist/supervisor_wake.py:325` 实际写的是短任务号 `T05`、完整对象号 `DRW-…/T05`，追加时也不传 `cause_seq`。此外，`src/codist/submit.py:169` 要求正式评审报告使用评审 schema，消费者却要求 `review.report` 就是清偿 JSON。应以正式生产者的输出做接缝测试，区分评审报告与报告所确认的清偿原件。
- [P1] `src/codist/closure_debt.py:263` — REQ-188 的门禁码、制品哈希比对有实现，但删掉整行 `_gate_binding(...)`，现有测试仍不会红。`tests/test_m10_debt.py:358` 直接测 helper；真实入口的外债 v1 在对象比较处已被拒，未登记的 @2 则在账本读者处已被拒。保留真实读者的拒绝测试，另从处置判据入口验证：同对象同版、不同门禁码或哈希的裁决，首次使用也必须拒绝。
- [P1] `tests/test_m10_debt.py:78` — 所有用例都把生产冻结 SHA 换成临时提交。Git 子进程是真的，但把 `src/codist/closure_debt.py:20` 的生产锚改错，或删掉 `:64` 的 `--no-replace-objects`，测试仍绿。应增加不替换常量的用例，以独立写死的 SHA 和已知冻结内容断言；临时仓继续负责“对象缺失但活表齐全”的反例。
- [P1] `tests/test_m10_debt.py:221` — 已有总出口正例被改成要求 `2`，其余用例也没有一次要求 `debt.main()` 返回 `0`；把 `src/codist/closure_debt.py:385` 改成恒返 `2` 不会红。四笔无合法授权时拒绝是正确行为，但它不能证明合规输入可放行。应独立验证无 findings 且 PRD 检查成功时的出口映射；正式授权契约接通前，不宣称端到端正例已交付。
- [P2] `tests/test_m10_debt.py:259` — 历史占位的非法日期反例只改活表，断言又只有 `ok == False`。删掉 `src/codist/closure_debt.py:303` 的日期解析，整行漂移和四笔授权缺失仍会让它通过。应在临时冻结提交和活表放入同一非法日期，断言命中该占位键的日期错误。

SEVEN
- P0-1 **未关闭**。`tests/test_m10_debt.py:314` 能杀掉“原件只验哈希”的变异，`:325` 能杀掉“不要求受理或不核评审引用”的变异；但 `:181` 手造成功源、手造两条事件后，`:240` 仍要求销账。原件自洽与真实执行或正式验收不是同一事实。
- P1-1 **真关闭（拒绝自授权）**。`src/codist/closure_debt.py:187` 在没有合法签发契约时明确阻断。把这行改成放行，`tests/test_m10_debt.py:335` 的四份不同、哈希正确、自报 `operator` 的凭证会失去逐笔错误，状态也不再是 `blocked`。这不是说合法签发已经接通。
- P1-2 **未关闭**。`tests/test_m10_debt.py:347` 能杀掉 `src/codist/closure_debt.py:257` 不比较原债对象的变异；`:358` 能杀掉 helper 内不比较门禁码的变异。两者都杀不掉生产入口 `:263` 完全跳过 helper 的变异。
- P1-3 **真关闭（拒绝伪豁免）**。`tests/test_m10_debt.py:391` 用真实读者接受合法 `review.waived` 占位，再要求该债拒绝；把 `src/codist/closure_debt.py:253` 改成放行即红。`:403` 另验未登记事件被真实读者拒绝。没有把这两条反例当成 REQ-185 正向能力。
- P1-4 **真关闭**。去掉 `src/codist/closure_debt.py:364` 的 `ledger.verify()`，`tests/test_m10_debt.py:412` 就收不到指定的 `E_LEDGER_MISSING`；去掉 `:278` 的任一基准要求，`:425` 对应的缺 M9 或缺 ARCH 子例就收不到点名错误。两组都要求总出口 `2`。
- P1-5 **未关闭**。`tests/test_m10_debt.py:437` 能杀掉“直接读活表”，`:446` 能杀掉“Git 对象缺失时回退活表”；但全局 `:78` 使它们不能杀掉“生产 SHA 钉错”。我只读执行指定的 `git --no-replace-objects show`，八个生产表对象均可读，冻结评审表有 46 条占位；这是本次人工核验，不是测试已锁住该锚。
- P1-6 **真关闭（逐笔枚举）**。`tests/test_m10_debt.py:22` 独立列四个 AC，`:25` 独立列八个普通债键；`:238` 比较完整集合后逐键撤件，`:282` 对四笔各撤授权和处置。生产端漏掉 manual 或漏掉 AC-47，会在集合相等断言处变红；忽略某笔撤件，会在该键的指定错误断言处变红，不靠其他债造成的非零退出。

CHECKED
- **只读性**：业务入口 `src/codist/closure_debt.py:343` 走 PRD `check`、Git 对象读、原表及凭证读、账本校验，最后输出 stdout；未见写账本、写文件或注册路径。`tests/test_m10_debt.py:145` 还比较调用前后的夹具文件路径和字节。本轮未运行测试套件，未采用 `report-r2.md` 的自述。
- **真实路径与独立枚举**：没有整体替换 `_frozen`、`verified_events` 或 Git 读取；替换的是所有用例使用的 `FROZEN_REV`。八键、四 AC 均不从生产常量派生。
- **三条 fail-closed**：缺账本 `tests/test_m10_debt.py:417`；缺 Git 对象 `:450`；缺逐笔授权 `:288`。三者均经 `:206` 断言 CLI 返回 `2` 并核对具体对象及原因，不是只断言异常类型。
- **越界与既有断言**：r2 施工日志中可归属的业务补丁只落在三份许可文件，另有交付报告；未见修改其他测试或加入 `skip`、`expectedFailure`、`xfail`。但 **T03 自己已有的断言确实改了**：`dispatch/DRW-0057/T03/console-r2.log:7053` 删除总绿断言，`:7071` 删除总绿及三种处置状态断言，`:7109` 删除急债总绿断言。未把 T01/T02 红项计入。
- **行数**：实现 389 行，未超 400；`plan_inputs.py` 对 HEAD 为 `+10/-10`，净 0，未见 r2 再改。

COUNTS-TABLE
- `src/codist/closure_debt.py`：389 行
- `tests/test_m10_debt.py`：453 行
- `src/codist/plan_inputs.py`：230 行（HEAD 同为 230；逐行计数与原始字节分行复算一致）