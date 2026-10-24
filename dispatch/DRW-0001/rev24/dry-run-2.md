# DRW-0001 rev24 第二遍独立干跑（只读）

> 摘录 codex 最终答复；日志全文在仓库外 `codist-dryrun/rev24-dryrun2-codex.log`。

| D-07 删除 `forced`，改用 OWNERS | 已写入，但仍保留声称已移交的判据，见 P1-A |
| DEC-26 明确移交判据 | 文字已改，执行条款未同步，见 P1-A |
| X-07 改成 rev11／61 条，点名 C-20 | 已完成 |
| X-09 验真实持锁，C-18 只验分类 | 断言已改，`run` 仍指 C-18，见 P1-B |
| C-14 改指能力表测试 | 已完成；测试确有覆盖闭集、旧映射、未知类型等检查 |
| 新增 X-11／X-12 | 已新增；C-19 有对应测试，C-20 仍未执行所声称的检查，见 P1-C |
| 正文改成 18 步 | 已完成，T03 实际也是 18 步 |
| `segment_errors` 与合成用例 | 确实存在；5 条是 **1 条正例＋4 条反例**。真实段检测按 DEC-27 记债务 |
| 真子进程持锁测试 | 确有 4 条测试，使用 OS 文件锁及真实 CLI，未 mock |
| 真跑 rotate 的测试 | 确已新增，并由 C-16 调用；检查归档事件数、忽略规则及 Git 状态 |

**p1 清单**

1. **P1-A：DEC-26 与 T05 的执行要求冲突。**  
   [DEC-26](/F:/codist/dispatch/DRW-0001/rev24/candidate.md:2516) 写“本图不再承担 created / modified / head_paths 三条判定”，但 [D-07](/F:/codist/dispatch/DRW-0001/rev24/candidate.md:1644) 和 [X-05](/F:/codist/dispatch/DRW-0001/rev24/candidate.md:1676) 仍要求检查 HEAD 已有路径和围栏外新增行。X-05 指向的 C-07 又只跑 `tests.test_scope_drift`，其中没有这些声明收紧断言。  
   **修正：**从本图执行合同移除已移交要求，写清承接任务与收据。这里计 p1 的是合同冲突，债务本身不计。

2. **P1-B：真实持锁收据仍绑错入口，且两处断言口径不同。**  
   [T03 X-09](/F:/codist/dispatch/DRW-0001/rev24/candidate.md:2238) 的 `run` 仍是 C-18，而 [C-18](/F:/codist/dispatch/DRW-0001/rev24/candidate.md:2405) 只运行 `tests.test_contract_author`，不会运行真实持锁测试，也不检查“不碰别人文件”。与此同时，[T01 X-09](/F:/codist/dispatch/DRW-0001/rev24/candidate.md:970) 仍要求 `prd` 真实持锁退 4，C-15 仍只跑 mock；新增真实测试则明确断言已注册版 `prd check` 退 0。  
   **修正：**给真实持锁测试明确的 C/evidence 入口，统一各命令口径；文件边界断言归到实际检查它的收据。

3. **P1-C：X-12 声称的快照及错误路径检查没有执行。**  
   [X-12](/F:/codist/dispatch/DRW-0001/rev24/candidate.md:2257) 要求比较两个文件的 SHA-256，并验证不存在的 `--prd` 退 3；[C-20](/F:/codist/dispatch/DRW-0001/rev24/candidate.md:2424) 却只运行一次成功的 `propose`，不会完成这些检查。对应的[快照及错误路径测试](/F:/codist/tests/test_milestones_propose_prd.py:42) 已存在，本次也运行通过。  
   **修正：**将这些测试接入 C-20 或独立 C/evidence。

**p2**

- [T03 traces](/F:/codist/dispatch/DRW-0001/rev24/candidate.md:2464) 仍缺 REQ-03／AC-05、REQ-20；scope 也缺 REQ-20。正文“依据”和四处 prerequisite 仍留 rev8，需明确哪些是历史叙述、哪些是当前要求。
- [DEC-24](/F:/codist/dispatch/DRW-0001/rev24/candidate.md:2500) 未更新到新增的两路径隔离测试，也未给它明确的 C/evidence；引用的 DEC-03 缺所属图与版本定位。
- [DEC-25](/F:/codist/dispatch/DRW-0001/rev24/candidate.md:2508) 仍以移动的“当前 HEAD”描述收据，未固定源码 SHA。
- 新增[两路径测试](/F:/codist/tests/test_revision_rewritten_paths.py:84) 写死解释器机器路径，应使用 `sys.executable`。

**p3**

- 正文第155行仍介绍新增 `forced`，未标明已废止。
- T01 X-10 仍说覆盖规则在第7行；实际是第6行。
- DEC-27 的“5 条合成反例”应改为“5 条合成用例”。

验证方面，指定五组测试共 **23 条：10 条通过，13 条因只读沙箱无法创建临时目录而报错**，不能据此认定其业务断言通过或失败。另跑 propose 的4条测试与能力表的4条纯检查，全部通过。真实段检测按 DEC-27／G-43 的 owner 与到期约定记债务，未单独列 p1。

第二遍干跑：不可签（P1-A 判据移交冲突；P1-B 持锁收据错绑及口径冲突；P1-C C-20 未执行快照与错误路径检查）
tokens used
100,855
**仍有 3 项 p1，暂不可签。** 本次只核对 `dispatch/DRW-0001/rev24/candidate.md`；`revision=24`，重算哈希与 `confirmation`、`capability_ref` 一致。未改文件、联网或提交。

逐条核对结果：

| 作者声称的处置 | 第二遍结果 |
|---|---|
| D-07 删除 `forced`，改用 OWNERS | 已写入，但仍保留声称已移交的判据，见 P1-A |
| DEC-26 明确移交判据 | 文字已改，执行条款未同步，见 P1-A |
| X-07 改成 rev11／61 条，点名 C-20 | 已完成 |
| X-09 验真实持锁，C-18 只验分类 | 断言已改，`run` 仍指 C-18，见 P1-B |
| C-14 改指能力表测试 | 已完成；测试确有覆盖闭集、旧映射、未知类型等检查 |
| 新增 X-11／X-12 | 已新增；C-19 有对应测试，C-20 仍未执行所声称的检查，见 P1-C |
| 正文改成 18 步 | 已完成，T03 实际也是 18 步 |
| `segment_errors` 与合成用例 | 确实存在；5 条是 **1 条正例＋4 条反例**。真实段检测按 DEC-27 记债务 |
| 真子进程持锁测试 | 确有 4 条测试，使用 OS 文件锁及真实 CLI，未 mock |
| 真跑 rotate 的测试 | 确已新增，并由 C-16 调用；检查归档事件数、忽略规则及 Git 状态 |

**p1 清单**

1. **P1-A：DEC-26 与 T05 的执行要求冲突。**  
   [DEC-26](/F:/codist/dispatch/DRW-0001/rev24/candidate.md:2516) 写“本图不再承担 created / modified / head_paths 三条判定”，但 [D-07](/F:/codist/dispatch/DRW-0001/rev24/candidate.md:1644) 和 [X-05](/F:/codist/dispatch/DRW-0001/rev24/candidate.md:1676) 仍要求检查 HEAD 已有路径和围栏外新增行。X-05 指向的 C-07 又只跑 `tests.test_scope_drift`，其中没有这些声明收紧断言。  
   **修正：**从本图执行合同移除已移交要求，写清承接任务与收据。这里计 p1 的是合同冲突，债务本身不计。

2. **P1-B：真实持锁收据仍绑错入口，且两处断言口径不同。**  
   [T03 X-09](/F:/codist/dispatch/DRW-0001/rev24/candidate.md:2238) 的 `run` 仍是 C-18，而 [C-18](/F:/codist/dispatch/DRW-0001/rev24/candidate.md:2405) 只运行 `tests.test_contract_author`，不会运行真实持锁测试，也不检查“不碰别人文件”。与此同时，[T01 X-09](/F:/codist/dispatch/DRW-0001/rev24/candidate.md:970) 仍要求 `prd` 真实持锁退 4，C-15 仍只跑 mock；新增真实测试则明确断言已注册版 `prd check` 退 0。  
   **修正：**给真实持锁测试明确的 C/evidence 入口，统一各命令口径；文件边界断言归到实际检查它的收据。

3. **P1-C：X-12 声称的快照及错误路径检查没有执行。**  
   [X-12](/F:/codist/dispatch/DRW-0001/rev24/candidate.md:2257) 要求比较两个文件的 SHA-256，并验证不存在的 `--prd` 退 3；[C-20](/F:/codist/dispatch/DRW-0001/rev24/candidate.md:2424) 却只运行一次成功的 `propose`，不会完成这些检查。对应的[快照及错误路径测试](/F:/codist/tests/test_milestones_propose_prd.py:42) 已存在，本次也运行通过。  
   **修正：**将这些测试接入 C-20 或独立 C/evidence。

**p2**

- [T03 traces](/F:/codist/dispatch/DRW-0001/rev24/candidate.md:2464) 仍缺 REQ-03／AC-05、REQ-20；scope 也缺 REQ-20。正文“依据”和四处 prerequisite 仍留 rev8，需明确哪些是历史叙述、哪些是当前要求。
- [DEC-24](/F:/codist/dispatch/DRW-0001/rev24/candidate.md:2500) 未更新到新增的两路径隔离测试，也未给它明确的 C/evidence；引用的 DEC-03 缺所属图与版本定位。
- [DEC-25](/F:/codist/dispatch/DRW-0001/rev24/candidate.md:2508) 仍以移动的“当前 HEAD”描述收据，未固定源码 SHA。
- 新增[两路径测试](/F:/codist/tests/test_revision_rewritten_paths.py:84) 写死解释器机器路径，应使用 `sys.executable`。

**p3**

- 正文第155行仍介绍新增 `forced`，未标明已废止。
- T01 X-10 仍说覆盖规则在第7行；实际是第6行。
- DEC-27 的“5 条合成反例”应改为“5 条合成用例”。

验证方面，指定五组测试共 **23 条：10 条通过，13 条因只读沙箱无法创建临时目录而报错**，不能据此认定其业务断言通过或失败。另跑 propose 的4条测试与能力表的4条纯检查，全部通过。真实段检测按 DEC-27／G-43 的 owner 与到期约定记债务，未单独列 p1。

第二遍干跑：不可签（P1-A 判据移交冲突；P1-B 持锁收据错绑及口径冲突；P1-C C-20 未执行快照与错误路径检查）
